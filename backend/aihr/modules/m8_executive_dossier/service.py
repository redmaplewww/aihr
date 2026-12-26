# TRACE: M8-FN-01..03 / M8-DES-01..03 / M8-IMPL-01..03 -> docs/modules/M8-executive-dossier/functional.md
"""M8 终审报告合成与漏斗服务（对 M1..M7 保持 100% 纯只读）。"""

from __future__ import annotations

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import ExecutiveDossierEnvelope, HandoffEventType, ParsedResumeEnvelope
from aihr.kernel.handoff import HandoffBus, HandoffEvent

from .funnel_stats import compute_funnel_overview
from .store import DossierStore
from .synthesizer import compute_meta_competencies, synthesize_dossier


class DossierService:
    def __init__(self, kernel: SQLiteKernel, depot: EnvelopeDepot, handoff_bus: HandoffBus) -> None:
        self.kernel = kernel
        self.depot = depot
        self.handoff_bus = handoff_bus
        self.store = DossierStore(kernel)

    def synthesize_for_candidate(self, candidate_id: str, *, emit_event: bool = True) -> ExecutiveDossierEnvelope:
        parsed = self.depot.get_latest_envelope("ParsedResumeEnvelope", candidate_id, ParsedResumeEnvelope)
        forensic = self.depot.get_forensic_ledger(candidate_id)
        scoring = self.depot.get_scoring_route(candidate_id)
        exam = self.depot.get_exam_assessment(candidate_id)
        interview = self.depot.get_interview_assessment(candidate_id)

        job_slug = (
            (parsed.job_slug if parsed else None)
            or (scoring.job_slug if scoring else None)
            or (forensic.job_slug if forensic else None)
            or (exam.job_slug if exam else None)
            or (interview.job_slug if interview else None)
            or "ai-agent-engineer"
        )
        env = synthesize_dossier(
            candidate_id=candidate_id,
            job_slug=job_slug,
            parsed=parsed,
            forensic=forensic,
            scoring=scoring,
            exam=exam,
            interview=interview,
        )
        self.store.save(env)
        self.depot.publish_envelope("ExecutiveDossierEnvelope", candidate_id, env.verdict_tier.value, "M8", env)
        if emit_event:
            self.handoff_bus.emit(
                HandoffEventType.DOSSIER_SYNTHESIZED,
                "M8",
                candidate_id,
                f"终审报告已生成：{env.verdict_tier.value}（水分差 {env.water_squeezed_delta}，防作弊 {env.focus_violation_level.value}）",
            )
        return env

    def funnel_overview(self, job_slug: str | None = None) -> dict:
        return compute_funnel_overview(self.kernel, job_slug=job_slug)

    def get_meta_competencies(self, candidate_id: str) -> dict:
        forensic = self.depot.get_forensic_ledger(candidate_id)
        scoring = self.depot.get_scoring_route(candidate_id)
        exam = self.depot.get_exam_assessment(candidate_id)
        interview = self.depot.get_interview_assessment(candidate_id)
        return compute_meta_competencies(
            candidate_id=candidate_id,
            forensic=forensic,
            scoring=scoring,
            exam=exam,
            interview=interview,
        )

    def list_meta_competencies(self, job_slug: str | None = None) -> list[dict]:
        dossiers = self.store.list_all(job_slug)
        return [self.get_meta_competencies(d.candidate_id) for d in dossiers]

    def on_stage_progressed(self, event: HandoffEvent) -> None:
        try:
            self.synthesize_for_candidate(event.subject_id, emit_event=True)
        except Exception:
            return
