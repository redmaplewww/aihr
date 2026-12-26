# TRACE: M7-FN-01..04 / M7-DES-01..04 / M7-IMPL-01..04 -> docs/modules/M7-redblue-interview/functional.md
"""M7 免摄像头七层四维追问面试与三位一体前端防作弊护栏编排服务。"""

from __future__ import annotations

import uuid
from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import (
    AntiCheatEvent,
    FocusViolationLevel,
    HandoffEventType,
    InterviewAssessmentEnvelope,
)
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import OpenAICompatibleGateway

from .actor import compose_interviewer_question
from .anti_cheat import evaluate_focus_violation
from .evaluator import InterviewTurnEvaluator
from .kiosk_protocol import BrowserOnlyBoundaryInfo
from .planner import LAYER_ORDER, assemble_four_source_ammo, decide_next_step
from .store import InterviewStore


class InterviewService:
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
        self.evaluator = InterviewTurnEvaluator(gateway)
        self.store = InterviewStore(kernel)

    def _public_view(self, sess: dict[str, Any]) -> dict[str, Any]:
        st = sess["state"]
        # 硬红线：候选人端严禁泄露内部判官词、原始疑点评分或战术标签
        return {
            "interview_session_id": sess["interview_session_id"],
            "candidate_id": sess["candidate_id"],
            "job_slug": sess["job_slug"],
            "interview_status": sess["interview_status"],
            "playbook_id": st["playbook_id"],
            "camera_required": False,
            "current_layer": st["current_layer"],
            "current_question": st["current_question"],
            "turn_count": len(st["turns"]),
            "focus_violation_level": sess["focus_violation_level"],
            "anti_cheat_count": len(st["anti_cheat_events"]),
            "browser_boundary": BrowserOnlyBoundaryInfo.describe(),
            "watermark_label": f"AIHR · {sess['candidate_id'][-6:]}",
            "turns": [
                {"turn": t["turn"], "question": t["question"], "answer": t["answer"]}
                for t in st["turns"]
            ],
        }

    def start_session(self, token: str) -> dict[str, Any]:
        inv = self.depot.require_active_invitation(token, "INTERVIEW")
        existing = self.store.find_by_candidate(inv.candidate_id)
        if existing is not None:
            return self._public_view(existing)

        blueprint = self.depot.require_blueprint(inv.job_slug)
        forensic = self.depot.get_forensic_ledger(inv.candidate_id)
        exam = self.depot.get_exam_assessment(inv.candidate_id)
        scoring = self.depot.get_scoring_route(inv.candidate_id)

        ammo = assemble_four_source_ammo(forensic, exam)
        first_layer = LAYER_ORDER[0]
        first_question = compose_interviewer_question(
            layer_id=first_layer,
            topic=ammo["primary_topic"],
            anchor_detail=ammo["anchors"][0]["detail"] if ammo["anchors"] else "",
            follow_up_mode="NORMAL",
            llm_call=(self.gateway.chat_json if (self.gateway and self.gateway.is_configured) else None),
        )
        base_cap = float(scoring.capability_score) if scoring is not None else 70.0
        base_auth = float(scoring.authenticity_confidence) if scoring is not None else 75.0
        session_id = f"itv_{uuid.uuid4().hex[:10]}"

        state = {
            "playbook_id": blueprint.interview_playbook_id,
            "current_layer": first_layer,
            "layer_idx": 0,
            "consecutive_evasions": 0,
            "current_question": first_question,
            "ammo": ammo,
            "turns": [],
            "resolved_hypotheses": [],
            "anti_cheat_events": [],
            "flags": [],
            "capability_score": base_cap,
            "authenticity_confidence": base_auth,
        }
        self.store.save_session(
            interview_session_id=session_id,
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            interview_status="IN_PROGRESS",
            focus_violation_level=FocusViolationLevel.CLEAN.value,
            state=state,
        )
        return self._public_view(
            {
                "interview_session_id": session_id,
                "candidate_id": inv.candidate_id,
                "job_slug": inv.job_slug,
                "interview_status": "IN_PROGRESS",
                "focus_violation_level": FocusViolationLevel.CLEAN.value,
                "state": state,
            }
        )

    def submit_turn(self, token: str, answer: str) -> dict[str, Any]:
        inv = self.depot.require_active_invitation(token, "INTERVIEW")
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            self.start_session(token)
            sess = self.store.find_by_candidate(inv.candidate_id)
        assert sess is not None
        if sess["interview_status"] == "COMPLETED":
            return self._public_view(sess)

        st = dict(sess["state"])
        curr_layer = str(st["current_layer"])
        curr_idx = int(st["layer_idx"])
        question = str(st["current_question"])

        ev = self.evaluator.evaluate_turn(layer_id=curr_layer, question=question, answer=answer)
        new_cap = round(max(0.0, min(100.0, float(st["capability_score"]) + ev.capability_delta)), 2)
        new_auth = round(max(0.0, min(100.0, float(st["authenticity_confidence"]) + ev.auth_delta)), 2)

        consec_ev = int(st["consecutive_evasions"]) + 1 if ev.answer_verdict in {"EVASIVE", "EMPTY"} else 0
        flags = list(dict.fromkeys([*st["flags"], *ev.flags]))
        turns = list(st["turns"])
        turns.append(
            {
                "turn": len(turns) + 1,
                "layer_id": curr_layer,
                "question": question,
                "answer": (answer or "").strip(),
                "verdict": ev.answer_verdict,
                "bait_outcome": ev.bait_outcome,
                "capability_delta": ev.capability_delta,
                "auth_delta": ev.auth_delta,
                "note": ev.note,
            }
        )

        decision = decide_next_step(
            current_layer=curr_layer,
            layer_idx=curr_idx,
            consecutive_evasions=consec_ev,
            answer_verdict=ev.answer_verdict,
            ammo=st["ammo"],
            turn_count=len(turns),
            has_pending_contradiction=(ev.answer_verdict == "FLAW_EXPOSED"),
        )
        resolved = list(st["resolved_hypotheses"])
        resolved.append(
            {
                "layer_id": curr_layer,
                "status": decision.hypothesis_status,
                "verdict": ev.answer_verdict,
                "note": ev.note,
            }
        )

        st["turns"] = turns
        st["resolved_hypotheses"] = resolved
        st["flags"] = flags
        st["capability_score"] = new_cap
        st["authenticity_confidence"] = new_auth
        st["consecutive_evasions"] = 0 if decision.next_layer != curr_layer else consec_ev

        if decision.should_finish:
            st["current_question"] = "感谢你的时间，本次技术深聊已全部结束，我们会尽快整理反馈。"
            self.store.save_session(
                interview_session_id=sess["interview_session_id"],
                candidate_id=inv.candidate_id,
                job_slug=inv.job_slug,
                interview_status="IN_PROGRESS",
                focus_violation_level=sess["focus_violation_level"],
                state=st,
            )
            self.finish_session(token)
            updated = self.store.find_by_candidate(inv.candidate_id)
            assert updated is not None
            return self._public_view(updated)

        next_idx = LAYER_ORDER.index(decision.next_layer) if decision.next_layer in LAYER_ORDER else curr_idx
        next_q = compose_interviewer_question(
            layer_id=decision.next_layer,
            topic=st["ammo"]["primary_topic"],
            anchor_detail=decision.anchor_detail,
            follow_up_mode=decision.follow_up_mode,
            last_answer=answer,
            llm_call=(self.gateway.chat_json if (self.gateway and self.gateway.is_configured) else None),
        )
        st["current_layer"] = decision.next_layer
        st["layer_idx"] = next_idx
        st["current_question"] = next_q

        self.store.save_session(
            interview_session_id=sess["interview_session_id"],
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            interview_status="IN_PROGRESS",
            focus_violation_level=sess["focus_violation_level"],
            state=st,
        )
        updated = self.store.find_by_candidate(inv.candidate_id)
        assert updated is not None
        return self._public_view(updated)

    def record_anti_cheat_event(self, token: str, event: AntiCheatEvent) -> dict[str, Any]:
        inv = self.depot.require_active_invitation(token, "INTERVIEW")
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            self.start_session(token)
            sess = self.store.find_by_candidate(inv.candidate_id)
        assert sess is not None

        bp = self.depot.require_blueprint(inv.job_slug)
        st = dict(sess["state"])
        ev_list = [AntiCheatEvent.model_validate(e) for e in st["anti_cheat_events"]]
        ev_list.append(event)
        level, should_auto_submit, summary = evaluate_focus_violation(ev_list, bp.interview_focus_policy)
        st["anti_cheat_events"] = [e.model_dump(mode="json") for e in ev_list]

        self.store.save_session(
            interview_session_id=sess["interview_session_id"],
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            interview_status=sess["interview_status"],
            focus_violation_level=level.value,
            state=st,
            envelope=sess["envelope"],
        )
        if should_auto_submit and sess["interview_status"] != "COMPLETED":
            self.finish_session(token)
        return {
            "focus_violation_level": level.value,
            "event_count": len(ev_list),
            "auto_submitted": should_auto_submit,
            "summary": summary,
        }

    def finish_session(self, token: str, *, emit_event: bool = True) -> InterviewAssessmentEnvelope:
        inv = self.depot.require_active_invitation(token, "INTERVIEW")
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            self.start_session(token)
            sess = self.store.find_by_candidate(inv.candidate_id)
        assert sess is not None
        st = sess["state"]

        bp = self.depot.require_blueprint(inv.job_slug)
        ev_list = [AntiCheatEvent.model_validate(e) for e in st["anti_cheat_events"]]
        level, _, _ = evaluate_focus_violation(ev_list, bp.interview_focus_policy)

        env = InterviewAssessmentEnvelope(
            interview_session_id=sess["interview_session_id"],
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            playbook_id=str(st["playbook_id"]),
            interview_status="COMPLETED",
            turns=list(st["turns"]),
            resolved_hypotheses=list(st["resolved_hypotheses"]),
            anti_cheat_events=ev_list,
            focus_violation_level=level,
            verified_capability_score=round(float(st["capability_score"]), 2),
            verified_authenticity_confidence=round(float(st["authenticity_confidence"]), 2),
            flags=list(st["flags"]),
        )
        self.store.save_session(
            interview_session_id=env.interview_session_id,
            candidate_id=env.candidate_id,
            job_slug=env.job_slug,
            interview_status="COMPLETED",
            focus_violation_level=level.value,
            state=st,
            envelope=env,
        )
        self.depot.publish_envelope("InterviewAssessmentEnvelope", env.candidate_id, "COMPLETED", "M7", env)
        if emit_event:
            self.handoff_bus.emit(
                HandoffEventType.INTERVIEW_COMPLETED,
                "M7",
                env.candidate_id,
                f"七层追问面试完赛：核验能力 {env.verified_capability_score}，真实性 {env.verified_authenticity_confidence}，防作弊等级 {level.value}",
            )
        return env

    def get_session(self, token: str) -> dict[str, Any] | None:
        inv = self.depot.require_active_invitation(token, "INTERVIEW")
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            return None
        return self._public_view(sess)

    @staticmethod
    def _format_admin_transcript(sess: dict[str, Any]) -> dict[str, Any]:
        # TRACE: M7-FN-02 / M7-FN-03 / M7-FN-04 -> 管理端聊天记录与逐轮判官暗评只读视图
        st = dict(sess["state"])
        env = sess["envelope"]
        turns = list(st.get("turns") or (env.turns if env else []))
        final_cap = float(env.verified_capability_score) if env is not None else float(st.get("capability_score", 70.0))
        final_auth = float(env.verified_authenticity_confidence) if env is not None else float(st.get("authenticity_confidence", 75.0))

        # 由最终分逆推初始基线，生成逐轮走势折线点
        sum_cap_d = sum(float(t.get("capability_delta", 0.0)) for t in turns)
        sum_auth_d = sum(float(t.get("auth_delta", 0.0)) for t in turns)
        cur_cap = round(max(0.0, min(100.0, final_cap - sum_cap_d)), 2)
        cur_auth = round(max(0.0, min(100.0, final_auth - sum_auth_d)), 2)
        trajectory: list[dict[str, Any]] = [
            {"label": "初始", "capability": cur_cap, "authenticity": cur_auth}
        ]
        for idx, t in enumerate(turns, start=1):
            cur_cap = round(max(0.0, min(100.0, cur_cap + float(t.get("capability_delta", 0.0)))), 2)
            cur_auth = round(max(0.0, min(100.0, cur_auth + float(t.get("auth_delta", 0.0)))), 2)
            trajectory.append(
                {
                    "label": f"第{t.get('turn', idx)}轮",
                    "capability": cur_cap,
                    "authenticity": cur_auth,
                }
            )

        return {
            "interview_session_id": sess["interview_session_id"],
            "candidate_id": sess["candidate_id"],
            "job_slug": sess["job_slug"],
            "interview_status": sess["interview_status"],
            "playbook_id": str(st.get("playbook_id") or (env.playbook_id if env else "ai-agent-seven-layer-v1")),
            "focus_violation_level": sess["focus_violation_level"],
            "ammo": dict(st.get("ammo") or {"primary_topic": "", "anchors": [], "source_count": 0}),
            "turns": turns,
            "resolved_hypotheses": list(st.get("resolved_hypotheses") or (env.resolved_hypotheses if env else [])),
            "anti_cheat_events": list(st.get("anti_cheat_events") or ([e.model_dump(mode="json") for e in env.anti_cheat_events] if env else [])),
            "flags": list(st.get("flags") or (env.flags if env else [])),
            "verified_capability_score": final_cap,
            "verified_authenticity_confidence": final_auth,
            "score_trajectory": trajectory,
            "updated_at": sess.get("updated_at", ""),
        }

    def list_admin_transcripts(self) -> list[dict[str, Any]]:
        return [self._format_admin_transcript(s) for s in self.store.list_all_sessions()]

    def get_admin_transcript(self, candidate_id: str) -> dict[str, Any] | None:
        sess = self.store.find_by_candidate(candidate_id)
        if sess is None:
            return None
        return self._format_admin_transcript(sess)
