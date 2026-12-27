# TRACE: M5-FN-01 / M5-FN-02 / M5-FN-03 / M5-IMPL-01 / M5-IMPL-02 / M5-IMPL-03 -> docs/modules/M5-outbox-gate/functional.md
"""M5 人工复核与双向发信门禁服务（承接 M4 scoring.routed 与 M6 exam.graded）。"""

from __future__ import annotations

import uuid
from typing import Literal

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot, HandoffPreconditionError
from aihr.kernel.envelopes import (
    HandoffEventType,
    InvitationTokenEnvelope,
    RouteDecision,
    utc_now_iso,
)
from aihr.kernel.handoff import HandoffBus, HandoffEvent
from aihr.kernel.security import sign_purpose_token

from .store import OutboxStore
from .transports import LocalOutboxTransport, OutboundTransportProtocol


class OutboxGateService:
    def __init__(
        self,
        kernel: SQLiteKernel,
        depot: EnvelopeDepot,
        handoff_bus: HandoffBus,
        transport: OutboundTransportProtocol | None = None,
    ) -> None:
        self.kernel = kernel
        self.depot = depot
        self.handoff_bus = handoff_bus
        self.transport: OutboundTransportProtocol = transport or LocalOutboxTransport()
        self.store = OutboxStore(kernel)

    def _publish_invitation(self, env: InvitationTokenEnvelope, *, emit_event: bool = True) -> InvitationTokenEnvelope:
        self.store.save_outbox(env)
        subject_key = f"{env.candidate_id}:{env.invite_type}"
        self.depot.publish_envelope("InvitationTokenEnvelope", subject_key, env.outbox_status, "M5", env)
        if emit_event:
            self.handoff_bus.emit(
                HandoffEventType.INVITATION_UPDATED,
                "M5",
                env.candidate_id,
                f"{env.invite_type} 邀请状态更新为 {env.outbox_status}",
            )
        return env

    def _create_invitation_draft(
        self,
        *,
        candidate_id: str,
        job_slug: str,
        invite_type: Literal["EXAM", "INTERVIEW"],
        emit_event: bool = True,
    ) -> InvitationTokenEnvelope:
        existing = self.store.find_outbox_for_candidate(candidate_id, invite_type)
        if existing is not None:
            return existing

        parsed = self.depot.require_parsed_resume(candidate_id, require_ok=False)
        blueprint = self.depot.require_blueprint(job_slug)
        vault = parsed.identity_vault

        token = sign_purpose_token(
            {"candidate_id": candidate_id, "job_slug": job_slug},
            invite_type,
            self.depot.token_secret,
        )
        workbench_path = f"/exam/{token}" if invite_type == "EXAM" else f"/interview/{token}"
        outbox_id = f"obx_{uuid.uuid4().hex[:10]}"

        # 回邮未命中简历原文时强制阻断发送，防止退信或伪造邮箱
        if not vault.email_verified:
            env = InvitationTokenEnvelope(
                outbox_id=outbox_id,
                candidate_id=candidate_id,
                job_slug=job_slug,
                invite_type=invite_type,
                outbox_status="BLOCKED_INVALID_EMAIL",
                signed_token=token,
                workbench_path=workbench_path,
            )
            return self._publish_invitation(env, emit_event=emit_event)

        if blueprint.outbound_mode == "FULL_AUTO":
            subject = "AIHR 45 分钟迷你 Agent 实战笔试邀请" if invite_type == "EXAM" else "AIHR 免摄像头 AI 技术深聊邀请"
            self.transport.send(to_email=vault.raw_email, subject=subject, body=f"请打开专属链接进入：{workbench_path}")
            env = InvitationTokenEnvelope(
                outbox_id=outbox_id,
                candidate_id=candidate_id,
                job_slug=job_slug,
                invite_type=invite_type,
                outbox_status="SENT",
                signed_token=token,
                workbench_path=workbench_path,
                approved_by="FULL_AUTO",
                sent_at=utc_now_iso(),
            )
            return self._publish_invitation(env, emit_event=emit_event)

        env = InvitationTokenEnvelope(
            outbox_id=outbox_id,
            candidate_id=candidate_id,
            job_slug=job_slug,
            invite_type=invite_type,
            outbox_status="PENDING_APPROVAL",
            signed_token=token,
            workbench_path=workbench_path,
        )
        return self._publish_invitation(env, emit_event=emit_event)

    def ingest_scoring_route(self, candidate_id: str) -> InvitationTokenEnvelope | None:
        route = self.depot.require_scoring_route(candidate_id)
        if route.route_decision == RouteDecision.PAUSED_GRAY_REVIEW:
            self.store.upsert_gray_review(
                candidate_id=candidate_id,
                job_slug=route.job_slug,
                status="PENDING_REVIEW",
                note=route.routing_reason,
            )
            return None
        if route.route_decision == RouteDecision.EXAM_ELIGIBLE:
            return self._create_invitation_draft(
                candidate_id=candidate_id,
                job_slug=route.job_slug,
                invite_type="EXAM",
            )
        return None

    def decide_gray(
        self,
        candidate_id: str,
        decision: Literal["approve_exam", "reject"],
        reviewer: str,
        note: str = "",
    ) -> InvitationTokenEnvelope | None:
        route = self.depot.require_scoring_route(candidate_id)
        if decision == "reject":
            self.store.upsert_gray_review(
                candidate_id=candidate_id,
                job_slug=route.job_slug,
                status="REJECTED",
                reviewer=reviewer,
                note=note,
            )
            return None
        self.store.upsert_gray_review(
            candidate_id=candidate_id,
            job_slug=route.job_slug,
            status="APPROVED_EXAM",
            reviewer=reviewer,
            note=note,
        )
        return self._create_invitation_draft(
            candidate_id=candidate_id,
            job_slug=route.job_slug,
            invite_type="EXAM",
        )

    def enqueue_interview_after_exam(self, candidate_id: str) -> InvitationTokenEnvelope | None:
        exam = self.depot.get_exam_assessment(candidate_id)
        if exam is None or not exam.passed:
            return None
        return self._create_invitation_draft(
            candidate_id=candidate_id,
            job_slug=exam.job_slug,
            invite_type="INTERVIEW",
        )

    def approve_and_send(self, outbox_id: str, reviewer: str = "hr_admin") -> InvitationTokenEnvelope:
        env = self.store.get_outbox(outbox_id)
        if env is None:
            raise KeyError(f"未找到待发信函：{outbox_id}")
        if env.outbox_status == "BLOCKED_INVALID_EMAIL":
            raise HandoffPreconditionError(
                missing_stage="M2 IdentityVault.email_verified",
                expected_status="True",
                detail="该候选人回邮未在简历原文中逐字命中，已硬阻断发送，请人工核对邮箱后再处理。",
            )
        if env.outbox_status == "SENT":
            return env

        parsed = self.depot.require_parsed_resume(env.candidate_id, require_ok=False)
        subject = "AIHR 45 分钟迷你 Agent 实战笔试邀请" if env.invite_type == "EXAM" else "AIHR 免摄像头 AI 技术深聊邀请"
        self.transport.send(
            to_email=parsed.identity_vault.raw_email,
            subject=subject,
            body=f"请打开专属链接进入：{env.workbench_path}",
        )
        updated = env.model_copy(
            update={
                "outbox_status": "SENT",
                "approved_by": reviewer,
                "sent_at": utc_now_iso(),
            }
        )
        return self._publish_invitation(updated, emit_event=True)

    # ---------- HandoffBus 双向订阅处理器 ----------

    def on_scoring_routed(self, event: HandoffEvent) -> None:
        try:
            self.ingest_scoring_route(event.subject_id)
        except Exception:
            return

    def on_exam_graded(self, event: HandoffEvent) -> None:
        try:
            self.enqueue_interview_after_exam(event.subject_id)
        except Exception:
            return
