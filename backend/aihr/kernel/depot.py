# TRACE: M0-FN-04 / M0-DES-04 / M0-IMPL-04 / M0-DEMO-03 -> docs/modules/M0-kernel-studio/functional.md
"""跨模块信封交接仓（EnvelopeDepot）与三大内核只读端口桥接器。"""

from __future__ import annotations

import json
from typing import Any, Callable, Literal, TypeVar

from pydantic import BaseModel

from .db_core import SQLiteKernel
from .envelopes import (
    BlueprintSnapshot,
    EvolutionRuleEnvelope,
    ExamAssessmentEnvelope,
    ExecutiveDossierEnvelope,
    ForensicLedgerEnvelope,
    HardGateCheckInput,
    HardGateHit,
    InterviewAssessmentEnvelope,
    InvitationTokenEnvelope,
    KnowledgeQueryResult,
    ParsedResumeEnvelope,
    ScoringRouteEnvelope,
)
from .security import TokenPurpose, verify_purpose_token

TEnvelope = TypeVar("TEnvelope", bound=BaseModel)

HardGateEvaluatorPort = Callable[[BlueprintSnapshot, HardGateCheckInput], list[HardGateHit]]
KnowledgeBasePort = Callable[..., KnowledgeQueryResult]
EvolutionRulePort = Callable[[str | None, str | None], list[EvolutionRuleEnvelope]]


class HandoffPreconditionError(Exception):
    """前置交接信封缺失或状态未达标阻断（全局映射 HTTP 409 Conflict）。"""

    def __init__(self, missing_stage: str, expected_status: str, detail: str) -> None:
        super().__init__(detail)
        self.missing_stage = missing_stage
        self.expected_status = expected_status
        self.detail = detail

    def to_dict(self) -> dict[str, Any]:
        return {
            "error_code": "HANDOFF_PRECONDITION_FAILED",
            "missing_stage": self.missing_stage,
            "expected_status": self.expected_status,
            "detail": self.detail,
        }


class EnvelopeDepot:
    """十一模块唯一合法的数据交接存储仓与只读内核端口注册表。"""

    def __init__(self, kernel: SQLiteKernel, *, token_secret: str = "") -> None:
        self.kernel = kernel
        self.token_secret = token_secret
        self._hard_gate_port: HardGateEvaluatorPort | None = None
        self._knowledge_port: KnowledgeBasePort | None = None
        self._evolution_rule_port: EvolutionRulePort | None = None

    def publish_envelope(
        self,
        envelope_type: str,
        subject_id: str,
        status_tag: str,
        produced_by: str,
        envelope: BaseModel,
        *,
        version: int | None = None,
    ) -> int:
        payload_json = envelope.model_dump_json()
        with self.kernel.connect() as conn:
            if version is None:
                row = conn.execute(
                    "SELECT COALESCE(MAX(version), 0) AS max_v FROM m0_envelopes WHERE envelope_type=? AND subject_id=?",
                    (envelope_type, subject_id),
                ).fetchone()
                target_version = int(row["max_v"]) + 1
            else:
                target_version = int(version)
            conn.execute(
                """
                INSERT OR REPLACE INTO m0_envelopes
                    (envelope_type, subject_id, version, status_tag, payload_json, produced_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    envelope_type,
                    subject_id,
                    target_version,
                    status_tag,
                    payload_json,
                    produced_by,
                    getattr(envelope, "produced_at", ""),
                ),
            )
        return target_version

    def get_latest_envelope(
        self,
        envelope_type: str,
        subject_id: str,
        model_cls: type[TEnvelope],
        *,
        version: int | None = None,
    ) -> TEnvelope | None:
        with self.kernel.connect() as conn:
            if version is None:
                row = conn.execute(
                    """
                    SELECT payload_json FROM m0_envelopes
                    WHERE envelope_type=? AND subject_id=?
                    ORDER BY version DESC LIMIT 1
                    """,
                    (envelope_type, subject_id),
                ).fetchone()
            else:
                row = conn.execute(
                    """
                    SELECT payload_json FROM m0_envelopes
                    WHERE envelope_type=? AND subject_id=? AND version=?
                    """,
                    (envelope_type, subject_id, int(version)),
                ).fetchone()
        if row is None:
            return None
        return model_cls.model_validate_json(str(row["payload_json"]))

    def list_envelopes_for_subject(self, subject_id: str) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            rows = conn.execute(
                """
                SELECT envelope_type, subject_id, version, status_tag, produced_by, payload_json, created_at
                FROM m0_envelopes WHERE subject_id=? ORDER BY created_at ASC, version ASC
                """,
                (subject_id,),
            ).fetchall()
        return [
            {
                "envelope_type": str(r["envelope_type"]),
                "subject_id": str(r["subject_id"]),
                "version": int(r["version"]),
                "status_tag": str(r["status_tag"]),
                "produced_by": str(r["produced_by"]),
                "created_at": str(r["created_at"]),
                "payload": json.loads(str(r["payload_json"])),
            }
            for r in rows
        ]

    def publish_blueprint(self, snapshot: BlueprintSnapshot) -> int:
        return self.publish_envelope(
            "BlueprintSnapshot",
            snapshot.slug,
            "ACTIVE",
            "M1",
            snapshot,
            version=snapshot.version,
        )

    def require_blueprint(self, job_slug: str, version: int | None = None) -> BlueprintSnapshot:
        snap = self.get_latest_envelope("BlueprintSnapshot", job_slug, BlueprintSnapshot, version=version)
        if snap is None:
            raise HandoffPreconditionError(
                missing_stage="M1 BlueprintSnapshot",
                expected_status="ACTIVE",
                detail=f"岗位 '{job_slug}' 尚未发布有效标准快照，请先在 M1 配置并发布。",
            )
        return snap

    def require_parsed_resume(self, candidate_id: str, *, require_ok: bool = True) -> ParsedResumeEnvelope:
        env = self.get_latest_envelope("ParsedResumeEnvelope", candidate_id, ParsedResumeEnvelope)
        if env is None:
            raise HandoffPreconditionError(
                missing_stage="M2 ParsedResumeEnvelope",
                expected_status="OK" if require_ok else "ANY",
                detail=f"候选人 '{candidate_id}' 尚未完成 M2 简历解析与脱敏。",
            )
        if require_ok and env.parse_status != "OK":
            raise HandoffPreconditionError(
                missing_stage="M2 ParsedResumeEnvelope",
                expected_status="OK",
                detail=(
                    f"前置交接未就绪：候选人 '{candidate_id}' 的简历处于 "
                    f"'{env.parse_status}' 隔离状态（{env.quarantine_reason or '文件异常'}），拒绝带病向下游流转。"
                ),
            )
        return env

    def get_forensic_ledger(self, candidate_id: str) -> ForensicLedgerEnvelope | None:
        return self.get_latest_envelope("ForensicLedgerEnvelope", candidate_id, ForensicLedgerEnvelope)

    def require_forensic_ledger(self, candidate_id: str) -> ForensicLedgerEnvelope:
        env = self.get_forensic_ledger(candidate_id)
        if env is None:
            raise HandoffPreconditionError(
                missing_stage="M3 ForensicLedgerEnvelope",
                expected_status="LLM_FULL_REVIEW",
                detail=f"候选人 '{candidate_id}' 尚未完成 M3 深度查假与实测核验。",
            )
        return env

    def get_scoring_route(self, candidate_id: str) -> ScoringRouteEnvelope | None:
        return self.get_latest_envelope("ScoringRouteEnvelope", candidate_id, ScoringRouteEnvelope)

    def require_scoring_route(self, candidate_id: str) -> ScoringRouteEnvelope:
        env = self.get_scoring_route(candidate_id)
        if env is None:
            raise HandoffPreconditionError(
                missing_stage="M4 ScoringRouteEnvelope",
                expected_status="ROUTED",
                detail=f"候选人 '{candidate_id}' 尚未完成 M4 六维均衡打分与分流。",
            )
        return env

    def require_active_invitation(
        self,
        signed_token: str,
        expected_type: Literal["EXAM", "INTERVIEW"],
        *,
        token_secret: str | None = None,
    ) -> InvitationTokenEnvelope:
        secret = token_secret if token_secret is not None else self.token_secret
        purpose: TokenPurpose = expected_type
        claims = verify_purpose_token(signed_token, purpose, secret)
        candidate_id = str(claims.get("candidate_id", ""))
        subject_key = f"{candidate_id}:{expected_type}"
        env = self.get_latest_envelope("InvitationTokenEnvelope", subject_key, InvitationTokenEnvelope)
        if env is None:
            env = self.get_latest_envelope("InvitationTokenEnvelope", candidate_id, InvitationTokenEnvelope)
        if env is None or env.signed_token != signed_token or env.invite_type != expected_type:
            raise HandoffPreconditionError(
                missing_stage="M5 InvitationTokenEnvelope",
                expected_status="SENT",
                detail=f"交接仓中未找到对应的 {expected_type} 邀请记录，禁止抢跑访问。",
            )
        if env.outbox_status != "SENT":
            raise HandoffPreconditionError(
                missing_stage="M5 InvitationTokenEnvelope",
                expected_status="SENT",
                detail=(
                    f"前置交接未就绪：该 {expected_type} 邀请当前处于 "
                    f"'{env.outbox_status}'，需经 M5 批准发送激活后方可进入。"
                ),
            )
        return env

    def get_exam_assessment(self, candidate_id: str) -> ExamAssessmentEnvelope | None:
        return self.get_latest_envelope("ExamAssessmentEnvelope", candidate_id, ExamAssessmentEnvelope)

    def get_interview_assessment(self, candidate_id: str) -> InterviewAssessmentEnvelope | None:
        return self.get_latest_envelope("InterviewAssessmentEnvelope", candidate_id, InterviewAssessmentEnvelope)

    def get_executive_dossier(self, candidate_id: str) -> ExecutiveDossierEnvelope | None:
        return self.get_latest_envelope("ExecutiveDossierEnvelope", candidate_id, ExecutiveDossierEnvelope)

    def get_candidate_portal_status(self, candidate_id: str) -> dict[str, Any]:
        # TRACE: M0-FN-04 / M2-FN-01 -> 面向求职者的脱敏进度快照（严禁透出内部打分与红方战术词）
        parsed = self.get_latest_envelope("ParsedResumeEnvelope", candidate_id, ParsedResumeEnvelope)
        if parsed is None:
            raise KeyError(candidate_id)

        route_env = self.get_scoring_route(candidate_id)
        exam_inv = self.get_latest_envelope("InvitationTokenEnvelope", f"{candidate_id}:EXAM", InvitationTokenEnvelope)
        itv_inv = self.get_latest_envelope("InvitationTokenEnvelope", f"{candidate_id}:INTERVIEW", InvitationTokenEnvelope)
        exam_env = self.get_exam_assessment(candidate_id)
        interview_env = self.get_interview_assessment(candidate_id)

        if parsed.parse_status != "OK":
            stage = "QUARANTINED"
            stage_title = "简历文件待重新上传"
            stage_message = "简历未能正常解析（可能已加密或损坏），请导出标准文字版 PDF 或 Markdown 后重新投递。"
        elif interview_env is not None and interview_env.interview_status == "COMPLETED":
            stage = "INTERVIEW_COMPLETED"
            stage_title = "已完成全部在线测评"
            stage_message = "感谢完成技术深聊，招聘团队将综合评估后与你联系。"
        elif itv_inv is not None and itv_inv.outbox_status == "SENT":
            stage = "INTERVIEW_READY"
            stage_title = "笔试已通过 · 请进入 AI 技术面试"
            stage_message = "你已通过实战笔试，请点击下方按钮进入免摄像头全屏技术深聊（约 6～9 轮）。"
        elif exam_env is not None and exam_env.exam_status in ("GRADED", "EXPIRED"):
            if exam_env.passed:
                stage = "PENDING_INTERVIEW_APPROVAL"
                stage_title = "笔试已通过 · 待发面试通知"
                stage_message = "笔试已完成并达标，面试链接激活后刷新本页即可进入。"
            else:
                stage = "EXAM_FINISHED"
                stage_title = "实战笔试已结束"
                stage_message = "笔试答卷已归档，感谢你的时间与参与。"
        elif exam_inv is not None and exam_inv.outbox_status == "SENT":
            stage = "EXAM_READY"
            stage_title = "初筛已通过 · 请进入 45 分钟实战笔试"
            stage_message = "本次笔试允许使用本地 IDE 与 AI 编程工具，包含迷你 Agent 项目搭建与 3 道实战场景问答。"
        elif exam_inv is not None and exam_inv.outbox_status == "BLOCKED_INVALID_EMAIL":
            stage = "EMAIL_UNVERIFIED"
            stage_title = "邮箱待人工核对"
            stage_message = "填写的联系邮箱未在简历正文中检出，已转人工核对；也可确认简历正文包含该邮箱后重新投递。"
        elif route_env is not None and route_env.route_decision.value in ("HARD_REJECTED", "ARCHIVED_LOW_FIT"):
            stage = "NOT_SELECTED"
            stage_title = "简历已完成评估"
            stage_message = "当前岗位阶段要求暂未完全匹配，简历已存入人才库，感谢投递。"
        elif route_env is None:
            stage = "SCREENING_IN_PROGRESS"
            stage_title = "简历初筛评估进行中"
            stage_message = "简历已接收并完成隐私脱敏，AI 正在进行初筛核验（约 1 分钟），本页将自动刷新显示笔试入口。"
        else:
            stage = "PENDING_REVIEW"
            stage_title = "简历初筛复核中"
            stage_message = "简历已接收并完成脱敏，正在审核中，请保存本页或凭投递编号与邮箱稍后查询笔试入口。"

        exam_completed = bool(exam_env is not None and exam_env.exam_status == "GRADED")
        exam_passed = bool(exam_env.passed) if exam_completed and exam_env is not None else None
        interview_completed = bool(interview_env is not None and interview_env.interview_status == "COMPLETED")

        return {
            "candidate_id": candidate_id,
            "job_slug": parsed.job_slug,
            "parse_status": parsed.parse_status,
            "stage": stage,
            "stage_title": stage_title,
            "stage_message": stage_message,
            "exam_path": f"/exam/{exam_inv.signed_token}" if (exam_inv is not None and exam_inv.outbox_status == "SENT") else None,
            "interview_path": f"/interview/{itv_inv.signed_token}" if (itv_inv is not None and itv_inv.outbox_status == "SENT") else None,
            "exam_completed": exam_completed,
            "exam_passed": exam_passed,
            "interview_completed": interview_completed,
        }

    def register_hard_gate_evaluator(self, fn: HardGateEvaluatorPort) -> None:
        self._hard_gate_port = fn

    def evaluate_hard_gates(self, snapshot: BlueprintSnapshot, gate_input: HardGateCheckInput) -> list[HardGateHit]:
        if self._hard_gate_port is None:
            return []
        return self._hard_gate_port(snapshot, gate_input)

    def register_knowledge_port(self, fn: KnowledgeBasePort) -> None:
        self._knowledge_port = fn

    def query_knowledge(
        self,
        query_text: str,
        *,
        asset_types: list[str] | None = None,
        job_slug: str | None = None,
        top_k: int = 5,
    ) -> KnowledgeQueryResult:
        if self._knowledge_port is None:
            return KnowledgeQueryResult(retrieval_mode="port_unmounted", hits=[])
        return self._knowledge_port(query_text, asset_types=asset_types, job_slug=job_slug, top_k=top_k)

    def register_evolution_rule_port(self, fn: EvolutionRulePort) -> None:
        self._evolution_rule_port = fn

    def get_active_evolution_rules(
        self,
        job_slug: str | None = None,
        target_stage: str | None = None,
    ) -> list[EvolutionRuleEnvelope]:
        if self._evolution_rule_port is None:
            return []
        return self._evolution_rule_port(job_slug, target_stage)

    def port_status(self) -> dict[str, bool]:
        return {
            "HardGateEvaluatorPort": self._hard_gate_port is not None,
            "KnowledgeBasePort": self._knowledge_port is not None,
            "EvolutionRulePort": self._evolution_rule_port is not None,
        }
