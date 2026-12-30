# TRACE: M0-FN-01 / M0-DES-01 / M0-IMPL-01 / M0-DEMO-01 -> docs/modules/M0-kernel-studio/functional.md
"""十大不可变跨模块交接信封、共享枚举与四格沙盘契约（对齐 docs/00-BASELINE-CHARTER.md 第二节）。"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class _FrozenEnvelope(BaseModel):
    """所有跨模块交接信封基类：严格只读，下游严禁原地篡改上游原件。"""

    model_config = ConfigDict(frozen=True)
    schema_version: str = "2.0"
    produced_at: str = Field(default_factory=utc_now_iso)


# ---------- 共享枚举 ----------


class RouteDecision(str, Enum):
    QUARANTINE_RETRY = "QUARANTINE_RETRY"
    HARD_REJECTED = "HARD_REJECTED"
    ARCHIVED_LOW_FIT = "ARCHIVED_LOW_FIT"
    PAUSED_GRAY_REVIEW = "PAUSED_GRAY_REVIEW"
    EXAM_ELIGIBLE = "EXAM_ELIGIBLE"


class RiskTier(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class VerdictTier(str, Enum):
    STRONG_RECOMMEND = "STRONG_RECOMMEND"
    RECOMMEND_DOWNGRADED = "RECOMMEND_DOWNGRADED"
    GRAY_HUMAN_REVIEW = "GRAY_HUMAN_REVIEW"
    REJECT_FABRICATION = "REJECT_FABRICATION"
    REJECT_CAPABILITY = "REJECT_CAPABILITY"


class AiUsageProfile(str, Enum):
    GENUINE_AI_DRIVER = "GENUINE_AI_DRIVER"
    PACKAGED_TEMPLATE_JUNIOR = "PACKAGED_TEMPLATE_JUNIOR"
    HIGH_RISK_FAB_OR_COPILOT = "HIGH_RISK_FAB_OR_COPILOT"


class KnowledgeAssetType(str, Enum):
    CANDIDATE_RESUME = "CANDIDATE_RESUME"
    PROJECT_SLICE = "PROJECT_SLICE"
    GOLD_BENCHMARK_RESUME = "GOLD_BENCHMARK_RESUME"
    TECH_STACK_GRAPH = "TECH_STACK_GRAPH"
    TEMPLATE_AND_OSS_FINGERPRINT = "TEMPLATE_AND_OSS_FINGERPRINT"
    FREEFORM_INTEL = "FREEFORM_INTEL"


class OriginalityTier(str, Enum):
    ORIGINAL_PERSONAL_TOY = "ORIGINAL_PERSONAL_TOY"
    ORIGINAL_FULL_PROJECT = "ORIGINAL_FULL_PROJECT"
    OSS_COSMETIC_FORK = "OSS_COSMETIC_FORK"
    OSS_SUBSTANTIVE_CONTRIBUTION = "OSS_SUBSTANTIVE_CONTRIBUTION"
    NO_PUBLIC_REPO = "NO_PUBLIC_REPO"


class FocusViolationLevel(str, Enum):
    CLEAN = "CLEAN"
    WARN = "WARN"
    CRITICAL = "CRITICAL"


class HandoffEventType(str, Enum):
    BLUEPRINT_PUBLISHED = "blueprint.published"
    RESUME_PARSED = "resume.parsed"
    KNOWLEDGE_INDEXED = "knowledge.indexed"
    FORENSICS_COMPLETED = "forensics.completed"
    SCORING_ROUTED = "scoring.routed"
    INVITATION_UPDATED = "invitation.updated"
    EXAM_GRADED = "exam.graded"
    INTERVIEW_COMPLETED = "interview.completed"
    DOSSIER_SYNTHESIZED = "dossier.synthesized"
    EVOLUTION_RULE_PUBLISHED = "evolution.rule_published"


# ---------- 子结构 ----------


class RubricDimension(BaseModel):
    model_config = ConfigDict(frozen=True)
    dim_id: str
    title: str
    weight: float = Field(gt=0.0, le=0.25)
    anchors: dict[str, str] = Field(default_factory=dict)


class InterviewFocusPolicy(BaseModel):
    model_config = ConfigDict(frozen=True)
    warn_limit: int = 1
    critical_limit: int = 3
    auto_submit_on_critical: bool = False


class TamperingSignal(BaseModel):
    model_config = ConfigDict(frozen=True)
    signal_type: str
    page: int | None = None
    excerpt: str
    detail: str = ""


class IdentityVaultData(BaseModel):
    model_config = ConfigDict(frozen=True)
    raw_name: str = ""
    raw_email: str = ""
    email_verified: bool = False
    verification_reason: str = ""


class BlindEvalViewData(BaseModel):
    model_config = ConfigDict(frozen=True)
    redacted_text: str
    time_spans: list[str] = Field(default_factory=list)
    repo_urls: list[str] = Field(default_factory=list)
    background_cues: list[str] = Field(default_factory=list)


class ShadowBacktestResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    caught_risk_count: int = 0
    gold_false_positive_rate: float = 0.0
    sample_size: int = 0


class OssUpstreamDiff(BaseModel):
    model_config = ConfigDict(frozen=True)
    upstream_repo: str = ""
    net_changed_files: int = 0
    diff_summary: str = ""
    llm_contribution_assessment: str = ""


class AgentOpsCheckResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    tier: str = "T1"
    triggered_checks: list[dict[str, Any]] = Field(default_factory=list)
    readme_vs_runtime_gaps: list[str] = Field(default_factory=list)
    score: float = 0.0


class DockerBlindUxReport(BaseModel):
    model_config = ConfigDict(frozen=True)
    boot_status: str = "NOT_RUN"
    docs_blocked_verified: bool = True
    journey_score: float = 0.0
    logic_score: float = 0.0
    ux_score: float = 0.0
    error_recovery_score: float = 0.0
    completeness_score: float = 0.0
    user_trace: list[dict[str, Any]] = Field(default_factory=list)
    screenshots: list[str] = Field(default_factory=list)
    found_bugs: list[str] = Field(default_factory=list)


class RepoAuditItem(BaseModel):
    model_config = ConfigDict(frozen=True)
    repo_url: str = ""
    originality_tier: OriginalityTier = OriginalityTier.NO_PUBLIC_REPO
    oss_upstream_diff: OssUpstreamDiff | None = None
    agentops_tier_and_checks: AgentOpsCheckResult | None = None
    docker_blind_ux_report: DockerBlindUxReport | None = None
    git_forensics: dict[str, Any] = Field(default_factory=dict)


class DimensionScore(BaseModel):
    model_config = ConfigDict(frozen=True)
    dim_id: str
    title: str
    raw_level: int = 0
    effective_level: int = 0
    evidence_quote: str = ""
    downgraded: bool = False
    raw_weight: float = 0.0
    effective_weight: float = 0.0
    is_missing: bool = False


class ConfidenceAdjustment(BaseModel):
    model_config = ConfigDict(frozen=True)
    code: str
    delta: float
    decay_factor: float = 1.0
    reason: str


class AntiCheatEvent(BaseModel):
    model_config = ConfigDict(frozen=True)
    event_type: Literal[
        "COPY_BLOCKED",
        "PASTE_BLOCKED",
        "IME_ANOMALY",
        "SPLIT_SCREEN_SUSPECTED",
        "FULLSCREEN_EXIT",
        "WINDOW_BLUR",
    ]
    detail: str = ""
    duration_ms: int = 0
    occurred_at: str = Field(default_factory=utc_now_iso)


# ---------- 十大不可变跨模块交接信封 ----------


class BlueprintSnapshot(_FrozenEnvelope):
    """M1 -> M2..M10：岗位要求与淘汰红线版本化快照。"""

    slug: str
    title: str
    department: str = "研发中心"
    summary: str = ""
    rubric_dimensions: list[RubricDimension] = Field(default_factory=list)
    tech_release_catalog: dict[str, str] = Field(default_factory=dict)
    template_skeletons: list[str] = Field(default_factory=list)
    hard_requirements: list[str] = Field(default_factory=list)
    thresholds: dict[str, float] = Field(
        default_factory=lambda: {
            "pass_cap": 65.0,
            "gray_auth": 60.0,
            "exam_pass": 60.0,
            "max_dim_weight": 0.25,
        }
    )
    outbound_mode: Literal["APPROVAL_GATE", "FULL_AUTO"] = "APPROVAL_GATE"
    exam_cartridge_id: str = "ai-agent-project-challenge-v2"
    exam_duration_minutes: int = 45
    interview_playbook_id: str = "ai-agent-holistic-freeflow-v2"
    interview_focus_policy: InterviewFocusPolicy = Field(default_factory=InterviewFocusPolicy)
    version: int = 1


class ParsedResumeEnvelope(_FrozenEnvelope):
    """M2 -> M3/M4/M9(盲评), M5/M8(受控实名)。"""

    candidate_id: str
    job_slug: str
    blueprint_version: int = 1
    source_sha256: str
    source_filename: str
    channel: str = "manual_import"
    parse_status: Literal["OK", "QUARANTINE_RETRY"] = "OK"
    quarantine_reason: str = ""
    tampering_signals: list[TamperingSignal] = Field(default_factory=list)
    identity_vault: IdentityVaultData = Field(default_factory=IdentityVaultData)
    blind_eval_view: BlindEvalViewData


class KnowledgeSyncEnvelope(_FrozenEnvelope):
    """M9 -> M3/M7/M10/M8：知识库资产索引同步回执。"""

    doc_id: str
    asset_type: KnowledgeAssetType
    job_slug: str | None = None
    source_ref: str = ""
    title: str
    tags: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    content_digest: str
    index_status: Literal["INDEXED", "UPDATED", "ARCHIVED"] = "INDEXED"
    version: int = 1


class EvolutionRuleEnvelope(_FrozenEnvelope):
    """M10 -> M3/M4/M7/M9：经影子回测与人工批准的审查经验规则。"""

    rule_id: str
    version: int = 1
    job_slug: str
    target_stage: Literal["M3_REVIEW_APPENDIX", "M4_WEIGHT_HINT", "M7_PROBE_FOCUS"] = "M3_REVIEW_APPENDIX"
    title: str
    judgment_guide: str
    positive_examples: list[str] = Field(default_factory=list)
    negative_examples: list[str] = Field(default_factory=list)
    shadow_backtest: ShadowBacktestResult = Field(default_factory=ShadowBacktestResult)
    status: Literal["ACTIVE", "ROLLED_BACK", "DISABLED"] = "ACTIVE"
    approved_by: str


class ForensicLedgerEnvelope(_FrozenEnvelope):
    """M3 -> M4/M6/M7/M8/M10：全量 LLM 深度审查与盲盒实测账本。"""

    candidate_id: str
    job_slug: str
    analysis_mode: Literal["LLM_FULL_REVIEW", "QUARANTINE_RETRY"] = "LLM_FULL_REVIEW"
    mandatory_five_reviews: dict[str, Any] = Field(default_factory=dict)
    open_ended_insights: list[dict[str, Any]] = Field(default_factory=list)
    kb_similarity_and_benchmark: dict[str, Any] = Field(default_factory=dict)
    repo_audits: list[RepoAuditItem] = Field(default_factory=list)
    initial_hypotheses: list[dict[str, Any]] = Field(default_factory=list)
    observation_candidates: list[dict[str, Any]] = Field(default_factory=list)
    applied_evolution_rule_ids: list[str] = Field(default_factory=list)


class ScoringRouteEnvelope(_FrozenEnvelope):
    """M4 -> M5/M8/M10：六维防失衡评分与五态分流信封。"""

    candidate_id: str
    job_slug: str
    blueprint_version: int = 1
    analysis_mode: str = "BALANCED_SIX_DIM"
    dimension_scores: list[DimensionScore] = Field(default_factory=list)
    weight_cap_verified: bool = True
    coverage_ratio: str = "6/6"
    adjustments: list[ConfidenceAdjustment] = Field(default_factory=list)
    capability_score: float = 0.0
    authenticity_confidence: float = 0.0
    total_balanced_score: float = 0.0
    risk_tier: RiskTier = RiskTier.LOW
    hard_gate_hits: list[str] = Field(default_factory=list)
    route_decision: RouteDecision = RouteDecision.PAUSED_GRAY_REVIEW
    routing_reason: str = ""


class InvitationTokenEnvelope(_FrozenEnvelope):
    """M5 -> M6/M7/M8/M10：发函审批状态与专属准入令牌信封。"""

    outbox_id: str
    candidate_id: str
    job_slug: str
    invite_type: Literal["EXAM", "INTERVIEW"]
    outbox_status: Literal["PENDING_APPROVAL", "SENT", "BLOCKED_INVALID_EMAIL"]
    signed_token: str
    workbench_path: str
    approved_by: str = ""
    sent_at: str = ""


class ExamAssessmentEnvelope(_FrozenEnvelope):
    """M6 -> M5/M7/M8/M10：45 分钟开放工具迷你 Agent 项目实战与场景问答结果（无 90s Diff 追问）。"""

    exam_session_id: str
    candidate_id: str
    job_slug: str
    cartridge_id: str = "ai-agent-project-challenge-v2"
    duration_minutes: int = 45
    exam_status: Literal["IN_PROGRESS", "GRADED", "EXPIRED"] = "GRADED"
    part1_code_score: float = 0.0  # 迷你 Agent 项目总分（70 分 = 黑盒 45 + 架构审阅 25）
    blackbox_score: float = 0.0
    arch_review_score: float = 0.0
    part1_test_breakdown: dict[str, Any] = Field(default_factory=dict)
    part2_design_score: float = 0.0  # 实战场景问答（30 分）
    design_notes: list[str] = Field(default_factory=list)
    exam_total_score: float = 0.0
    passed: bool = False
    basic_telemetry: dict[str, Any] = Field(
        default_factory=lambda: {"blur_count": 0, "max_paste_chars": 0, "smoke_runs": 0, "note_only": True}
    )
    hard_gate_hit: str | None = None


class InterviewAssessmentEnvelope(_FrozenEnvelope):
    """M7 -> M8/M10：免摄像头五维全息人物侧写自由追问面试与前端防作弊记录。"""

    interview_session_id: str
    candidate_id: str
    job_slug: str
    playbook_id: str = "ai-agent-holistic-freeflow-v2"
    interview_status: Literal["IN_PROGRESS", "COMPLETED"] = "COMPLETED"
    turns: list[dict[str, Any]] = Field(default_factory=list)
    resolved_hypotheses: list[dict[str, Any]] = Field(default_factory=list)
    person_portrait: dict[str, Any] = Field(default_factory=dict)
    anti_cheat_events: list[AntiCheatEvent] = Field(default_factory=list)
    focus_violation_level: FocusViolationLevel = FocusViolationLevel.CLEAN
    verified_capability_score: float = 0.0
    verified_authenticity_confidence: float = 0.0
    flags: list[str] = Field(default_factory=list)


class ExecutiveDossierEnvelope(_FrozenEnvelope):
    """M8 -> 终审拍板 / M9(标杆收藏) / M10(闭环复盘)。"""

    dossier_id: str
    candidate_id: str
    job_slug: str
    verdict_tier: VerdictTier = VerdictTier.GRAY_HUMAN_REVIEW
    claimed_balanced_score: float = 0.0
    verified_capability_score: float = 0.0
    water_squeezed_delta: float = 0.0
    authenticity_confidence: float = 0.0
    product_ux_summary: str = ""
    oss_originality_summary: str = ""
    focus_violation_level: FocusViolationLevel = FocusViolationLevel.CLEAN
    ai_usage_profile: AiUsageProfile = AiUsageProfile.PACKAGED_TEMPLATE_JUNIOR
    claim_reality_matrix: list[dict[str, Any]] = Field(default_factory=list)
    decisive_moments: list[dict[str, Any]] = Field(default_factory=list)
    final_round_ammo: list[str] = Field(default_factory=list)
    summary: str = ""


# ---------- 三大内核只读端口契约 ----------


class HardGateCheckInput(BaseModel):
    model_config = ConfigDict(frozen=True)
    candidate_id: str
    job_slug: str
    tampering_signals: list[TamperingSignal] = Field(default_factory=list)
    unmet_hard_requirements: list[str] = Field(default_factory=list)
    exam_expired: bool = False


class HardGateHit(BaseModel):
    model_config = ConfigDict(frozen=True)
    rule_id: str
    reason: str
    evidence: str = ""


class KnowledgeQueryHit(BaseModel):
    model_config = ConfigDict(frozen=True)
    doc_id: str
    asset_type: KnowledgeAssetType
    title: str
    excerpt: str
    score: float
    upstream_repo_url: str = ""
    tags: list[str] = Field(default_factory=list)


class KnowledgeQueryResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    retrieval_mode: str = "local_bm25_skeleton"
    hits: list[KnowledgeQueryHit] = Field(default_factory=list)


# ---------- 四格沙盘与交接事件契约 ----------


class WorkflowStepTrace(BaseModel):
    model_config = ConfigDict(frozen=True)
    seq: int
    title: str
    status: Literal["PASS", "WARN", "BLOCKED", "INFO"] = "PASS"
    detail: str
    duration_ms: float = 0.0


class HandoffEventRecord(BaseModel):
    model_config = ConfigDict(frozen=True)
    event_id: str
    event_type: HandoffEventType
    producer_module: str
    subject_id: str
    target_modules: list[str] = Field(default_factory=list)
    dispatch_status: str
    detail: str = ""
    created_at: str = Field(default_factory=utc_now_iso)


class DemoRunResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    module_id: str
    scenario_id: str
    title: str
    upstream_inputs: list[dict[str, Any]] = Field(default_factory=list)
    steps: list[WorkflowStepTrace] = Field(default_factory=list)
    output_envelope: dict[str, Any] | None = None
    emitted_events: list[HandoffEventRecord] = Field(default_factory=list)


CANONICAL_ENVELOPE_CLASSES: dict[str, type[_FrozenEnvelope]] = {
    "BlueprintSnapshot": BlueprintSnapshot,
    "ParsedResumeEnvelope": ParsedResumeEnvelope,
    "KnowledgeSyncEnvelope": KnowledgeSyncEnvelope,
    "EvolutionRuleEnvelope": EvolutionRuleEnvelope,
    "ForensicLedgerEnvelope": ForensicLedgerEnvelope,
    "ScoringRouteEnvelope": ScoringRouteEnvelope,
    "InvitationTokenEnvelope": InvitationTokenEnvelope,
    "ExamAssessmentEnvelope": ExamAssessmentEnvelope,
    "InterviewAssessmentEnvelope": InterviewAssessmentEnvelope,
    "ExecutiveDossierEnvelope": ExecutiveDossierEnvelope,
}
