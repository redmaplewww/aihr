# TRACE: M8-FN-01 / M8-IMPL-01 -> docs/modules/M8-executive-dossier/functional.md
"""M8 专属私有表（m8_executive_dossiers）持久化。"""

from __future__ import annotations

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.envelopes import ExecutiveDossierEnvelope, utc_now_iso

_M8_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m8_executive_dossiers (
            candidate_id TEXT PRIMARY KEY,
            job_slug TEXT NOT NULL,
            verdict_tier TEXT NOT NULL,
            verified_capability_score REAL NOT NULL,
            authenticity_confidence REAL NOT NULL,
            envelope_json TEXT NOT NULL,
            generated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_m8_dossiers_verdict
            ON m8_executive_dossiers (job_slug, verdict_tier);
        """,
    ),
]


class DossierStore:
    def __init__(self, kernel: SQLiteKernel) -> None:
        self.kernel = kernel
        self.kernel.apply_module_migrations("M8", _M8_MIGRATIONS)

    def save(self, env: ExecutiveDossierEnvelope) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m8_executive_dossiers
                    (candidate_id, job_slug, verdict_tier, verified_capability_score, authenticity_confidence, envelope_json, generated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(candidate_id) DO UPDATE SET
                    verdict_tier = excluded.verdict_tier,
                    verified_capability_score = excluded.verified_capability_score,
                    authenticity_confidence = excluded.authenticity_confidence,
                    envelope_json = excluded.envelope_json,
                    generated_at = excluded.generated_at
                """,
                (
                    env.candidate_id,
                    env.job_slug,
                    env.verdict_tier.value,
                    env.verified_capability_score,
                    env.authenticity_confidence,
                    env.model_dump_json(),
                    utc_now_iso(),
                ),
            )

    def get(self, candidate_id: str) -> ExecutiveDossierEnvelope | None:
        with self.kernel.connect() as conn:
            row = conn.execute(
                "SELECT envelope_json FROM m8_executive_dossiers WHERE candidate_id=?",
                (candidate_id,),
            ).fetchone()
        return ExecutiveDossierEnvelope.model_validate_json(str(row["envelope_json"])) if row is not None else None

    def list_all(self, job_slug: str | None = None) -> list[ExecutiveDossierEnvelope]:
        with self.kernel.connect() as conn:
            if job_slug:
                rows = conn.execute(
                    "SELECT envelope_json FROM m8_executive_dossiers WHERE job_slug=? ORDER BY verified_capability_score DESC",
                    (job_slug,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT envelope_json FROM m8_executive_dossiers ORDER BY verified_capability_score DESC"
                ).fetchall()
        return [ExecutiveDossierEnvelope.model_validate_json(str(r["envelope_json"])) for r in rows]
