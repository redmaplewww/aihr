# TRACE: M10-FN-01..04 / M10-DES-01..04 / M10-IMPL-04 -> docs/modules/M10-evolution-observer/functional.md
"""M10 筛查经验观察与自进化引擎主服务：注册 EvolutionRulePort 并闭环订阅全链路事件。"""

from __future__ import annotations

import uuid
from typing import Any, get_args

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot, HandoffPreconditionError
from aihr.kernel.envelopes import EvolutionRuleEnvelope, HandoffEventType, ShadowBacktestResult
from aihr.kernel.handoff import HandoffBus, HandoffEvent
from aihr.kernel.llm_gateway import OpenAICompatibleGateway

from .observer import ObservationCollector
from .shadow_backtest import run_shadow_backtest
from .store import EvolutionStore
from .synthesizer import synthesize_rule_proposals


class EvolutionObserverService:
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
        self.store = EvolutionStore(kernel)
        self.observer = ObservationCollector(depot, self.store)

    def get_active_rules(
        self,
        job_slug: str | None = None,
        target_stage: str | None = None,
    ) -> list[EvolutionRuleEnvelope]:
        return self.store.list_latest_active_rules(job_slug=job_slug, target_stage=target_stage)

    def synthesize_proposals(self, job_slug: str | None = None, *, min_samples: int = 3) -> list[dict[str, Any]]:
        return synthesize_rule_proposals(
            store=self.store,
            gateway=self.gateway,
            job_slug=job_slug,
            min_samples=min_samples,
        )

    def backtest_proposal(self, proposal_id: str) -> dict[str, Any]:
        return run_shadow_backtest(proposal_id=proposal_id, depot=self.depot, store=self.store)

    def approve_proposal(self, proposal_id: str, approved_by: str = "admin") -> EvolutionRuleEnvelope:
        prop = self.store.get_proposal(proposal_id)
        if prop is None:
            raise KeyError(f"未找到规则提案：{proposal_id}")
        current_status = str(prop.get("status") or "")
        if current_status in {"APPROVED", "REJECTED"}:
            raise HandoffPreconditionError(
                missing_stage="M10 EvolutionProposal",
                expected_status="PENDING_BACKTEST|PASS_LOW_FP_RISK|RED_CARD_FP_RISK",
                detail=f"规则提案 {proposal_id} 当前状态为 {current_status}，不可重复批准或批准已驳回提案。",
            )
        target_stage = str(prop.get("target_stage") or "").strip()
        allowed_stages = get_args(EvolutionRuleEnvelope.model_fields["target_stage"].annotation)
        if target_stage not in allowed_stages:
            raise HandoffPreconditionError(
                missing_stage="M10 EvolutionProposal.target_stage",
                expected_status="|".join(allowed_stages),
                detail=f"规则提案 {proposal_id} 的目标阶段 '{target_stage}' 非法，允许值：{', '.join(allowed_stages)}",
            )
        bt_raw = prop.get("backtest") or {}
        bt = ShadowBacktestResult(
            caught_risk_count=int(bt_raw.get("caught_risk_count", 0)),
            gold_false_positive_rate=float(bt_raw.get("gold_false_positive_rate", 0.0)),
            sample_size=int(bt_raw.get("sample_size", 0)),
        )
        rule_id = f"rule_{uuid.uuid4().hex[:8]}"
        examples = prop.get("examples") or {}
        env = EvolutionRuleEnvelope(
            rule_id=rule_id,
            version=1,
            job_slug=str(prop["job_slug"]),
            target_stage=target_stage,  # type: ignore[arg-type]
            title=str(prop["title"]),
            judgment_guide=str(prop["judgment_guide"]),
            positive_examples=list(examples.get("positive_examples") or []),
            negative_examples=list(examples.get("negative_examples") or []),
            shadow_backtest=bt,
            status="ACTIVE",
            approved_by=approved_by,
        )
        self.store.save_active_rule(env)
        self.store.save_proposal(
            proposal_id=proposal_id,
            job_slug=prop["job_slug"],
            target_stage=prop["target_stage"],
            title=prop["title"],
            judgment_guide=prop["judgment_guide"],
            examples=examples,
            backtest=bt_raw or None,
            status="APPROVED",
        )
        self.depot.publish_envelope("EvolutionRuleEnvelope", rule_id, "ACTIVE", "M10", env, version=env.version)
        self.handoff_bus.emit(
            HandoffEventType.EVOLUTION_RULE_PUBLISHED,
            "M10",
            rule_id,
            f"新演进规则「{env.title}」v{env.version} 经人工批准热注入 M3 并归档 M9",
        )
        return env

    def reject_proposal(self, proposal_id: str) -> dict[str, Any]:
        prop = self.store.get_proposal(proposal_id)
        if prop is None:
            raise KeyError(f"未找到规则提案：{proposal_id}")
        return self.store.save_proposal(
            proposal_id=proposal_id,
            job_slug=prop["job_slug"],
            target_stage=prop["target_stage"],
            title=prop["title"],
            judgment_guide=prop["judgment_guide"],
            examples=prop["examples"],
            backtest=prop.get("backtest"),
            status="REJECTED",
        )

    def rollback_rule(self, rule_id: str, target_version: int = 0) -> EvolutionRuleEnvelope:
        versions = self.store.list_rule_versions(rule_id)
        if not versions:
            raise KeyError(f"未找到已上线规则：{rule_id}")
        latest = versions[0]
        if target_version <= 0:
            # 回滚到禁用/撤销态，写入递增新版本保持不可变审计历史
            revoked = latest.model_copy(
                update={"version": latest.version + 1, "status": "ROLLED_BACK"}
            )
            self.store.save_active_rule(revoked)
            self.depot.publish_envelope("EvolutionRuleEnvelope", rule_id, "ROLLED_BACK", "M10", revoked, version=revoked.version)
            self.handoff_bus.emit(HandoffEventType.EVOLUTION_RULE_PUBLISHED, "M10", rule_id, f"规则 {rule_id} 已一键回滚停用")
            return revoked

        match = next((v for v in versions if v.version == target_version), None)
        if match is None:
            raise KeyError(f"规则 {rule_id} 不存在版本 v{target_version}")
        restored = match.model_copy(update={"version": latest.version + 1, "status": "ACTIVE"})
        self.store.save_active_rule(restored)
        self.depot.publish_envelope("EvolutionRuleEnvelope", rule_id, "ACTIVE", "M10", restored, version=restored.version)
        self.handoff_bus.emit(HandoffEventType.EVOLUTION_RULE_PUBLISHED, "M10", rule_id, f"规则 {rule_id} 已回滚恢复至 v{target_version} 内容")
        return restored

    def disable_rule(self, rule_id: str) -> EvolutionRuleEnvelope:
        versions = self.store.list_rule_versions(rule_id)
        if not versions:
            raise KeyError(f"未找到已上线规则：{rule_id}")
        latest = versions[0]
        disabled = latest.model_copy(update={"version": latest.version + 1, "status": "DISABLED"})
        self.store.save_active_rule(disabled)
        self.depot.publish_envelope("EvolutionRuleEnvelope", rule_id, "DISABLED", "M10", disabled, version=disabled.version)
        return disabled

    # ---------- HandoffBus 全链路静默观察订阅 ----------

    def on_forensics_completed(self, event: HandoffEvent) -> None:
        try:
            self.observer.collect_from_forensics(event.subject_id)
        except Exception:
            return

    def on_stage_divergence(self, event: HandoffEvent) -> None:
        try:
            self.observer.collect_divergence_if_large(event.subject_id)
        except Exception:
            return

    def on_invitation_updated(self, event: HandoffEvent) -> None:
        try:
            if "BLOCKED" in event.payload_summary or "SENT" in event.payload_summary:
                return
            self.observer.collect_manual_override(
                event.subject_id,
                "ai-agent-engineer",
                {"summary": event.payload_summary, "event_id": event.event_id},
            )
        except Exception:
            return
