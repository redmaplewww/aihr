# TRACE: M5-FN-01 / M5-FN-02 / M5-IMPL-01 / M5-IMPL-02 -> docs/modules/M5-outbox-gate/functional.md
"""M5 专属私有两表（m5_gray_reviews / m5_outbox）持久化。"""

from __future__ import annotations

from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.envelopes import InvitationTokenEnvelope, utc_now_iso

_M5_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m5_gray_reviews (
            candidate_id TEXT PRIMARY KEY,
            job_slug TEXT NOT NULL,
            status TEXT NOT NULL,
            reviewer TEXT,
            note TEXT,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS m5_outbox (
            outbox_id TEXT PRIMARY KEY,
            candidate_id TEXT NOT NULL,
            job_slug TEXT NOT NULL,
            invite_type TEXT NOT NULL,
            outbox_status TEXT NOT NULL,
            envelope_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_m5_outbox_cand
            ON m5_outbox (candidate_id, invite_type);
        """,
    ),
]


class OutboxStore:
    def __init__(self, kernel: SQLiteKernel) -> None:
        self.kernel = kernel
        self.kernel.apply_module_migrations("M5", _M5_MIGRATIONS)

    def upsert_gray_review(
        self,
        *,
        candidate_id: str,
        job_slug: str,
        status: str,
        reviewer: str = "",
        note: str = "",
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m5_gray_reviews (candidate_id, job_slug, status, reviewer, note, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(candidate_id) DO UPDATE SET
                    status = excluded.status,
                    reviewer = excluded.reviewer,
                    note = excluded.note,
                    updated_at = excluded.updated_at
                """,
                (candidate_id, job_slug, status, reviewer, note, now),
            )
        return {
            "candidate_id": candidate_id,
            "job_slug": job_slug,
            "status": status,
            "reviewer": reviewer,
            "note": note,
            "updated_at": now,
        }

    def list_gray_queue(self) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            rows = conn.execute("SELECT * FROM m5_gray_reviews ORDER BY updated_at DESC").fetchall()
        return [
            {
                "candidate_id": str(r["candidate_id"]),
                "job_slug": str(r["job_slug"]),
                "status": str(r["status"]),
                "reviewer": str(r["reviewer"] or ""),
                "note": str(r["note"] or ""),
                "updated_at": str(r["updated_at"]),
            }
            for r in rows
        ]

    def save_outbox(self, env: InvitationTokenEnvelope) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m5_outbox (outbox_id, candidate_id, job_slug, invite_type, outbox_status, envelope_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(outbox_id) DO UPDATE SET
                    outbox_status = excluded.outbox_status,
                    envelope_json = excluded.envelope_json
                """,
                (
                    env.outbox_id,
                    env.candidate_id,
                    env.job_slug,
                    env.invite_type,
                    env.outbox_status,
                    env.model_dump_json(),
                    utc_now_iso(),
                ),
            )

    def get_outbox(self, outbox_id: str) -> InvitationTokenEnvelope | None:
        with self.kernel.connect() as conn:
            row = conn.execute("SELECT envelope_json FROM m5_outbox WHERE outbox_id=?", (outbox_id,)).fetchone()
        return InvitationTokenEnvelope.model_validate_json(str(row["envelope_json"])) if row is not None else None

    def find_outbox_for_candidate(self, candidate_id: str, invite_type: str) -> InvitationTokenEnvelope | None:
        with self.kernel.connect() as conn:
            row = conn.execute(
                "SELECT envelope_json FROM m5_outbox WHERE candidate_id=? AND invite_type=? ORDER BY created_at DESC LIMIT 1",
                (candidate_id, invite_type),
            ).fetchone()
        return InvitationTokenEnvelope.model_validate_json(str(row["envelope_json"])) if row is not None else None

    def list_outbox(self) -> list[InvitationTokenEnvelope]:
        with self.kernel.connect() as conn:
            rows = conn.execute("SELECT envelope_json FROM m5_outbox ORDER BY created_at DESC").fetchall()
        return [InvitationTokenEnvelope.model_validate_json(str(r["envelope_json"])) for r in rows]
