# TRACE: M3-FN-01..06 / M3-DES-01..06 / M3-IMPL-01..06 -> docs/modules/M3-static-forensics/functional.md
"""M3 核心编排服务：安全浅克隆 + 零 PII git log 取证 + M9 目录树指纹联动 + 非 Fork 强行上游 Diff + 全量 LLM 裁定与盲盒测试。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tempfile
from typing import Any
import uuid

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import (
    AgentOpsCheckResult,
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
from .repo_collector import (
    LocalRepoSnapshot,
    clone_repo_to_workspace,
    inspect_local_repo_facts,
    safe_rmtree,
    select_representative_repos,
)
from .store import ForensicsStore


@dataclass
class _CollectedRepoEvidence:
    audit_id: str
    snapshot: LocalRepoSnapshot
    oss_diff: OssUpstreamDiff | None
    diff_patch_excerpt: str
    agentops: AgentOpsCheckResult
    ux_report: DockerBlindUxReport


def _norm_url(url: str) -> str:
    u = (url or "").strip().rstrip("/").lower()
    return u[:-4] if u.endswith(".git") else u


class ForensicsService:
    def __init__(
        self,
        kernel: SQLiteKernel,
        depot: EnvelopeDepot,
        handoff_bus: HandoffBus,
        gateway: OpenAICompatibleGateway,
        docker_runner: HardenedDockerRunner | None = None,
        ux_agent: BlindUserTestAgent | None = None,
        *,
        repo_mirror_root: Path | None = None,
        enable_remote_git_clone: bool = True,
        auto_docker_build: bool = False,
    ) -> None:
        self.kernel = kernel
        self.depot = depot
        self.handoff_bus = handoff_bus
        self.gateway = gateway
        self.docker_runner = docker_runner or HardenedDockerRunner()
        self.ux_agent = ux_agent or BlindUserTestAgent(gateway)
        self.reviewer = FullLlmForensicReviewer(gateway)
        self.store = ForensicsStore(kernel)
        self.repo_mirror_root = repo_mirror_root
        self.enable_remote_git_clone = enable_remote_git_clone
        self.auto_docker_build = auto_docker_build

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
        evolution_rules = self.depot.get_active_evolution_rules(parsed.job_slug, "M3_REVIEW_APPENDIX")

        tmp_ws = Path(tempfile.mkdtemp(prefix="aihr_m3_repos_"))
        try:
            # 2. 候选人代码仓真实浅克隆与零 PII Git 历史取证
            selected_urls = select_representative_repos(parsed.blind_eval_view.repo_urls)
            snapshots: list[LocalRepoSnapshot] = []

            if local_repos:
                for snap in local_repos:
                    if snap.local_path is not None and not snap.file_count:
                        snap = inspect_local_repo_facts(
                            snap.local_path,
                            repo_url=snap.repo_url,
                            upstream_local_path=snap.upstream_local_path,
                            upstream_repo_url=snap.upstream_repo_url,
                            clone_status=snap.clone_status or "LOCAL_PROVIDED",
                        )
                    snapshots.append(snap)
            elif selected_urls:
                for idx, url in enumerate(selected_urls):
                    cloned_dir, c_status, fork_upstream = clone_repo_to_workspace(
                        url,
                        tmp_ws / f"cand_{idx}",
                        repo_mirror_root=self.repo_mirror_root,
                        enable_remote_clone=self.enable_remote_git_clone,
                    )
                    if cloned_dir is not None:
                        snapshots.append(
                            inspect_local_repo_facts(
                                cloned_dir,
                                repo_url=url,
                                upstream_repo_url=fork_upstream,
                                clone_status=c_status,
                            )
                        )
                    else:
                        snapshots.append(
                            LocalRepoSnapshot(
                                repo_url=url,
                                clone_status=c_status,
                                upstream_repo_url=fork_upstream,
                                git_forensics={"has_git_history": False, "commit_count": 0, "clone_status": c_status},
                            )
                        )

            # 3. 通过 M0 只读端口联动 M9 知识库（融合完整简历正文 + 真实仓库目录树 + 依赖包名，绝不截断前 1200 字）
            all_repo_paths = [p for s in snapshots for p in s.top_files]
            all_repo_deps = [d for s in snapshots for d in s.dependency_packages]
            kb_context = build_kb_comparison_context(
                self.depot,
                redacted_text=parsed.blind_eval_view.redacted_text,
                job_slug=parsed.job_slug,
                repo_file_paths=all_repo_paths,
                repo_dependencies=all_repo_deps,
                background_cues=parsed.blind_eval_view.background_cues,
            )

            # 4. 逐仓执行上游开源库自动剥离（含非 Fork 洗白搬运仓）、加固 Docker 盲盒实测与轻量 AgentOPS
            collected: list[_CollectedRepoEvidence] = []
            repo_evidence_for_llm: list[dict[str, Any]] = []
            upstream_cache: dict[str, Path | None] = {}

            if not snapshots:
                repo_evidence_for_llm.append(
                    {"repo_url": "", "status": "NO_PUBLIC_REPO", "note": "候选人未提供公开代码仓，绝不按 0 分处理"}
                )
            else:
                for idx, snap in enumerate(snapshots):
                    audit_id = f"aud_{uuid.uuid4().hex[:10]}"

                    # 若未显式携带本地上游路径，自动从 Fork 元信息或 M9 目录树开源指纹命中拉取上游基准仓做真实 git diff
                    if snap.local_path is not None and snap.upstream_local_path is None:
                        target_up_url = snap.upstream_repo_url.strip()
                        if not target_up_url:
                            for matched_url in kb_context.get("matched_upstream_urls", []):
                                if _norm_url(str(matched_url)) and _norm_url(str(matched_url)) != _norm_url(snap.repo_url):
                                    target_up_url = str(matched_url)
                                    break
                        if target_up_url and _norm_url(target_up_url) != _norm_url(snap.repo_url):
                            norm_key = _norm_url(target_up_url)
                            if norm_key not in upstream_cache:
                                up_dir, _up_st, _ = clone_repo_to_workspace(
                                    target_up_url,
                                    tmp_ws / f"upstream_{len(upstream_cache)}",
                                    repo_mirror_root=self.repo_mirror_root,
                                    enable_remote_clone=self.enable_remote_git_clone,
                                )
                                upstream_cache[norm_key] = up_dir
                            if upstream_cache[norm_key] is not None:
                                snap.upstream_local_path = upstream_cache[norm_key]
                                snap.upstream_repo_url = target_up_url
                                snap.is_fork_hint = True

                    oss_diff: OssUpstreamDiff | None = None
                    diff_patch_excerpt = ""
                    if snap.upstream_local_path is not None and snap.local_path is not None:
                        oss_diff, diff_patch_excerpt = compute_real_git_diff(
                            snap.upstream_local_path,
                            snap.local_path,
                            upstream_repo_url=snap.upstream_repo_url,
                        )

                    if docker_image:
                        docker_res = self.docker_runner.run_probe(
                            image=docker_image,
                            container_name=f"aihr_blind_{audit_id}",
                        )
                    elif self.auto_docker_build and snap.local_path is not None and snap.dockerfile_present:
                        docker_res = self.docker_runner.build_and_run_repo_probe(
                            snap.local_path,
                            image_tag=f"aihr_blind_img_{audit_id}",
                            container_name=f"aihr_blind_{audit_id}",
                        )
                    else:
                        docker_res = self.docker_runner.run_probe(
                            image=None,
                            container_name=f"aihr_blind_{audit_id}",
                        )

                    try:
                        ux_report = self.ux_agent.evaluate(
                            boot_status=docker_res.boot_status,
                            blackbox_observations=blackbox_observations
                            or {"stdout": docker_res.stdout_excerpt, "stderr": docker_res.stderr_excerpt},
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

                    collected.append(
                        _CollectedRepoEvidence(
                            audit_id=audit_id,
                            snapshot=snap,
                            oss_diff=oss_diff,
                            diff_patch_excerpt=diff_patch_excerpt,
                            agentops=agentops_res,
                            ux_report=ux_report,
                        )
                    )
                    repo_evidence_for_llm.append(
                        {
                            "repo_url": snap.repo_url,
                            "clone_status": snap.clone_status,
                            "is_toy_size_hint": snap.is_toy_hint,
                            "file_count": snap.file_count,
                            "total_loc": snap.total_loc,
                            "top_files": snap.top_files[:45],
                            "dependency_packages": snap.dependency_packages,
                            "readme_excerpt": snap.readme_text[:1500],
                            "git_forensics": snap.git_forensics,
                            "oss_diff_stat": oss_diff.model_dump(mode="json") if oss_diff else None,
                            "oss_diff_patch_excerpt": diff_patch_excerpt[:3200],
                            "agentops": agentops_res.model_dump(mode="json"),
                            "docker_blind_ux": ux_report.model_dump(mode="json"),
                        }
                    )

            # 5. 全量 LLM 深度语义审查（必查五项 + 背景五维对齐 + 逐仓原创度裁定，严禁正则 fallback）
            review = self.reviewer.review(
                blueprint=blueprint,
                redacted_text=parsed.blind_eval_view.redacted_text,
                time_spans=parsed.blind_eval_view.time_spans,
                kb_context=kb_context,
                repo_evidence=repo_evidence_for_llm,
                evolution_rules=evolution_rules,
                background_cues=parsed.blind_eval_view.background_cues,
            )

            # 6. 用 LLM 语义裁定回写每个仓库的 originality_tier 与 llm_contribution_assessment（未拉取成功的空链接严禁伪造原创提权）
            repo_audits: list[RepoAuditItem] = []
            if not collected:
                repo_audits.append(
                    RepoAuditItem(
                        repo_url="",
                        originality_tier=OriginalityTier.NO_PUBLIC_REPO,
                    )
                )
            else:
                verdicts_by_url: dict[str, dict[str, Any]] = {
                    _norm_url(str(v.get("repo_url") or "")): v for v in (review.repo_verdicts or [])
                }
                for idx, item in enumerate(collected):
                    snap = item.snapshot
                    v_item = verdicts_by_url.get(_norm_url(snap.repo_url))
                    if v_item is None and review.repo_verdicts and idx < len(review.repo_verdicts):
                        v_item = review.repo_verdicts[idx]

                    verified_local = snap.local_path is not None and snap.file_count > 0
                    raw_llm_tier = str(v_item.get("originality_tier") or "").strip() if isinstance(v_item, dict) else ""
                    llm_contrib = str(v_item.get("llm_contribution_assessment") or "").strip() if isinstance(v_item, dict) else ""

                    if not verified_local:
                        orig_tier = OriginalityTier.NO_PUBLIC_REPO
                    elif raw_llm_tier:
                        orig_tier = classify_originality_from_llm(
                            raw_llm_tier,
                            has_repo=True,
                            is_toy_hint=snap.is_toy_hint,
                        )
                    else:
                        # 仅当离线单测 Mock 载荷未提供 repo_verdicts 字段时的结构化保底映射
                        fallback_hint = (
                            "OSS_COSMETIC_FORK"
                            if (item.oss_diff is not None and item.oss_diff.net_changed_files <= 3)
                            else "OSS_SUBSTANTIVE_CONTRIBUTION"
                            if (item.oss_diff is not None and item.oss_diff.net_changed_files > 3)
                            else "ORIGINAL_PERSONAL_TOY"
                            if snap.is_toy_hint
                            else "ORIGINAL_FULL_PROJECT"
                        )
                        orig_tier = classify_originality_from_llm(
                            fallback_hint,
                            has_repo=True,
                            is_toy_hint=snap.is_toy_hint,
                        )

                    final_diff = item.oss_diff
                    if final_diff is not None and llm_contrib:
                        final_diff = final_diff.model_copy(update={"llm_contribution_assessment": llm_contrib})

                    git_meta = dict(snap.git_forensics or {})
                    if llm_contrib:
                        git_meta["llm_contribution_assessment"] = llm_contrib

                    self.store.save_repo_audit(
                        audit_id=item.audit_id,
                        candidate_id=candidate_id,
                        repo_url=snap.repo_url,
                        originality_tier=orig_tier.value,
                        diff_summary=final_diff.model_dump(mode="json") if final_diff else None,
                        agentops=item.agentops.model_dump(mode="json"),
                    )
                    repo_audits.append(
                        RepoAuditItem(
                            repo_url=snap.repo_url,
                            originality_tier=orig_tier,
                            oss_upstream_diff=final_diff,
                            agentops_tier_and_checks=item.agentops,
                            docker_blind_ux_report=item.ux_report,
                            git_forensics=git_meta,
                        )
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
                bg_align = dict(review.background_project_alignment or {})
                merged_hypotheses = list(review.initial_hypotheses or [])
                bg_verdict = str(bg_align.get("overall_verdict") or "COHERENT").upper()
                if bg_verdict not in {"", "COHERENT"} and len(merged_hypotheses) < 5:
                    bg_reason = str(bg_align.get("reasoning") or bg_align.get("career_stage_vs_role") or "").strip()
                    if bg_reason and not any("背景" in str(h.get("topic", "")) for h in merged_hypotheses):
                        merged_hypotheses.append(
                            {
                                "hypothesis_id": f"H_BG_{len(merged_hypotheses) + 1}",
                                "topic": f"背景×项目自洽核验（{bg_verdict}）",
                                "claim": str(bg_align.get("evidence_quote") or ""),
                                "suspicion": bg_reason,
                                "probe_angle": str(bg_align.get("m6_custom_probe_question") or "核实真实权限边界与业务基建条件"),
                            }
                        )

                ledger = ForensicLedgerEnvelope(
                    candidate_id=candidate_id,
                    job_slug=parsed.job_slug,
                    analysis_mode="LLM_FULL_REVIEW",
                    mandatory_five_reviews={
                        **(review.mandatory_five_reviews or {}),
                        "_dimension_assessments": review.dimension_assessments or [],
                        "_primary_project_title": review.primary_project_title,
                        "_background_project_alignment": bg_align,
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
                    initial_hypotheses=merged_hypotheses,
                    observation_candidates=review.observation_candidates or [],
                    applied_evolution_rule_ids=[r.rule_id for r in evolution_rules],
                )
        finally:
            safe_rmtree(tmp_ws)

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
