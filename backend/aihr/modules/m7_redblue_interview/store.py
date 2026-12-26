# TRACE: M7-FN-01 / M7-FN-04 / M7-IMPL-01 / M7-IMPL-04 -> docs/modules/M7-redblue-interview/functional.md
"""M7 专属私有表（m7_interview_sessions）持久化。"""

from __future__ import annotations

import json
from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.envelopes import InterviewAssessmentEnvelope, utc_now_iso

_M7_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m7_interview_sessions (
            interview_session_id TEXT PRIMARY KEY,
            candidate_id TEXT NOT NULL,
            job_slug TEXT NOT NULL,
            interview_status TEXT NOT NULL,
            focus_violation_level TEXT NOT NULL,
            state_json TEXT NOT NULL,
            envelope_json TEXT,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_m7_sessions_cand
            ON m7_interview_sessions (candidate_id);
        """,
    ),
]


class InterviewStore:
    def __init__(self, kernel: SQLiteKernel) -> None:
        self.kernel = kernel
        self.kernel.apply_module_migrations("M7", _M7_MIGRATIONS)

    def save_session(
        self,
        *,
        interview_session_id: str,
        candidate_id: str,
        job_slug: str,
        interview_status: str,
        focus_violation_level: str,
        state: dict[str, Any],
        envelope: InterviewAssessmentEnvelope | None = None,
    ) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m7_interview_sessions
                    (interview_session_id, candidate_id, job_slug, interview_status, focus_violation_level, state_json, envelope_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(interview_session_id) DO UPDATE SET
                    interview_status = excluded.interview_status,
                    focus_violation_level = excluded.focus_violation_level,
                    state_json = excluded.state_json,
                    envelope_json = excluded.envelope_json,
                    updated_at = excluded.updated_at
                """,
                (
                    interview_session_id,
                    candidate_id,
                    job_slug,
                    interview_status,
                    focus_violation_level,
                    json.dumps(state, ensure_ascii=False),
                    envelope.model_dump_json() if envelope else None,
                    utc_now_iso(),
                ),
            )

    def find_by_candidate(self, candidate_id: str) -> dict[str, Any] | None:
        with self.kernel.connect() as conn:
            row = conn.execute(
                "SELECT * FROM m7_interview_sessions WHERE candidate_id=? ORDER BY updated_at DESC LIMIT 1",
                (candidate_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "interview_session_id": str(row["interview_session_id"]),
            "candidate_id": str(row["candidate_id"]),
            "job_slug": str(row["job_slug"]),
            "interview_status": str(row["interview_status"]),
            "focus_violation_level": str(row["focus_violation_level"]),
            "state": json.loads(str(row["state_json"])),
            "envelope": InterviewAssessmentEnvelope.model_validate_json(str(row["envelope_json"])) if row["envelope_json"] else None,
            "updated_at": str(row["updated_at"]),
        }

    def list_all_sessions(self) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM m7_interview_sessions ORDER BY updated_at DESC"
            ).fetchall()
        return [
            {
                "interview_session_id": str(r["interview_session_id"]),
                "candidate_id": str(r["candidate_id"]),
                "job_slug": str(r["job_slug"]),
                "interview_status": str(r["interview_status"]),
                "focus_violation_level": str(r["focus_violation_level"]),
                "state": json.loads(str(r["state_json"])),
                "envelope": InterviewAssessmentEnvelope.model_validate_json(str(r["envelope_json"])) if r["envelope_json"] else None,
                "updated_at": str(r["updated_at"]),
            }
            for r in rows
        ]
