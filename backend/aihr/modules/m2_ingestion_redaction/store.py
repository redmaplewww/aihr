# TRACE: M2-FN-01 / M2-FN-02 / M2-IMPL-01 / M2-IMPL-02 -> docs/modules/M2-ingestion-redaction/functional.md
"""M2 专属私有表（m2_parsed_resumes）持久化。"""

from __future__ import annotations

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.envelopes import ParsedResumeEnvelope, utc_now_iso

_M2_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m2_parsed_resumes (
            candidate_id TEXT PRIMARY KEY,
            job_slug TEXT NOT NULL,
            blueprint_version INTEGER NOT NULL,
            source_sha256 TEXT NOT NULL,
            parse_status TEXT NOT NULL,
            envelope_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(job_slug, source_sha256)
        );
        CREATE INDEX IF NOT EXISTS idx_m2_resumes_job
            ON m2_parsed_resumes (job_slug, parse_status, created_at);
        """,
    ),
]


class ParsedResumeStore:
    def __init__(self, kernel: SQLiteKernel) -> None:
        self.kernel = kernel
        self.kernel.apply_module_migrations("M2", _M2_MIGRATIONS)

    def find_by_sha(self, job_slug: str, source_sha256: str) -> ParsedResumeEnvelope | None:
        with self.kernel.connect() as conn:
            row = conn.execute(
                "SELECT envelope_json FROM m2_parsed_resumes WHERE job_slug=? AND source_sha256=?",
                (job_slug, source_sha256),
            ).fetchone()
        if row is None:
            return None
        return ParsedResumeEnvelope.model_validate_json(str(row["envelope_json"]))

    def save(self, env: ParsedResumeEnvelope) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m2_parsed_resumes
                    (candidate_id, job_slug, blueprint_version, source_sha256, parse_status, envelope_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(candidate_id) DO UPDATE SET
                    blueprint_version = excluded.blueprint_version,
                    parse_status = excluded.parse_status,
                    envelope_json = excluded.envelope_json
                """,
                (
                    env.candidate_id,
                    env.job_slug,
                    env.blueprint_version,
                    env.source_sha256,
                    env.parse_status,
                    env.model_dump_json(),
                    utc_now_iso(),
                ),
            )

    def get(self, candidate_id: str) -> ParsedResumeEnvelope | None:
        with self.kernel.connect() as conn:
            row = conn.execute(
                "SELECT envelope_json FROM m2_parsed_resumes WHERE candidate_id=?",
                (candidate_id,),
            ).fetchone()
        if row is None:
            return None
        return ParsedResumeEnvelope.model_validate_json(str(row["envelope_json"]))

    def list_all(self, job_slug: str | None = None) -> list[ParsedResumeEnvelope]:
        with self.kernel.connect() as conn:
            if job_slug:
                rows = conn.execute(
                    "SELECT envelope_json FROM m2_parsed_resumes WHERE job_slug=? ORDER BY created_at DESC",
                    (job_slug,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT envelope_json FROM m2_parsed_resumes ORDER BY created_at DESC"
                ).fetchall()
        return [ParsedResumeEnvelope.model_validate_json(str(r["envelope_json"])) for r in rows]
