# TRACE: M6-FN-01..04 / M6-DES-01..04 / M6-IMPL-01..04 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 18 分钟轻量实战笔试服务（取消 90s 交卷弹窗 Diff 追问，温和基础防作弊遥测）。"""

from __future__ import annotations

import time
import uuid
from typing import Any, Callable

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import ExamAssessmentEnvelope, HandoffEventType, HardGateCheckInput
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import OpenAICompatibleGateway

from .cartridges import build_variant_for_candidate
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
        self.sandbox = IsolatedPythonSandbox(timeout_seconds=2.0)
        self.design_grader = ShortDesignGrader(gateway)
        self.store = ExamStore(kernel)

    def start_session(self, token: str) -> dict[str, Any]:
        # 前置硬握手：未在 M5 批复发函的令牌必抛 HTTP 409
        inv = self.depot.require_active_invitation(token, "EXAM")
        existing = self.store.find_by_candidate(inv.candidate_id)
        if existing is not None:
            internal = existing["internal"]
            return {
                "exam_session_id": existing["exam_session_id"],
                "candidate_id": inv.candidate_id,
                "job_slug": inv.job_slug,
                "exam_status": existing["exam_status"],
                "cartridge_id": internal["cartridge_id"],
                "duration_minutes": internal["duration_minutes"],
                "remaining_seconds": max(0, int(internal["deadline_ts"] - self.clock_fn())),
                "starter_code": internal["starter_code"],
                "part2_questions": internal["part2_questions"],
                "idempotency_prefix": internal["idempotency_prefix"],
                "max_retries": internal["max_retries"],
                "basic_telemetry": internal["basic_telemetry"],
            }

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
            "max_retries": variant.max_retries,
            "timeout_ms": variant.timeout_ms,
            "idempotency_prefix": variant.idempotency_prefix,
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
        return {
            "exam_session_id": session_id,
            "candidate_id": inv.candidate_id,
            "job_slug": inv.job_slug,
            "exam_status": "IN_PROGRESS",
            "cartridge_id": variant.cartridge_id,
            "duration_minutes": duration_min,
            "remaining_seconds": duration_min * 60,
            "starter_code": variant.starter_code,
            "part2_questions": variant.part2_questions,
            "idempotency_prefix": variant.idempotency_prefix,
            "max_retries": variant.max_retries,
            "basic_telemetry": internal_state["basic_telemetry"],
        }

    def run_smoke(
        self,
        token: str,
        code: str,
        *,
        blur_count: int = 0,
        max_paste_chars: int = 0,
    ) -> dict[str, Any]:
        inv = self.depot.require_active_invitation(token, "EXAM")
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            self.start_session(token)
            sess = self.store.find_by_candidate(inv.candidate_id)
        assert sess is not None
        internal = dict(sess["internal"])
        tel = dict(internal["basic_telemetry"])
        tel["smoke_runs"] = int(tel.get("smoke_runs", 0)) + 1
        tel["blur_count"] = max(int(tel.get("blur_count", 0)), int(blur_count))
        tel["max_paste_chars"] = max(int(tel.get("max_paste_chars", 0)), int(max_paste_chars))
        tel["note_only"] = True
        internal["basic_telemetry"] = tel

        result = self.sandbox.run(
            code,
            mode="smoke",
            max_retries=int(internal["max_retries"]),
            idempotency_prefix=str(internal["idempotency_prefix"]),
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
        code: str,
        design_answers: dict[str, str],
        blur_count: int = 0,
        max_paste_chars: int = 0,
        emit_event: bool = True,
    ) -> ExamAssessmentEnvelope:
        inv = self.depot.require_active_invitation(token, "EXAM")
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            self.start_session(token)
            sess = self.store.find_by_candidate(inv.candidate_id)
        assert sess is not None

        blueprint = self.depot.require_blueprint(inv.job_slug)
        internal = dict(sess["internal"])
        tel = dict(internal["basic_telemetry"])
        tel["blur_count"] = max(int(tel.get("blur_count", 0)), int(blur_count))
        tel["max_paste_chars"] = max(int(tel.get("max_paste_chars", 0)), int(max_paste_chars))
        tel["note_only"] = True
        internal["basic_telemetry"] = tel
        internal["submitted_code"] = code
        internal["submitted_design_answers"] = dict(design_answers)

        # 第 1 题：透明沙箱 2 公开 + 4 隐藏（满分 60）
        code_res = self.sandbox.run(
            code,
            mode="full",
            max_retries=int(internal["max_retries"]),
            idempotency_prefix=str(internal["idempotency_prefix"]),
        )
        part1_score = round(float(code_res["score"]), 2)

        # 第 2 题：轻量工程短设计 LLM 透明量表（满分 40）
        design_res = self.design_grader.grade(internal["part2_questions"], design_answers)
        part2_score = round(float(design_res.score), 2)

        total = round(min(100.0, part1_score + part2_score), 2)
        pass_line = float(blueprint.thresholds.get("exam_pass", 60.0))
        passed = total >= pass_line

        # 温和直交：直接完卷评分，严禁 90s 弹窗追问状态 AWAITING_DEFENSE
        env = ExamAssessmentEnvelope(
            exam_session_id=sess["exam_session_id"],
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            cartridge_id=str(internal["cartridge_id"]),
            duration_minutes=int(internal["duration_minutes"]),
            exam_status="GRADED",
            part1_code_score=part1_score,
            part1_test_breakdown={
                "cases": code_res["cases"],
                "timed_out": code_res["timed_out"],
                "error": code_res["error"],
                "design_feedback": design_res.feedback,
                "design_status": design_res.status,
                "design_breakdown": design_res.breakdown,
            },
            part2_design_score=part2_score,
            design_notes=design_res.design_notes,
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
                f"18 分钟实战笔试完卷：总分 {env.exam_total_score}（代码 {part1_score}/60 + 短设计 {part2_score}/40），passed={passed}",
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
        # TRACE: M6-FN-04 -> 管理端电子试卷与红笔批改只读视图
        internal = dict(sess["internal"])
        env = sess["envelope"]
        bd = dict(env.part1_test_breakdown) if env is not None else {}
        return {
            "exam_session_id": sess["exam_session_id"],
            "candidate_id": sess["candidate_id"],
            "job_slug": sess["job_slug"],
            "exam_status": sess["exam_status"],
            "cartridge_id": internal.get("cartridge_id", "ai-agent-lightweight-v1"),
            "duration_minutes": int(internal.get("duration_minutes", 18)),
            "max_retries": int(internal.get("max_retries", 2)),
            "idempotency_prefix": str(internal.get("idempotency_prefix", "")),
            "starter_code": str(internal.get("starter_code", "")),
            "submitted_code": str(internal.get("submitted_code", "")),
            "part1_code_score": float(env.part1_code_score) if env is not None else 0.0,
            "part1_max_score": 60.0,
            "cases": list(bd.get("cases") or []),
            "timed_out": bool(bd.get("timed_out", False)),
            "runtime_error": str(bd.get("error") or ""),
            "part2_questions": list(internal.get("part2_questions") or []),
            "submitted_design_answers": dict(internal.get("submitted_design_answers") or {}),
            "part2_design_score": float(env.part2_design_score) if env is not None else 0.0,
            "part2_max_score": 40.0,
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

    def sweep_expired(self) -> list[str]:
        """扫描超时未交卷笔试会话，经 M0 HardGateEvaluatorPort 标记 GATE_EXAM_EXPIRED。"""
        now_ts = self.clock_fn()
        expired_ids: list[str] = []
        for sess in self.store.list_in_progress():
            internal = sess["internal"]
            if now_ts <= float(internal["deadline_ts"]):
                continue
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
                cartridge_id=str(internal["cartridge_id"]),
                duration_minutes=int(internal["duration_minutes"]),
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
            expired_ids.append(env.candidate_id)
        return expired_ids
