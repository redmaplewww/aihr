# TRACE: M4-FN-01..04 / M4-DES-01..04 / M4-IMPL-01..04 -> docs/modules/M4-scoring-router/functional.md
"""M4 六维均衡打分与五态防误杀分流服务。"""

from __future__ import annotations

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import (
    ConfidenceAdjustment,
    HandoffEventType,
    HardGateCheckInput,
    OriginalityTier,
    RiskTier,
    RouteDecision,
    ScoringRouteEnvelope,
)
from aihr.kernel.handoff import HandoffBus, HandoffEvent
from aihr.kernel.llm_gateway import OpenAICompatibleGateway

from .balanced_math import compute_balanced_score
from .rubric_analyzer import build_verified_dimension_scores
from .store import ScoringRouteStore


class ScoringRouterService:
    def __init__(
        self,
        kernel: SQLiteKernel,
        depot: EnvelopeDepot,
        handoff_bus: HandoffBus,
        gateway: OpenAICompatibleGateway | None = None,
    ) -> None:
        self.kernel = kernel
        self.depot = depot
        self.handoff_bus = handoff_bus
        self.gateway = gateway
        self.store = ScoringRouteStore(kernel)

    def evaluate_candidate(self, candidate_id: str, *, emit_event: bool = True) -> ScoringRouteEnvelope:
        parsed = self.depot.require_parsed_resume(candidate_id, require_ok=False)
        blueprint = self.depot.require_blueprint(parsed.job_slug, version=parsed.blueprint_version)
        forensic = self.depot.require_forensic_ledger(candidate_id)

        # 上游 M2 或 M3 处于故障停驻时，同步停驻 QUARANTINE_RETRY，严禁低分误杀
        if parsed.parse_status != "OK" or forensic.analysis_mode == "QUARANTINE_RETRY":
            env = ScoringRouteEnvelope(
                candidate_id=candidate_id,
                job_slug=parsed.job_slug,
                blueprint_version=blueprint.version,
                analysis_mode="QUARANTINE_RETRY",
                route_decision=RouteDecision.QUARANTINE_RETRY,
                routing_reason="上游解析或 M3 LLM 审查处于待重试状态，已暂停打分避免误杀",
            )
            self.store.save(env)
            self.depot.publish_envelope("ScoringRouteEnvelope", candidate_id, env.route_decision.value, "M4", env)
            if emit_event:
                self.handoff_bus.emit(
                    HandoffEventType.SCORING_ROUTED,
                    "M4",
                    candidate_id,
                    "上游待重试，M4 同步停驻 QUARANTINE_RETRY",
                )
            return env

        # 确定性硬淘汰门禁（经 M0 HardGateEvaluatorPort 调用 M1）
        gate_hits = self.depot.evaluate_hard_gates(
            blueprint,
            HardGateCheckInput(
                candidate_id=candidate_id,
                job_slug=parsed.job_slug,
                tampering_signals=parsed.tampering_signals,
            ),
        )
        dim_inputs = build_verified_dimension_scores(blueprint, forensic, parsed.blind_eval_view.redacted_text)

        raw_adjustments: list[ConfidenceAdjustment] = []
        for audit in forensic.repo_audits:
            if audit.originality_tier == OriginalityTier.ORIGINAL_PERSONAL_TOY:
                raw_adjustments.append(
                    ConfidenceAdjustment(
                        code="ORIGINAL_TOY_BOOST",
                        delta=6.0,
                        reason="核实为本人真实自研个人小工具，按原创提权原则加分",
                    )
                )
            elif audit.originality_tier == OriginalityTier.ORIGINAL_FULL_PROJECT:
                raw_adjustments.append(
                    ConfidenceAdjustment(
                        code="ORIGINAL_FULL_BOOST",
                        delta=8.0,
                        reason="核实为本人结构完整的原创项目，按原创提权原则加分",
                    )
                )
            elif audit.originality_tier == OriginalityTier.OSS_COSMETIC_FORK:
                raw_adjustments.append(
                    ConfidenceAdjustment(
                        code="OSS_FORK:cosmetic",
                        delta=-7.0,
                        reason="对照上游开源库真实 git diff 几乎无核心净改动（套壳降权）",
                    )
                )
            gf = audit.git_forensics or {}
            if gf.get("bulk_dump_suspected"):
                raw_adjustments.append(
                    ConfidenceAdjustment(
                        code="GIT_HISTORY:bulk_dump",
                        delta=-5.0,
                        reason="代码仓仅 1~2 次大体积突击提交，缺少自然开发迭代轨迹",
                    )
                )
            elif gf.get("multi_author_upstream_trace") and audit.originality_tier == OriginalityTier.OSS_COSMETIC_FORK:
                raw_adjustments.append(
                    ConfidenceAdjustment(
                        code="GIT_HISTORY:upstream_authors",
                        delta=-4.0,
                        reason="Git 历史主要由外部上游作者提交构成，本人净提交占比极低",
                    )
                )

        bg_align = forensic.mandatory_five_reviews.get("_background_project_alignment")
        if isinstance(bg_align, dict):
            bg_verdict = str(bg_align.get("overall_verdict") or "").upper()
            if bg_verdict in {"OVERSTATED_SCOPE", "CONTEXT_MISMATCH", "TIMELINE_CONFLICT"}:
                raw_adjustments.append(
                    ConfidenceAdjustment(
                        code=f"BG_ALIGN:{bg_verdict.lower()}",
                        delta=-6.0,
                        reason=f"项目主张与脱敏背景存在错位疑点（{bg_verdict}），移交实测重点核验",
                    )
                )
        kb_verdict = str(forensic.kb_similarity_and_benchmark.get("verdict", ""))
        if kb_verdict == "TEMPLATE_COPY":
            raw_adjustments.append(
                ConfidenceAdjustment(
                    code="TEMPLATE:kb_copy",
                    delta=-6.0,
                    reason="M3 结合 M9 知识库判定项目高度疑似模板换壳",
                )
            )
        if any(d.downgraded for d in dim_inputs):
            raw_adjustments.append(
                ConfidenceAdjustment(
                    code="QUOTE_DOWNGRADE:missing_evidence",
                    delta=-5.0,
                    reason="存在高档评分缺少盲评原文逐字引证，已强制降档",
                )
            )

        max_cap = float(blueprint.thresholds.get("max_dim_weight", 0.25))
        balanced = compute_balanced_score(dim_inputs, raw_adjustments, max_dim_weight=max_cap)

        pass_cap = float(blueprint.thresholds.get("pass_cap", 65.0))
        gray_auth = float(blueprint.thresholds.get("gray_auth", 60.0))

        if gate_hits:
            decision = RouteDecision.HARD_REJECTED
            risk_tier = RiskTier.CRITICAL
            reason = f"命中确定性硬淘汰红线：{gate_hits[0].rule_id}（{gate_hits[0].reason}）"
        elif balanced.total_balanced_score >= pass_cap and balanced.authenticity_confidence >= gray_auth:
            decision = RouteDecision.EXAM_ELIGIBLE
            risk_tier = RiskTier.LOW
            reason = f"六维均衡总分 {balanced.total_balanced_score} 达标且真实性置信度 {balanced.authenticity_confidence} 过线，进入笔试发信队列"
        elif balanced.capability_score >= pass_cap - 5.0 and balanced.authenticity_confidence < gray_auth:
            decision = RouteDecision.PAUSED_GRAY_REVIEW
            risk_tier = RiskTier.HIGH
            reason = f"能力分较高（{balanced.capability_score}）但真实性置信度偏低（{balanced.authenticity_confidence}），进入灰区人工复核防误杀"
        else:
            decision = RouteDecision.ARCHIVED_LOW_FIT
            risk_tier = RiskTier.MEDIUM
            reason = f"综合均衡分 {balanced.total_balanced_score} 未达本岗位初筛阈值（{pass_cap}）"

        env = ScoringRouteEnvelope(
            candidate_id=candidate_id,
            job_slug=parsed.job_slug,
            blueprint_version=blueprint.version,
            analysis_mode="BALANCED_SIX_DIM",
            dimension_scores=balanced.dimension_scores,
            weight_cap_verified=balanced.weight_cap_verified,
            coverage_ratio=balanced.coverage_ratio,
            adjustments=balanced.adjustments,
            capability_score=balanced.capability_score,
            authenticity_confidence=balanced.authenticity_confidence,
            total_balanced_score=balanced.total_balanced_score,
            risk_tier=risk_tier,
            hard_gate_hits=[h.rule_id for h in gate_hits],
            route_decision=decision,
            routing_reason=reason,
        )
        self.store.save(env)
        self.depot.publish_envelope("ScoringRouteEnvelope", candidate_id, decision.value, "M4", env)

        if emit_event:
            self.handoff_bus.emit(
                HandoffEventType.SCORING_ROUTED,
                "M4",
                candidate_id,
                f"六维均衡分={env.total_balanced_score}（覆盖 {env.coverage_ratio}），分流={decision.value}",
            )
        return env

    def on_forensics_completed(self, event: HandoffEvent) -> None:
        try:
            self.evaluate_candidate(event.subject_id, emit_event=True)
        except Exception:
            return
