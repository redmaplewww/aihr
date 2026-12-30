# TRACE: M7-FN-01..04 / M7-DES-01..04 / M7-IMPL-01..04 -> docs/modules/M7-redblue-interview/functional.md
"""M7 免摄像头五维全息人物侧写自由追问面试与三位一体前端防作弊护栏编排服务。"""

from __future__ import annotations

import threading
import uuid
from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot, HandoffPreconditionError
from aihr.kernel.envelopes import (
    AntiCheatEvent,
    FocusViolationLevel,
    HandoffEventType,
    InterviewAssessmentEnvelope,
    ParsedResumeEnvelope,
    utc_now_iso,
)
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.llm_gateway import LLMTransientError, OpenAICompatibleGateway

from .actor import compose_interviewer_question
from .anti_cheat import (
    DEDUP_WINDOW_SECONDS,
    evaluate_focus_violation,
    is_duplicate_or_stale_event,
    max_violation_level,
)
from .evaluator import (
    InterviewTurnEvaluator,
    apply_facet_deltas,
    build_person_portrait,
    synthesize_final_person_portrait,
)
from .kiosk_protocol import BrowserOnlyBoundaryInfo
from .planner import assemble_four_source_ammo, init_facet_ledger, plan_next_freeflow_move
from .playbooks import PLAYBOOK_ID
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
        self._locks_guard = threading.Lock()
        self._cand_locks: dict[str, threading.RLock] = {}

    def _candidate_lock(self, candidate_id: str) -> threading.RLock:
        with self._locks_guard:
            return self._cand_locks.setdefault(candidate_id, threading.RLock())

    def _public_view(self, sess: dict[str, Any]) -> dict[str, Any]:
        st = sess["state"]
        # 硬红线：候选人端严禁泄露内部意图标签、侧写结论、判官评语或战术标志
        return {
            "interview_session_id": sess["interview_session_id"],
            "candidate_id": sess["candidate_id"],
            "job_slug": sess["job_slug"],
            "interview_status": sess["interview_status"],
            "playbook_id": st.get("playbook_id", PLAYBOOK_ID),
            "camera_required": False,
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

    def _start_session_unlocked(self, inv: Any) -> dict[str, Any]:
        existing = self.store.find_by_candidate(inv.candidate_id)
        if existing is not None:
            return self._public_view(existing)

        blueprint = self.depot.require_blueprint(inv.job_slug)
        parsed = self.depot.get_latest_envelope("ParsedResumeEnvelope", inv.candidate_id, ParsedResumeEnvelope)
        forensic = self.depot.get_forensic_ledger(inv.candidate_id)
        exam = self.depot.get_exam_assessment(inv.candidate_id)
        scoring = self.depot.get_scoring_route(inv.candidate_id)

        ammo = assemble_four_source_ammo(forensic, exam, parsed=parsed)
        base_cap = float(scoring.capability_score) if scoring is not None else 70.0
        base_auth = float(scoring.authenticity_confidence) if scoring is not None else 75.0
        facet_ledger = init_facet_ledger(base_cap, base_auth)
        plan = plan_next_freeflow_move(
            facet_ledger=facet_ledger,
            ammo=ammo,
            turns=[],
            consecutive_evasions=0,
            last_verdict="",
        )
        llm_fn = self.gateway.chat_json if (self.gateway and self.gateway.is_configured) else None
        try:
            q_meta = compose_interviewer_question(
                topic=ammo["primary_topic"],
                persona_archetype=ammo.get("persona_archetype", "GENERAL_CANDIDATE"),
                dialogue_history=[],
                blurry_facets=plan.blurry_facets,
                suggested_intent=plan.suggested_intent,
                allow_contextual_fundamental=plan.allow_contextual_fundamental,
                unprobed_anchors=plan.unprobed_anchors,
                selected_anchor=plan.selected_anchor,
                follow_up_mode=plan.follow_up_mode,
                exam_behavior_summary=ammo.get("exam_behavior_summary", ""),
                resume_excerpt=ammo.get("resume_excerpt", ""),
                exam_code_excerpt=ammo.get("exam_code_excerpt", {}),
                exam_qa_excerpt=ammo.get("exam_qa_excerpt", {}),
                llm_call=llm_fn,
                strict_llm=bool(llm_fn),
            )
        except LLMTransientError:
            raise
        except Exception as exc:
            if llm_fn is not None:
                raise LLMTransientError(f"AI 面试官生成首题暂不可用：{exc}") from exc
            raise
        session_id = f"itv_{uuid.uuid4().hex[:10]}"

        state = {
            "playbook_id": blueprint.interview_playbook_id or PLAYBOOK_ID,
            "current_question": q_meta["question"],
            "current_intent_tag": q_meta["intent_tag"],
            "current_target_facets": q_meta["target_facets"],
            "current_used_anchor_id": q_meta["used_anchor_id"],
            "consecutive_evasions": 0,
            "ammo": ammo,
            "facet_ledger": facet_ledger,
            "person_portrait": {},
            "turns": [],
            "resolved_hypotheses": [],
            "anti_cheat_events": [],
            "flags": [],
            "initial_capability_score": base_cap,
            "initial_authenticity_confidence": base_auth,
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

    def start_session(self, token: str) -> dict[str, Any]:
        inv = self.depot.require_active_invitation(token, "INTERVIEW")
        with self._candidate_lock(inv.candidate_id):
            return self._start_session_unlocked(inv)

    def submit_turn(self, token: str, answer: str) -> dict[str, Any]:
        inv = self.depot.require_active_invitation(token, "INTERVIEW")
        with self._candidate_lock(inv.candidate_id):
            sess = self.store.find_by_candidate(inv.candidate_id)
            if sess is None:
                self._start_session_unlocked(inv)
                sess = self.store.find_by_candidate(inv.candidate_id)
            assert sess is not None
            if sess["interview_status"] == "COMPLETED":
                return self._public_view(sess)

            st = dict(sess["state"])
            question = str(st["current_question"])
            intent_tag = str(st.get("current_intent_tag") or "设计取舍深挖")
            target_facets = list(st.get("current_target_facets") or ["F1_DESIGN_AND_FUNDAMENTALS"])
            used_anchor_id = str(st.get("current_used_anchor_id") or "")

            ev = self.evaluator.evaluate_turn(
                intent_tag=intent_tag,
                target_facets=target_facets,
                question=question,
                answer=answer,
                ammo=st.get("ammo"),
                recent_turns=st.get("turns"),
            )
            new_cap = round(max(0.0, min(100.0, float(st["capability_score"]) + ev.capability_delta)), 2)
            new_auth = round(max(0.0, min(100.0, float(st["authenticity_confidence"]) + ev.auth_delta)), 2)
            facet_ledger = apply_facet_deltas(
                st.get("facet_ledger") or init_facet_ledger(new_cap, new_auth),
                ev.facet_deltas,
                target_facets,
                answer_verdict=ev.answer_verdict,
            )

            consec_ev = int(st.get("consecutive_evasions", 0)) + 1 if ev.answer_verdict in {"EVASIVE", "EMPTY"} else 0
            flags = list(dict.fromkeys([*st.get("flags", []), *ev.flags]))
            turns = list(st["turns"])
            turns.append(
                {
                    "turn": len(turns) + 1,
                    "intent_tag": intent_tag,
                    "target_facets": target_facets,
                    "used_anchor_id": used_anchor_id,
                    "question": question,
                    "answer": (answer or "").strip(),
                    "verdict": ev.answer_verdict,
                    "bait_outcome": ev.bait_outcome,
                    "capability_delta": ev.capability_delta,
                    "auth_delta": ev.auth_delta,
                    "habit_signal": ev.habit_signal,
                    "personality_signal": ev.personality_signal,
                    "knowledge_signal": ev.knowledge_signal,
                    "note": ev.note,
                }
            )

            plan = plan_next_freeflow_move(
                facet_ledger=facet_ledger,
                ammo=st["ammo"],
                turns=turns,
                consecutive_evasions=consec_ev,
                last_verdict=ev.answer_verdict,
                last_intent=intent_tag,
            )
            resolved = list(st.get("resolved_hypotheses") or [])
            resolved.append(
                {
                    "intent_tag": intent_tag,
                    "target_facets": target_facets,
                    "status": "EVADED" if ev.answer_verdict == "EVASIVE" else "RESOLVED" if ev.answer_verdict == "SUBSTANTIVE" else "PROBING",
                    "verdict": ev.answer_verdict,
                    "note": ev.note,
                }
            )

            st["turns"] = turns
            st["resolved_hypotheses"] = resolved
            st["facet_ledger"] = facet_ledger
            st["flags"] = flags
            st["capability_score"] = new_cap
            st["authenticity_confidence"] = new_auth
            st["consecutive_evasions"] = consec_ev
            st["person_portrait"] = build_person_portrait(facet_ledger, turns, flags, sess["focus_violation_level"])

            if plan.should_finish:
                st["current_question"] = "感谢你的坦诚交流，今天我们对你的思路和习惯已经有了很立体的了解，后续结果会尽快同步给你。"
                self.store.save_session(
                    interview_session_id=sess["interview_session_id"],
                    candidate_id=inv.candidate_id,
                    job_slug=inv.job_slug,
                    interview_status="IN_PROGRESS",
                    focus_violation_level=sess["focus_violation_level"],
                    state=st,
                )
                self._finish_session_unlocked(inv)
                updated = self.store.find_by_candidate(inv.candidate_id)
                assert updated is not None
                return self._public_view(updated)

            llm_fn = self.gateway.chat_json if (self.gateway and self.gateway.is_configured) else None
            try:
                q_meta = compose_interviewer_question(
                    topic=st["ammo"]["primary_topic"],
                    persona_archetype=st["ammo"].get("persona_archetype", "GENERAL_CANDIDATE"),
                    dialogue_history=turns,
                    blurry_facets=plan.blurry_facets,
                    suggested_intent=plan.suggested_intent,
                    allow_contextual_fundamental=plan.allow_contextual_fundamental,
                    unprobed_anchors=plan.unprobed_anchors,
                    selected_anchor=plan.selected_anchor,
                    follow_up_mode=plan.follow_up_mode,
                    exam_behavior_summary=st["ammo"].get("exam_behavior_summary", ""),
                    resume_excerpt=st["ammo"].get("resume_excerpt", ""),
                    exam_code_excerpt=st["ammo"].get("exam_code_excerpt", {}),
                    exam_qa_excerpt=st["ammo"].get("exam_qa_excerpt", {}),
                    last_turn_note=ev.note,
                    llm_call=llm_fn,
                    strict_llm=bool(llm_fn),
                )
            except LLMTransientError:
                raise
            except Exception as exc:
                if llm_fn is not None:
                    raise LLMTransientError(f"AI 面试官生成追问暂不可用：{exc}") from exc
                raise
            st["current_question"] = q_meta["question"]
            st["current_intent_tag"] = q_meta["intent_tag"]
            st["current_target_facets"] = q_meta["target_facets"]
            st["current_used_anchor_id"] = q_meta["used_anchor_id"]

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
        with self._candidate_lock(inv.candidate_id):
            sess = self.store.find_by_candidate(inv.candidate_id)
            if sess is None:
                raise HandoffPreconditionError(
                    missing_stage="M7 InterviewSession",
                    expected_status="IN_PROGRESS",
                    detail="面试会话尚未启动，请先点击开始面试",
                )
            if sess["interview_status"] == "COMPLETED":
                return {
                    "focus_violation_level": sess["focus_violation_level"],
                    "event_count": len(sess["state"].get("anti_cheat_events") or []),
                    "auto_submitted": False,
                    "deduplicated": True,
                    "summary": "面试已完成并封存，不再记录新的防作弊事件",
                }

            norm_event = (
                event.model_copy(update={"occurred_at": utc_now_iso()})
                if not (event.occurred_at or "").strip()
                else event
            )
            bp = self.depot.require_blueprint(inv.job_slug)
            st = dict(sess["state"])
            ev_list = [AntiCheatEvent.model_validate(e) for e in st["anti_cheat_events"]]
            if is_duplicate_or_stale_event(ev_list, norm_event, window_seconds=DEDUP_WINDOW_SECONDS):
                return {
                    "focus_violation_level": sess["focus_violation_level"],
                    "event_count": len(ev_list),
                    "auto_submitted": False,
                    "deduplicated": True,
                    "summary": "短时间窗内重复或过期防作弊事件已自动合并去重",
                }
            updated_events = [*ev_list, norm_event]
            evaluated_level, should_auto_submit, summary = evaluate_focus_violation(updated_events, bp.interview_focus_policy)
            level = max_violation_level(sess["focus_violation_level"], evaluated_level)
            st["anti_cheat_events"] = [e.model_dump(mode="json") for e in updated_events]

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
                self._finish_session_unlocked(inv, force_fallback_portrait=True)
            return {
                "focus_violation_level": level.value,
                "event_count": len(updated_events),
                "auto_submitted": should_auto_submit,
                "deduplicated": False,
                "summary": summary,
            }

    def _finish_session_unlocked(
        self,
        inv: Any,
        *,
        emit_event: bool = True,
        require_min_turns: int = 0,
        force_fallback_portrait: bool = False,
    ) -> InterviewAssessmentEnvelope:
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            self._start_session_unlocked(inv)
            sess = self.store.find_by_candidate(inv.candidate_id)
        assert sess is not None
        # 严格幂等：完赛后直接返回已封存信封，不重复递增版本或触发下游事件
        if sess["interview_status"] == "COMPLETED" and sess["envelope"] is not None:
            return sess["envelope"]

        st = dict(sess["state"])
        if require_min_turns > 0 and len(st.get("turns") or []) < require_min_turns:
            raise HandoffPreconditionError(
                missing_stage="M7 InterviewSession",
                expected_status=f"AT_LEAST_{require_min_turns}_TURNS",
                detail=f"至少完成 {require_min_turns} 轮面试作答后才可结束面试",
            )

        bp = self.depot.require_blueprint(inv.job_slug)
        ev_list = [AntiCheatEvent.model_validate(e) for e in st["anti_cheat_events"]]
        evaluated_level, _, _ = evaluate_focus_violation(ev_list, bp.interview_focus_policy)
        level = max_violation_level(sess["focus_violation_level"], evaluated_level)
        portrait = synthesize_final_person_portrait(
            self.gateway,
            facet_ledger=st.get("facet_ledger") or init_facet_ledger(float(st.get("capability_score", 70.0)), float(st.get("authenticity_confidence", 75.0))),
            turns=list(st.get("turns") or []),
            flags=list(st.get("flags") or []),
            focus_level=level,
            ammo=st.get("ammo"),
            strict_llm=bool(self.gateway and self.gateway.is_configured and not force_fallback_portrait),
        )
        st["person_portrait"] = portrait

        env = InterviewAssessmentEnvelope(
            interview_session_id=sess["interview_session_id"],
            candidate_id=inv.candidate_id,
            job_slug=inv.job_slug,
            playbook_id=str(st.get("playbook_id") or PLAYBOOK_ID),
            interview_status="COMPLETED",
            turns=list(st["turns"]),
            resolved_hypotheses=list(st["resolved_hypotheses"]),
            person_portrait=portrait,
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
                f"五维全息自由面试完赛：核验能力 {env.verified_capability_score}，真实度 {env.verified_authenticity_confidence}，防作弊等级 {level.value}",
            )
        return env

    def finish_session(
        self,
        token: str,
        *,
        emit_event: bool = True,
        require_min_turns: int = 0,
    ) -> InterviewAssessmentEnvelope:
        inv = self.depot.require_active_invitation(token, "INTERVIEW")
        with self._candidate_lock(inv.candidate_id):
            return self._finish_session_unlocked(inv, emit_event=emit_event, require_min_turns=require_min_turns)

    def get_session(self, token: str) -> dict[str, Any] | None:
        inv = self.depot.require_active_invitation(token, "INTERVIEW")
        sess = self.store.find_by_candidate(inv.candidate_id)
        if sess is None:
            return None
        return self._public_view(sess)

    @staticmethod
    def _format_admin_transcript(sess: dict[str, Any]) -> dict[str, Any]:
        # TRACE: M7-FN-02 / M7-FN-03 / M7-FN-04 -> 管理端聊天记录、逐轮暗评与五维人物侧写只读视图
        st = dict(sess["state"])
        env = sess["envelope"]
        turns = list(st.get("turns") or (env.turns if env else []))
        final_cap = float(env.verified_capability_score) if env is not None else float(st.get("capability_score", 70.0))
        final_auth = float(env.verified_authenticity_confidence) if env is not None else float(st.get("authenticity_confidence", 75.0))

        if "initial_capability_score" in st and "initial_authenticity_confidence" in st:
            cur_cap = round(max(0.0, min(100.0, float(st["initial_capability_score"]))), 2)
            cur_auth = round(max(0.0, min(100.0, float(st["initial_authenticity_confidence"]))), 2)
        else:
            sum_cap_d = sum(float(t.get("capability_delta", 0.0)) for t in turns)
            sum_auth_d = sum(float(t.get("auth_delta", 0.0)) for t in turns)
            cur_cap = round(max(0.0, min(100.0, final_cap - sum_cap_d)), 2)
            cur_auth = round(max(0.0, min(100.0, final_auth - sum_auth_d)), 2)
        trajectory: list[dict[str, Any]] = [{"label": "初始", "capability": cur_cap, "authenticity": cur_auth}]
        for idx, t in enumerate(turns, start=1):
            cur_cap = round(max(0.0, min(100.0, cur_cap + float(t.get("capability_delta", 0.0)))), 2)
            cur_auth = round(max(0.0, min(100.0, cur_auth + float(t.get("auth_delta", 0.0)))), 2)
            trajectory.append({"label": f"第{t.get('turn', idx)}轮", "capability": cur_cap, "authenticity": cur_auth})

        flags = list(st.get("flags") or (env.flags if env else []))
        portrait = dict(st.get("person_portrait") or (env.person_portrait if env else {}))
        if not portrait.get("facet_scores"):
            portrait = build_person_portrait(
                st.get("facet_ledger") or init_facet_ledger(final_cap, final_auth),
                turns,
                flags,
                sess["focus_violation_level"],
            )

        return {
            "interview_session_id": sess["interview_session_id"],
            "candidate_id": sess["candidate_id"],
            "job_slug": sess["job_slug"],
            "interview_status": sess["interview_status"],
            "playbook_id": str(st.get("playbook_id") or (env.playbook_id if env else PLAYBOOK_ID)),
            "focus_violation_level": sess["focus_violation_level"],
            "ammo": dict(st.get("ammo") or {"primary_topic": "", "anchors": [], "source_count": 0}),
            "turns": turns,
            "person_portrait": portrait,
            "resolved_hypotheses": list(st.get("resolved_hypotheses") or (env.resolved_hypotheses if env else [])),
            "anti_cheat_events": list(st.get("anti_cheat_events") or ([e.model_dump(mode="json") for e in env.anti_cheat_events] if env else [])),
            "flags": flags,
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
