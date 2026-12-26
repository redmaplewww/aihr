# TRACE: M6-FN-01 / M6-FN-04 / M6-IMPL-01 / M6-IMPL-04 -> docs/modules/M6-adversarial-exam/functional.md
"""M6 专属私有表（m6_exam_sessions）持久化。"""

from __future__ import annotations

import json
from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.envelopes import ExamAssessmentEnvelope, utc_now_iso

_M6_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m6_exam_sessions (
            exam_session_id TEXT PRIMARY KEY,
            candidate_id TEXT NOT NULL,
            job_slug TEXT NOT NULL,
            exam_status TEXT NOT NULL,
            internal_json TEXT NOT NULL,
            envelope_json TEXT,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_m6_sessions_cand
            ON m6_exam_sessions (candidate_id);
        """,
    ),
]


class ExamStore:
    def __init__(self, kernel: SQLiteKernel) -> None:
        self.kernel = kernel
        self.kernel.apply_module_migrations("M6", _M6_MIGRATIONS)

    def save_session(
        self,
        *,
        exam_session_id: str,
        candidate_id: str,
        job_slug: str,
        exam_status: str,
        internal_state: dict[str, Any],
        envelope: ExamAssessmentEnvelope | None = None,
    ) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m6_exam_sessions
                    (exam_session_id, candidate_id, job_slug, exam_status, internal_json, envelope_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(exam_session_id) DO UPDATE SET
                    exam_status = excluded.exam_status,
                    internal_json = excluded.internal_json,
                    envelope_json = excluded.envelope_json,
                    updated_at = excluded.updated_at
                """,
                (
                    exam_session_id,
                    candidate_id,
                    job_slug,
                    exam_status,
                    json.dumps(internal_state, ensure_ascii=False),
                    envelope.model_dump_json() if envelope else None,
                    utc_now_iso(),
                ),
            )

    def find_by_candidate(self, candidate_id: str) -> dict[str, Any] | None:
        with self.kernel.connect() as conn:
            row = conn.execute(
                "SELECT * FROM m6_exam_sessions WHERE candidate_id=? ORDER BY updated_at DESC LIMIT 1",
                (candidate_id,),
            ).fetchone()
        return self._row_to_dict(row) if row is not None else None

    def list_in_progress(self) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM m6_exam_sessions WHERE exam_status='IN_PROGRESS'"
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def list_all_sessions(self) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM m6_exam_sessions ORDER BY updated_at DESC"
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    @staticmethod
    def _row_to_dict(row: Any) -> dict[str, Any]:
        return {
            "exam_session_id": str(row["exam_session_id"]),
            "candidate_id": str(row["candidate_id"]),
            "job_slug": str(row["job_slug"]),
            "exam_status": str(row["exam_status"]),
            "internal": json.loads(str(row["internal_json"])),
            "envelope": ExamAssessmentEnvelope.model_validate_json(str(row["envelope_json"])) if row["envelope_json"] else None,
            "updated_at": str(row["updated_at"]),
        }
