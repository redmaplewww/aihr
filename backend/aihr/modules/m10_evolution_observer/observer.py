# TRACE: M10-FN-01 / M10-DES-01 / M10-IMPL-01 / M10-DEMO-01 -> docs/modules/M10-evolution-observer/functional.md
"""M10 静默观察采集器：捕获 M3 自由洞察线索、跨关分差背离与人工纠偏。"""

from __future__ import annotations

import uuid
from typing import Any

from aihr.kernel.depot import EnvelopeDepot

from .store import EvolutionStore


class ObservationCollector:
    def __init__(self, depot: EnvelopeDepot, store: EvolutionStore) -> None:
        self.depot = depot
        self.store = store

    def collect_from_forensics(self, candidate_id: str) -> int:
        ledger = self.depot.get_forensic_ledger(candidate_id)
        if ledger is None:
            return 0
        count = 0
        for cand in ledger.observation_candidates:
            obs_id = f"obs_{uuid.uuid4().hex[:10]}"
            self.store.save_observation(
                obs_id=obs_id,
                source_type="M3_FREE_INSIGHT",
                candidate_id=candidate_id,
                job_slug=ledger.job_slug,
                signal_summary=str(cand.get("summary") or cand.get("signal_type") or "M3 自由洞察线索"),
                evidence=cand,
            )
            count += 1
        return count

    def collect_divergence_if_large(self, candidate_id: str, *, threshold: float = 20.0) -> int:
        scoring = self.depot.get_scoring_route(candidate_id)
        if scoring is None:
            return 0
        interview = self.depot.get_interview_assessment(candidate_id)
        exam = self.depot.get_exam_assessment(candidate_id)

        claimed = float(scoring.total_balanced_score)
        measured: float | None = None
        stage_name = ""
        if interview is not None:
            measured = float(interview.verified_capability_score)
            stage_name = "M7"
        elif exam is not None:
            measured = float(exam.exam_total_score)
            stage_name = "M6"

        if measured is None:
            return 0
        delta = round(claimed - measured, 2)
        if abs(delta) < threshold:
            return 0

        self.store.save_observation(
            obs_id=f"obs_{uuid.uuid4().hex[:10]}",
            source_type=f"DIVERGENCE_M4_VS_{stage_name}",
            candidate_id=candidate_id,
            job_slug=scoring.job_slug,
            signal_summary=f"初筛分 {claimed} 与实测分 {measured}（{stage_name}）背离达 {delta}",
            evidence={"claimed": claimed, "measured": measured, "delta": delta, "stage": stage_name},
        )
        return 1

    def collect_manual_override(self, candidate_id: str, job_slug: str, detail: dict[str, Any]) -> None:
        self.store.save_observation(
            obs_id=f"obs_{uuid.uuid4().hex[:10]}",
            source_type="HR_MANUAL_OVERRIDE",
            candidate_id=candidate_id,
            job_slug=job_slug,
            signal_summary=str(detail.get("summary") or "M5 人工复核/发函纠偏事件"),
            evidence=detail,
        )
