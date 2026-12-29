# TRACE: M6-FN-01..04 / M6-DES-01..04 / M6-IMPL-01..04 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 45 分钟开放工具迷你 Agent 项目实战与场景问答服务（强制 UTF-8 沙箱、零 90s 弹窗）。"""

from __future__ import annotations

from threading import Lock, RLock
import time
import uuid
from _thread import RLock
from threading import Lock
from typing import Any, Callable

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot, HandoffPreconditionError
from aihr.kernel.envelopes import ExamAssessmentEnvelope, HandoffEventType, HardGateCheckInput, InvitationTokenEnvelope
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import LLMTransientError, OpenAICompatibleGateway

from .cartridges import (
    CARTRIDGE_ID,
    build_starter_zip_bytes,
    build_variant_for_candidate,
    extract_uploaded_zip_bytes,
    validate_project_files,
)
from .design_grader import ShortDesignGrader
from .sandbox import IsolatedPythonSandbox
from .store import ExamStore


class ExamService:
    def __init__(
        self,
        kernel: SQLiteKernel,
        depot: EnvelopeDepot,
        handoff_bus: HandoffBus,
        gateway: OpenAICompatibleGateway | None = None,
        clock_fn: Callable[[], float] | None = None,
    ) -> None:
        self.kernel = kernel
        self.depot = depot
        self.handoff_bus = handoff_bus
        self.gateway = gateway
        self.clock_fn = clock_fn or time.time
        self.sandbox = IsolatedPythonSandbox(timeout_seconds=2.5)
        self.design_grader = ShortDesignGrader(gateway)
        self.store = ExamStore(kernel)
        self._locks_guard = Lock()
        self._candidate_locks: dict[str, RLock] = {}

    def _candidate_lock(self, candidate_id: str) -> RLock:
        # Serialize same-candidate mutations within this service process.
        with self._locks_guard:
            return self._candidate_locks.setdefault(candidate_id, RLock())

    def _seal_expired(self, sess: dict[str, Any]) -> ExamAssessmentEnvelope:
        # Caller holds the candidate lock and has established that the deadline passed.
        internal = dict(sess["internal"])
        bp = self.depot.require_blueprint(sess["job_slug"])
        hits = self.depot.evaluate_hard_gates(
            bp,
            HardGateCheckInput(candidate_id=sess["candidate_id"], job_slug=sess["job_slug"], exam_expired=True),
        )
        hit_id = hits[0].rule_id if hits else "GATE_EXAM_EXPIRED"
        env = ExamAssessmentEnvelope(
            exam_session_id=sess["exam_session_id"],
            candidate_id=sess["candidate_id"],
            job_slug=sess["job_slug"],
            cartridge_id=str(internal.get("cartridge_id", CARTRIDGE_ID)),
            duration_minutes=int(internal.get("duration_minutes", 45)),
            exam_status="EXPIRED",
            exam_total_score=0.0,
            passed=False,
            basic_telemetry=internal.get("basic_telemetry") or {},
            hard_gate_hit=hit_id,
        )
        self.store.save_session(
            exam_session_id=env.exam_session_id,
            candidate_id=env.candidate_id,
            job_slug=env.job_slug,
            exam_status="EXPIRED",
            internal_state=internal,
            envelope=env,
        )
        self.depot.publish_envelope("ExamAssessmentEnvelope", env.candidate_id, "EXPIRED", "M6", env)
        return env

    def _expire_if_past_deadline(self, sess: dict[str, Any]) -> dict[str, Any]:
        """实时校验 45 分钟硬截止时间，防止未触发 sweep_expired 时超时继续作答或交卷。"""
        if sess["exam_status"] != "IN_PROGRESS":
            return sess
        deadline_ts = float(sess["internal"].get("deadline_ts", 0.0))
        if deadline_ts <= 0.0 or self.clock_fn() <= deadline_ts:
            return sess
        env = self._seal_expired(sess)
        return {**sess, "exam_status": "EXPIRED", "envelope": env}

    @staticmethod
    def _normalize_files(
        internal: dict[str, Any],
        project_files: dict[str, str] | None,
        code: str = "",
    ) -> dict[str, str]:
        if project_files and isinstance(project_files, dict):
            return {str(k): str(v) for k, v in project_files.items() if str(k).strip()}
        existing = dict(internal.get("project_files") or internal.get("starter_files") or {})
        if code and code.strip():
            existing["agent_app.py"] = code
        return existing

    def _public_start_view(self, sess: dict[str, Any]) -> dict[str, Any]:
        internal = sess["internal"]
        files = dict(internal.get("project_files") or internal.get("starter_files") or {})
        return {
            "exam_session_id": sess["exam_session_id"],
            "candidate_id": sess["candidate_id"],
            "job_slug": sess["job_slug"],
            "exam_status": sess["exam_status"],
            "cartridge_id": internal.get("cartridge_id", CARTRIDGE_ID),
            "duration_minutes": int(internal.get("duration_minutes", 45)),
            "remaining_seconds": max(0, int(float(internal.get("deadline_ts", 0.0)) - self.clock_fn())),
            "open_tool_allowed": True,
            "auto_refund_limit": int(internal.get("auto_refund_limit", 200)),
            "max_steps": int(internal.get("max_steps", 4)),
            "ticket_prefix": str(internal.get("ticket_prefix", "tkt")),
            "idempotency_prefix": str(internal.get("ticket_prefix", internal.get("idempotency_prefix", "tkt"))),
            "starter_files": files,
            "starter_code": files.get("agent_app.py", internal.get("starter_code", "")),
            "part2_questions": list(internal.get("part2_questions") or []),
            "basic_telemetry": dict(internal.get("basic_telemetry") or {}),
        }

    def start_session(self, token: str) -> dict[str, Any]:
        inv = self.depot.require_active_invitation(token, "EXAM")
        with self._candidate_lock(inv.candidate_id):
            return self._start_session(inv)

    def _start_session(self, inv: InvitationTokenEnvelope) -> dict[str, Any]:
        existing = self.store.find_by_candidate(inv.candidate_id)
        if existing is not None:
            return self._public_start_view(existing)

        blueprint = self.depot.require_blueprint(inv.job_slug)
        forensic = self.depot.get_forensic_ledger(inv.candidate_id)
        project_title = ""
        if forensic is not None:
            project_title = str(forensic.mandatory_five_reviews.get("_primary_project_title") or "")

        variant = build_variant_for_candidate(inv.candidate_id, project_title=project_title)
        session_id = f"exm_{uuid.uuid4().hex[:10]}"
        started_ts = self.clock_fn()
        duration_min = int(blueprint.exam_duration_minutes or variant.duration_minutes)
        deadline_ts = started_ts + duration_min * 60

        internal_state = {
            "cartridge_id": variant.cartridge_id,
            "duration_minutes": duration_min,
            "auto_refund_limit": variant.auto_refund_limit,
            "max_steps": variant.max_steps,
            "ticket_prefix": variant.ticket_prefix,
            "max_retries": variant.max_retries,
            "timeout_ms": variant.timeout_ms,
            "idempotency_prefix": variant.idempotency_prefix,
            "starter_files": dict(variant.starter_files),
            "project_files": dict(variant.starter_files),
            "starter_code": variant.starter_code,
            "part2_questions": variant.part2_questions,
            "started_ts": started_ts,
            "deadline_ts": deadline_ts,
            "basic_telemetry": {"blur_count": 0, "max_paste_chars": 0, "smoke_runs": 0, "note_only": True},
        }
        self.store.save_session(
            exam_session_id=session_id,
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            exam_status="IN_PROGRESS",
            internal_state=internal_state,
        )
        return self._public_start_view(
            {
                "exam_session_id": session_id,
                "candidate_id": inv.candidate_id,
                "job_slug": inv.job_slug,
                "exam_status": "IN_PROGRESS",
                "internal": internal_state,
            }
        )

    def get_starter_zip(self, token: str) -> bytes:
        inv = self.depot.require_active_invitation(token, "EXAM")
        with self._candidate_lock(inv.candidate_id):
            sess = self.store.find_by_candidate(inv.candidate_id)
            if sess is None:
                self._start_session(inv)
                sess = self.store.find_by_candidate(inv.candidate_id)
            assert sess is not None
            files = dict(sess["internal"].get("starter_files") or {})
            return build_starter_zip_bytes(files)

    def upload_project_zip(self, token: str, raw_bytes: bytes) -> dict[str, Any]:
        inv = self.depot.require_active_invitation(token, "EXAM")
        with self._candidate_lock(inv.candidate_id):
            return self._upload_project_zip(inv, raw_bytes)

    def _upload_project_zip(self, inv: InvitationTokenEnvelope, raw_bytes: bytes) -> dict[str, Any]:
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            self._start_session(inv)
            sess = self.store.find_by_candidate(inv.candidate_id)
        assert sess is not None
        sess = self._expire_if_past_deadline(sess)
        if sess["exam_status"] in ("GRADED", "EXPIRED"):
            raise HandoffPreconditionError(
                missing_stage="M6 ExamSession",
                expected_status="IN_PROGRESS",
                detail="本次笔试已交卷或已过期，不可再修改文件或上传项目包",
            )
        extracted = extract_uploaded_zip_bytes(raw_bytes)
        internal = dict(sess["internal"])
        internal["project_files"] = extracted
        internal["submitted_code"] = extracted.get("agent_app.py", "")
        self.store.save_session(
            exam_session_id=sess["exam_session_id"],
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            exam_status=sess["exam_status"],
            internal_state=internal,
            envelope=sess["envelope"],
        )
        return {"file_count": len(extracted), "filenames": sorted(extracted.keys()), "project_files": extracted}

    def run_smoke(
        self,
        token: str,
        *,
        project_files: dict[str, str] | None = None,
        code: str = "",
        blur_count: int = 0,
        max_paste_chars: int = 0,
    ) -> dict[str, Any]:
        inv = self.depot.require_active_invitation(token, "EXAM")
        with self._candidate_lock(inv.candidate_id):
            return self._run_smoke(
                inv,
                project_files=project_files,
                code=code,
                blur_count=blur_count,
                max_paste_chars=max_paste_chars,
            )

    def _run_smoke(
        self,
        inv: InvitationTokenEnvelope,
        *,
        project_files: dict[str, str] | None,
        code: str,
        blur_count: int,
        max_paste_chars: int,
    ) -> dict[str, Any]:
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            self._start_session(inv)
            sess = self.store.find_by_candidate(inv.candidate_id)
        assert sess is not None
        sess = self._expire_if_past_deadline(sess)
        if sess["exam_status"] in ("GRADED", "EXPIRED"):
            raise HandoffPreconditionError(
                missing_stage="M6 ExamSession",
                expected_status="IN_PROGRESS",
                detail="本次笔试已交卷或已过期，不可再修改文件或运行自测",
            )
        internal = dict(sess["internal"])
        files = validate_project_files(self._normalize_files(internal, project_files, code))
        internal["project_files"] = files

        tel = dict(internal["basic_telemetry"])
        tel["smoke_runs"] = int(tel.get("smoke_runs", 0)) + 1
        tel["blur_count"] = max(int(tel.get("blur_count", 0)), int(blur_count))
        tel["max_paste_chars"] = max(int(tel.get("max_paste_chars", 0)), int(max_paste_chars))
        tel["note_only"] = True
        internal["basic_telemetry"] = tel

        result = self.sandbox.run_project(
            files,
            mode="smoke",
            auto_refund_limit=int(internal.get("auto_refund_limit", 200)),
            max_steps=int(internal.get("max_steps", 4)),
            ticket_prefix=str(internal.get("ticket_prefix", "tkt")),
        )
        self.store.save_session(
            exam_session_id=sess["exam_session_id"],
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            exam_status=sess["exam_status"],
            internal_state=internal,
            envelope=sess["envelope"],
        )
        return {**result, "basic_telemetry": tel}

    def submit_exam(
        self,
        token: str,
        *,
        project_files: dict[str, str] | None = None,
        code: str = "",
        design_answers: dict[str, str],
        blur_count: int = 0,
        max_paste_chars: int = 0,
        emit_event: bool = True,
    ) -> ExamAssessmentEnvelope:
        inv = self.depot.require_active_invitation(token, "EXAM")
        with self._candidate_lock(inv.candidate_id):
            return self._submit_exam(
                inv,
                project_files=project_files,
                code=code,
                design_answers=design_answers,
                blur_count=blur_count,
                max_paste_chars=max_paste_chars,
                emit_event=emit_event,
            )

    def _submit_exam(
        self,
        inv: InvitationTokenEnvelope,
        *,
        project_files: dict[str, str] | None,
        code: str,
        design_answers: dict[str, str],
        blur_count: int,
        max_paste_chars: int,
        emit_event: bool,
    ) -> ExamAssessmentEnvelope:
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            self._start_session(inv)
            sess = self.store.find_by_candidate(inv.candidate_id)
        assert sess is not None
        # 严格幂等：已交卷或已过期直接返回原封存结果，严禁重跑沙箱或大模型刷分烧 Token
        if sess["exam_status"] in ("GRADED", "EXPIRED") and sess["envelope"] is not None:
            return sess["envelope"]
        # The server's stored deadline, not client input or the sweep schedule, is authoritative.
        if self.clock_fn() > float(sess["internal"]["deadline_ts"]):
            return self._seal_expired(sess)

        blueprint = self.depot.require_blueprint(inv.job_slug)
        internal = dict(sess["internal"])
        files = validate_project_files(self._normalize_files(internal, project_files, code))

        tel = dict(internal["basic_telemetry"])
        tel["blur_count"] = max(int(tel.get("blur_count", 0)), int(blur_count))
        tel["max_paste_chars"] = max(int(tel.get("max_paste_chars", 0)), int(max_paste_chars))
        tel["note_only"] = True
        internal["basic_telemetry"] = tel
        internal["project_files"] = files
        internal["submitted_code"] = files.get("agent_app.py", "")
        internal["submitted_design_answers"] = dict(design_answers)

        # 第 1 部分（黑盒 45 分）：强制 -X utf8 净空沙箱实跑 5 个业务/攻防场景
        bb_res = self.sandbox.run_project(
            files,
            mode="full",
            auto_refund_limit=int(internal.get("auto_refund_limit", 200)),
            max_steps=int(internal.get("max_steps", 4)),
            ticket_prefix=str(internal.get("ticket_prefix", "tkt")),
        )
        bb_score = round(float(bb_res["score"]), 2)

        # 联合 LLM 审阅：项目架构/AgentOPS（25 分）+ 实战场景问答（30 分）
        graded = self.design_grader.grade_project_and_qa(
            project_files=files,
            blackbox_result=bb_res,
            questions=internal["part2_questions"],
            answers=design_answers,
        )
        if self.gateway is not None and self.gateway.is_configured and graded.status == "PENDING_LLM":
            # 严禁在在线模型瞬态抖动时将正常答卷永久锁死为 GRADED 0 分，暂存答卷允许重试
            self.store.save_session(
                exam_session_id=sess["exam_session_id"],
                candidate_id=inv.candidate_id,
                job_slug=inv.job_slug,
                exam_status="IN_PROGRESS",
                internal_state=internal,
                envelope=sess["envelope"],
            )
            raise LLMTransientError("大模型阅卷服务暂时繁忙，答卷已安全暂存，请稍后重试提交")

        arch_score = round(float(graded.arch_score), 2)
        part1_total = round(min(70.0, bb_score + arch_score), 2)
        part2_total = round(float(graded.qa_score), 2)
        total = round(min(100.0, part1_total + part2_total), 2)
        pass_line = float(blueprint.thresholds.get("exam_pass", 60.0))
        passed = total >= pass_line

        env = ExamAssessmentEnvelope(
            exam_session_id=sess["exam_session_id"],
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            cartridge_id=str(internal.get("cartridge_id", CARTRIDGE_ID)),
            duration_minutes=int(internal.get("duration_minutes", 45)),
            exam_status="GRADED",
            part1_code_score=part1_total,
            blackbox_score=bb_score,
            arch_review_score=arch_score,
            part1_test_breakdown={
                "cases": bb_res["cases"],
                "timed_out": bb_res["timed_out"],
                "error": bb_res["error"],
                "arch_breakdown": graded.arch_breakdown,
                "arch_feedback": graded.arch_feedback,
                "agentops_flags": graded.agentops_flags,
                "design_feedback": graded.qa_feedback,
                "design_status": graded.status,
                "design_breakdown": graded.qa_breakdown,
            },
            part2_design_score=part2_total,
            design_notes=graded.design_notes,
            exam_total_score=total,
            passed=passed,
            basic_telemetry=tel,
            hard_gate_hit=None,
        )
        self.store.save_session(
            exam_session_id=env.exam_session_id,
            candidate_id=env.candidate_id,
            job_slug=env.job_slug,
            exam_status="GRADED",
            internal_state=internal,
            envelope=env,
        )
        self.depot.publish_envelope("ExamAssessmentEnvelope", env.candidate_id, "GRADED", "M6", env)
        if emit_event:
            self.handoff_bus.emit(
                HandoffEventType.EXAM_GRADED,
                "M6",
                env.candidate_id,
                f"45 分钟迷你 Agent 项目实战完卷：总分 {env.exam_total_score}（黑盒 {bb_score}/45 + 架构 {arch_score}/25 + 问答 {part2_total}/30），passed={passed}",
            )
        return env

    def get_result(self, token: str) -> ExamAssessmentEnvelope | None:
        inv = self.depot.require_active_invitation(token, "EXAM")
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            return None
        return sess["envelope"]

    @staticmethod
    def _format_admin_paper(sess: dict[str, Any]) -> dict[str, Any]:
        # TRACE: M6-FN-04 -> 管理端迷你 Agent 项目与问答批改只读视图
        internal = dict(sess["internal"])
        env = sess["envelope"]
        bd = dict(env.part1_test_breakdown) if env is not None else {}
        files = dict(internal.get("project_files") or {})
        if not files and internal.get("submitted_code"):
            files = {"agent_app.py": str(internal["submitted_code"])}
        return {
            "exam_session_id": sess["exam_session_id"],
            "candidate_id": sess["candidate_id"],
            "job_slug": sess["job_slug"],
            "exam_status": sess["exam_status"],
            "cartridge_id": internal.get("cartridge_id", CARTRIDGE_ID),
            "duration_minutes": int(internal.get("duration_minutes", 45)),
            "project_brief": {
                "title": "智能售后分诊与退单核验迷你 Agent",
                "auto_refund_limit": int(internal.get("auto_refund_limit", 200)),
                "max_steps": int(internal.get("max_steps", 4)),
                "ticket_prefix": str(internal.get("ticket_prefix", "tkt")),
            },
            "project_files": files,
            "starter_code": str(internal.get("starter_code", "")),
            "submitted_code": str(internal.get("submitted_code", files.get("agent_app.py", ""))),
            "blackbox_score": float(getattr(env, "blackbox_score", 0.0)) if env is not None else 0.0,
            "arch_review_score": float(getattr(env, "arch_review_score", 0.0)) if env is not None else 0.0,
            "arch_breakdown": dict(bd.get("arch_breakdown") or {}),
            "arch_feedback": str(bd.get("arch_feedback") or ""),
            "agentops_flags": list(bd.get("agentops_flags") or []),
            "part1_code_score": float(env.part1_code_score) if env is not None else 0.0,
            "part1_max_score": 70.0,
            "cases": list(bd.get("cases") or []),
            "timed_out": bool(bd.get("timed_out", False)),
            "runtime_error": str(bd.get("error") or ""),
            "part2_questions": list(internal.get("part2_questions") or []),
            "submitted_design_answers": dict(internal.get("submitted_design_answers") or {}),
            "part2_design_score": float(env.part2_design_score) if env is not None else 0.0,
            "part2_max_score": 30.0,
            "design_breakdown": dict(bd.get("design_breakdown") or {}),
            "design_feedback": str(bd.get("design_feedback") or ""),
            "design_notes": list(env.design_notes) if env is not None else [],
            "exam_total_score": float(env.exam_total_score) if env is not None else 0.0,
            "passed": bool(env.passed) if env is not None else False,
            "basic_telemetry": dict(env.basic_telemetry) if env is not None else dict(internal.get("basic_telemetry") or {}),
            "updated_at": sess.get("updated_at", ""),
        }

    def list_admin_papers(self) -> list[dict[str, Any]]:
        return [self._format_admin_paper(s) for s in self.store.list_all_sessions()]

    def get_admin_paper(self, candidate_id: str) -> dict[str, Any] | None:
        sess = self.store.find_by_candidate(candidate_id)
        if sess is None:
            return None
        return self._format_admin_paper(sess)

    def _seal_expired(self, sess: dict[str, Any]) -> ExamAssessmentEnvelope:
        # Caller holds the candidate lock and has established that the deadline passed.
        internal = sess["internal"]
        bp = self.depot.require_blueprint(sess["job_slug"])
        hits = self.depot.evaluate_hard_gates(
            bp,
            HardGateCheckInput(candidate_id=sess["candidate_id"], job_slug=sess["job_slug"], exam_expired=True),
        )
        hit_id = hits[0].rule_id if hits else "GATE_EXAM_EXPIRED"
        env = ExamAssessmentEnvelope(
            exam_session_id=sess["exam_session_id"],
            candidate_id=sess["candidate_id"],
            job_slug=sess["job_slug"],
            cartridge_id=str(internal.get("cartridge_id", CARTRIDGE_ID)),
            duration_minutes=int(internal.get("duration_minutes", 45)),
            exam_status="EXPIRED",
            exam_total_score=0.0,
            passed=False,
            basic_telemetry=internal["basic_telemetry"],
            hard_gate_hit=hit_id,
        )
        self.store.save_session(
            exam_session_id=env.exam_session_id,
            candidate_id=env.candidate_id,
            job_slug=env.job_slug,
            exam_status="EXPIRED",
            internal_state=internal,
            envelope=env,
        )
        self.depot.publish_envelope("ExamAssessmentEnvelope", env.candidate_id, "EXPIRED", "M6", env)
        return env

    def sweep_expired(self) -> list[str]:
        expired_ids: list[str] = []
        for listed in self.store.list_in_progress():
            candidate_id = listed["candidate_id"]
            with self._candidate_lock(candidate_id):
                # A submit may have completed since the sweep snapshot was read.
                sess = self.store.find_by_candidate(candidate_id)
                if sess is None or sess["exam_status"] != "IN_PROGRESS":
                    continue
                if self.clock_fn() <= float(sess["internal"]["deadline_ts"]):
                    continue
                env = self._seal_expired(sess)
                expired_ids.append(env.candidate_id)
        return expired_ids
