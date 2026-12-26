# TRACE: M3-FN-01..06 / M3-DES-01..06 / M3-IMPL-01..06 -> docs/modules/M3-static-forensics/functional.md
"""M3 核心编排服务：全量 LLM 审查 + M9/M10 端口消费 + 开源 Diff + 轻量 AgentOPS + 加固 Docker 盲盒测试。"""

from __future__ import annotations

import uuid
from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import (
    DockerBlindUxReport,
    ForensicLedgerEnvelope,
    HandoffEventType,
    OriginalityTier,
    OssUpstreamDiff,
    RepoAuditItem,
)
from aihr.kernel.handoff import HandoffBus, HandoffEvent
from aihr.kernel.llm_gateway import LLMTransientError, OpenAICompatibleGateway

from .agentops_probe import run_lightweight_agentops_probe
from .blind_ux_agent import BlindUserTestAgent
from .docker_sandbox import HardenedDockerRunner
from .kb_context import build_kb_comparison_context
from .llm_reviewer import FullLlmForensicReviewer
from .oss_diff_audit import classify_originality_from_llm, compute_real_git_diff
from .repo_collector import LocalRepoSnapshot, inspect_local_repo_facts, select_representative_repos
from .store import ForensicsStore


class ForensicsService:
    def __init__(
        self,
        kernel: SQLiteKernel,
        depot: EnvelopeDepot,
        handoff_bus: HandoffBus,
        gateway: OpenAICompatibleGateway,
        docker_runner: HardenedDockerRunner | None = None,
        ux_agent: BlindUserTestAgent | None = None,
    ) -> None:
        self.kernel = kernel
        self.depot = depot
        self.handoff_bus = handoff_bus
        self.gateway = gateway
        self.docker_runner = docker_runner or HardenedDockerRunner()
        self.ux_agent = ux_agent or BlindUserTestAgent(gateway)
        self.reviewer = FullLlmForensicReviewer(gateway)
        self.store = ForensicsStore(kernel)

    def inspect_candidate(
        self,
        candidate_id: str,
        *,
        local_repos: list[LocalRepoSnapshot] | None = None,
        docker_image: str | None = None,
        blackbox_observations: dict[str, Any] | None = None,
        emit_event: bool = True,
    ) -> ForensicLedgerEnvelope:
        # 1. 前置硬握手：未通过 M2 脱敏或处于 QUARANTINE_RETRY 抛 HTTP 409
        parsed = self.depot.require_parsed_resume(candidate_id, require_ok=True)
        blueprint = self.depot.require_blueprint(parsed.job_slug, version=parsed.blueprint_version)

        # 2. 通过 M0 只读端口联动 M9 知识库与 M10 已批准演进规则
        kb_context = build_kb_comparison_context(
            self.depot,
            redacted_text=parsed.blind_eval_view.redacted_text,
            job_slug=parsed.job_slug,
        )
        evolution_rules = self.depot.get_active_evolution_rules(parsed.job_slug, "M3_REVIEW_APPENDIX")

        # 3. 客观仓库取证（多仓精选 / 真实 git diff / 轻量 AgentOPS / Docker 盲盒实测）
        repo_audits: list[RepoAuditItem] = []
        repo_evidence_for_llm: list[dict[str, Any]] = []
        selected_urls = select_representative_repos(parsed.blind_eval_view.repo_urls)

        snapshots: list[LocalRepoSnapshot] = list(local_repos or [])
        if not snapshots and selected_urls:
            snapshots = [LocalRepoSnapshot(repo_url=u) for u in selected_urls]

        if not snapshots:
            repo_audits.append(
                RepoAuditItem(
                    repo_url="",
                    originality_tier=OriginalityTier.NO_PUBLIC_REPO,
                )
            )
            repo_evidence_for_llm.append(
                {"repo_url": "", "status": "NO_PUBLIC_REPO", "note": "候选人未提供公开代码仓，绝不按 0 分处理"}
            )
        else:
            for snap in snapshots:
                audit_id = f"aud_{uuid.uuid4().hex[:10]}"
                if snap.local_path is not None and not snap.file_count:
                    snap = inspect_local_repo_facts(
                        snap.local_path,
                        repo_url=snap.repo_url,
                        upstream_local_path=snap.upstream_local_path,
                        upstream_repo_url=snap.upstream_repo_url,
                    )

                oss_diff: OssUpstreamDiff | None = None
                diff_patch_excerpt = ""
                if snap.upstream_local_path is not None and snap.local_path is not None:
                    oss_diff, diff_patch_excerpt = compute_real_git_diff(
                        snap.upstream_local_path,
                        snap.local_path,
                        upstream_repo_url=snap.upstream_repo_url,
                    )

                docker_res = self.docker_runner.run_probe(
                    image=docker_image,
                    container_name=f"aihr_blind_{audit_id}",
                )
                ux_report: DockerBlindUxReport | None = None
                try:
                    ux_report = self.ux_agent.evaluate(
                        boot_status=docker_res.boot_status,
                        blackbox_observations=blackbox_observations or {"stdout": docker_res.stdout_excerpt, "stderr": docker_res.stderr_excerpt},
                        user_trace=[{"step": 1, "action": "docker_boot", "status": docker_res.boot_status}],
                    )
                except LLMTransientError:
                    ux_report = DockerBlindUxReport(
                        boot_status="QUARANTINE_RETRY",
                        docs_blocked_verified=True,
                        found_bugs=["盲盒 UX 测试 Agent 模型不可用，待重试"],
                    )

                run_id = f"run_{uuid.uuid4().hex[:10]}"
                self.store.save_docker_run(
                    run_id=run_id,
                    audit_id=audit_id,
                    boot_status=ux_report.boot_status,
                    docs_blocked_verified=ux_report.docs_blocked_verified,
                    ux_report=ux_report.model_dump(mode="json"),
                )

                agentops_res = run_lightweight_agentops_probe(
                    snap.local_path,
                    file_count=snap.file_count,
                    total_loc=snap.total_loc,
                    readme_text=snap.readme_text,
                    has_runtime_boot_error=docker_res.boot_status in {"BUILD_FAILED", "BOOT_TIMEOUT", "BOOT_ERROR"},
                )

                orig_tier = classify_originality_from_llm(
                    "OSS_COSMETIC_FORK"
                    if (oss_diff is not None and oss_diff.net_changed_files <= 3)
                    else "OSS_SUBSTANTIVE_CONTRIBUTION"
                    if (oss_diff is not None and oss_diff.net_changed_files > 3)
                    else "ORIGINAL_PERSONAL_TOY"
                    if snap.is_toy_hint
                    else "ORIGINAL_FULL_PROJECT",
                    has_repo=True,
                    is_toy_hint=snap.is_toy_hint,
                )

                self.store.save_repo_audit(
                    audit_id=audit_id,
                    candidate_id=candidate_id,
                    repo_url=snap.repo_url,
                    originality_tier=orig_tier.value,
                    diff_summary=oss_diff.model_dump(mode="json") if oss_diff else None,
                    agentops=agentops_res.model_dump(mode="json"),
                )
                repo_audits.append(
                    RepoAuditItem(
                        repo_url=snap.repo_url,
                        originality_tier=orig_tier,
                        oss_upstream_diff=oss_diff,
                        agentops_tier_and_checks=agentops_res,
                        docker_blind_ux_report=ux_report,
                    )
                )
                repo_evidence_for_llm.append(
                    {
                        "repo_url": snap.repo_url,
                        "originality_hint": orig_tier.value,
                        "is_toy_project": snap.is_toy_hint,
                        "file_count": snap.file_count,
                        "total_loc": snap.total_loc,
                        "oss_diff_stat": oss_diff.model_dump(mode="json") if oss_diff else None,
                        "oss_diff_patch_excerpt": diff_patch_excerpt[:2500],
                        "agentops": agentops_res.model_dump(mode="json"),
                        "docker_blind_ux": ux_report.model_dump(mode="json"),
                    }
                )

        # 4. 全量 LLM 深度语义审查（严禁正则 fallback）
        review = self.reviewer.review(
            blueprint=blueprint,
            redacted_text=parsed.blind_eval_view.redacted_text,
            time_spans=parsed.blind_eval_view.time_spans,
            kb_context=kb_context,
            repo_evidence=repo_evidence_for_llm,
            evolution_rules=evolution_rules,
        )

        if review.status != "OK":
            ledger = ForensicLedgerEnvelope(
                candidate_id=candidate_id,
                job_slug=parsed.job_slug,
                analysis_mode="QUARANTINE_RETRY",
                mandatory_five_reviews={"quarantine_reason": review.quarantine_reason},
                open_ended_insights=[],
                kb_similarity_and_benchmark={
                    "retrieval_mode": kb_context["retrieval_mode"],
                    "verdict": "PENDING_LLM_RETRY",
                    "matched_upstream_urls": kb_context["matched_upstream_urls"],
                },
                repo_audits=repo_audits,
                initial_hypotheses=[],
                observation_candidates=[],
                applied_evolution_rule_ids=[r.rule_id for r in evolution_rules],
            )
        else:
            ledger = ForensicLedgerEnvelope(
                candidate_id=candidate_id,
                job_slug=parsed.job_slug,
                analysis_mode="LLM_FULL_REVIEW",
                mandatory_five_reviews={
                    **(review.mandatory_five_reviews or {}),
                    "_dimension_assessments": review.dimension_assessments or [],
                    "_primary_project_title": review.primary_project_title,
                },
                open_ended_insights=review.open_ended_insights or [],
                kb_similarity_and_benchmark={
                    "retrieval_mode": kb_context["retrieval_mode"],
                    "verdict": review.kb_verdict,
                    "similar_hits": kb_context["similar_hits"],
                    "gold_benchmarks": kb_context["gold_benchmarks"],
                    "matched_upstream_urls": kb_context["matched_upstream_urls"],
                },
                repo_audits=repo_audits,
                initial_hypotheses=review.initial_hypotheses or [],
                observation_candidates=review.observation_candidates or [],
                applied_evolution_rule_ids=[r.rule_id for r in evolution_rules],
            )

        self.store.save_ledger(ledger)
        self.depot.publish_envelope("ForensicLedgerEnvelope", candidate_id, ledger.analysis_mode, "M3", ledger)

        if emit_event:
            self.handoff_bus.emit(
                HandoffEventType.FORENSICS_COMPLETED,
                "M3",
                candidate_id,
                f"M3 审查完成（模式={ledger.analysis_mode}，自由洞察 {len(ledger.open_ended_insights)} 条，线索 {len(ledger.observation_candidates)} 条）",
            )
        return ledger

    def on_resume_parsed(self, event: HandoffEvent) -> None:
        try:
            self.inspect_candidate(event.subject_id, emit_event=True)
        except Exception:
            # 事件订阅失败时保持隔离，避免拖垮 M2 入库事务
            return
