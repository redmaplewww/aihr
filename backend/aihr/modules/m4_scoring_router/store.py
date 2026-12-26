# TRACE: M4-FN-03 / M4-IMPL-03 -> docs/modules/M4-scoring-router/functional.md
"""M4 专属私有表（m4_scoring_routes）持久化。"""

from __future__ import annotations

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.envelopes import ScoringRouteEnvelope, utc_now_iso

_M4_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m4_scoring_routes (
            candidate_id TEXT PRIMARY KEY,
            job_slug TEXT NOT NULL,
            route_decision TEXT NOT NULL,
            total_balanced_score REAL,
            capability_score REAL,
            authenticity_confidence REAL,
            coverage_ratio TEXT NOT NULL,
            envelope_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_m4_routes_decision
            ON m4_scoring_routes (job_slug, route_decision);
        """,
    ),
]


class ScoringRouteStore:
    def __init__(self, kernel: SQLiteKernel) -> None:
        self.kernel = kernel
        self.kernel.apply_module_migrations("M4", _M4_MIGRATIONS)

    def save(self, env: ScoringRouteEnvelope) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m4_scoring_routes
                    (candidate_id, job_slug, route_decision, total_balanced_score, capability_score, authenticity_confidence, coverage_ratio, envelope_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(candidate_id) DO UPDATE SET
                    route_decision = excluded.route_decision,
                    total_balanced_score = excluded.total_balanced_score,
                    capability_score = excluded.capability_score,
                    authenticity_confidence = excluded.authenticity_confidence,
                    coverage_ratio = excluded.coverage_ratio,
                    envelope_json = excluded.envelope_json,
                    updated_at = excluded.updated_at
                """,
                (
                    env.candidate_id,
                    env.job_slug,
                    env.route_decision.value,
                    env.total_balanced_score,
                    env.capability_score,
                    env.authenticity_confidence,
                    env.coverage_ratio,
                    env.model_dump_json(),
                    utc_now_iso(),
                ),
            )

    def get(self, candidate_id: str) -> ScoringRouteEnvelope | None:
        with self.kernel.connect() as conn:
            row = conn.execute(
                "SELECT envelope_json FROM m4_scoring_routes WHERE candidate_id=?",
                (candidate_id,),
            ).fetchone()
        return ScoringRouteEnvelope.model_validate_json(str(row["envelope_json"])) if row is not None else None

    def list_all(self, job_slug: str | None = None) -> list[ScoringRouteEnvelope]:
        with self.kernel.connect() as conn:
            if job_slug:
                rows = conn.execute(
                    "SELECT envelope_json FROM m4_scoring_routes WHERE job_slug=? ORDER BY updated_at DESC",
                    (job_slug,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT envelope_json FROM m4_scoring_routes ORDER BY updated_at DESC"
                ).fetchall()
        return [ScoringRouteEnvelope.model_validate_json(str(r["envelope_json"])) for r in rows]
