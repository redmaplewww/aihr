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
