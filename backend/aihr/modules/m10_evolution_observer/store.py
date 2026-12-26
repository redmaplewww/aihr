# TRACE: M10-FN-01..04 / M10-IMPL-01..04 -> docs/modules/M10-evolution-observer/functional.md
"""M10 专属私有四表（m10_observations / m10_rule_proposals / m10_active_rules / m10_shadow_runs）持久化。"""

from __future__ import annotations

import json
from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.envelopes import EvolutionRuleEnvelope, utc_now_iso

_M10_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m10_observations (
            obs_id TEXT PRIMARY KEY,
            source_type TEXT NOT NULL,
            candidate_id TEXT NOT NULL,
            job_slug TEXT NOT NULL,
            signal_summary TEXT NOT NULL,
            evidence_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS m10_rule_proposals (
            proposal_id TEXT PRIMARY KEY,
            job_slug TEXT NOT NULL,
            target_stage TEXT NOT NULL,
            title TEXT NOT NULL,
            judgment_guide TEXT NOT NULL,
            examples_json TEXT NOT NULL,
            backtest_json TEXT,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS m10_active_rules (
            rule_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            job_slug TEXT NOT NULL,
            target_stage TEXT NOT NULL,
            status TEXT NOT NULL,
            envelope_json TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (rule_id, version)
        );
        CREATE TABLE IF NOT EXISTS m10_shadow_runs (
            run_id TEXT PRIMARY KEY,
            proposal_id TEXT NOT NULL,
            caught_risk_count INTEGER NOT NULL,
            gold_false_positive_rate REAL NOT NULL,
            sample_size INTEGER NOT NULL,
            detail_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """,
    ),
]


class EvolutionStore:
    def __init__(self, kernel: SQLiteKernel) -> None:
        self.kernel = kernel
        self.kernel.apply_module_migrations("M10", _M10_MIGRATIONS)

    def save_observation(
        self,
        *,
        obs_id: str,
        source_type: str,
        candidate_id: str,
        job_slug: str,
        signal_summary: str,
        evidence: dict[str, Any],
    ) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m10_observations (obs_id, source_type, candidate_id, job_slug, signal_summary, evidence_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (obs_id, source_type, candidate_id, job_slug, signal_summary, json.dumps(evidence, ensure_ascii=False), utc_now_iso()),
            )

    def list_observations(self, job_slug: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            if job_slug:
                rows = conn.execute(
                    "SELECT * FROM m10_observations WHERE job_slug=? ORDER BY created_at DESC LIMIT ?",
                    (job_slug, int(limit)),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM m10_observations ORDER BY created_at DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
        return [
            {
                "obs_id": str(r["obs_id"]),
                "source_type": str(r["source_type"]),
                "candidate_id": str(r["candidate_id"]),
                "job_slug": str(r["job_slug"]),
                "signal_summary": str(r["signal_summary"]),
                "evidence": json.loads(str(r["evidence_json"])),
                "created_at": str(r["created_at"]),
            }
            for r in rows
        ]

    def save_proposal(
        self,
        *,
        proposal_id: str,
        job_slug: str,
        target_stage: str,
        title: str,
        judgment_guide: str,
        examples: dict[str, Any],
        backtest: dict[str, Any] | None = None,
        status: str = "PENDING_BACKTEST",
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m10_rule_proposals
                    (proposal_id, job_slug, target_stage, title, judgment_guide, examples_json, backtest_json, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(proposal_id) DO UPDATE SET
                    backtest_json = excluded.backtest_json,
                    status = excluded.status
                """,
                (
                    proposal_id,
                    job_slug,
                    target_stage,
                    title,
                    judgment_guide,
                    json.dumps(examples, ensure_ascii=False),
                    json.dumps(backtest, ensure_ascii=False) if backtest else None,
                    status,
                    now,
                ),
            )
        return self.get_proposal(proposal_id) or {}

    def get_proposal(self, proposal_id: str) -> dict[str, Any] | None:
        with self.kernel.connect() as conn:
            row = conn.execute("SELECT * FROM m10_rule_proposals WHERE proposal_id=?", (proposal_id,)).fetchone()
        if row is None:
            return None
        return {
            "proposal_id": str(row["proposal_id"]),
            "job_slug": str(row["job_slug"]),
            "target_stage": str(row["target_stage"]),
            "title": str(row["title"]),
            "judgment_guide": str(row["judgment_guide"]),
            "examples": json.loads(str(row["examples_json"])),
            "backtest": json.loads(str(row["backtest_json"])) if row["backtest_json"] else None,
            "status": str(row["status"]),
            "created_at": str(row["created_at"]),
        }

    def list_proposals(self, job_slug: str | None = None) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            if job_slug:
                rows = conn.execute(
                    "SELECT * FROM m10_rule_proposals WHERE job_slug=? ORDER BY created_at DESC",
                    (job_slug,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM m10_rule_proposals ORDER BY created_at DESC").fetchall()
        return [
            {
                "proposal_id": str(r["proposal_id"]),
                "job_slug": str(r["job_slug"]),
                "target_stage": str(r["target_stage"]),
                "title": str(r["title"]),
                "judgment_guide": str(r["judgment_guide"]),
                "examples": json.loads(str(r["examples_json"])),
                "backtest": json.loads(str(r["backtest_json"])) if r["backtest_json"] else None,
                "status": str(r["status"]),
                "created_at": str(r["created_at"]),
            }
            for r in rows
        ]

    def save_shadow_run(
        self,
        *,
        run_id: str,
        proposal_id: str,
        caught_risk_count: int,
        gold_false_positive_rate: float,
        sample_size: int,
        detail: dict[str, Any],
    ) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m10_shadow_runs
                    (run_id, proposal_id, caught_risk_count, gold_false_positive_rate, sample_size, detail_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    proposal_id,
                    int(caught_risk_count),
                    float(gold_false_positive_rate),
                    int(sample_size),
                    json.dumps(detail, ensure_ascii=False),
                    utc_now_iso(),
                ),
            )

    def save_active_rule(self, env: EvolutionRuleEnvelope) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m10_active_rules (rule_id, version, job_slug, target_stage, status, envelope_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(rule_id, version) DO UPDATE SET
                    status = excluded.status,
                    envelope_json = excluded.envelope_json,
                    updated_at = excluded.updated_at
                """,
                (
                    env.rule_id,
                    env.version,
                    env.job_slug,
                    env.target_stage,
                    env.status,
                    env.model_dump_json(),
                    utc_now_iso(),
                ),
            )

    def list_rule_versions(self, rule_id: str | None = None) -> list[EvolutionRuleEnvelope]:
        with self.kernel.connect() as conn:
            if rule_id:
                rows = conn.execute(
                    "SELECT envelope_json FROM m10_active_rules WHERE rule_id=? ORDER BY version DESC",
                    (rule_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT envelope_json FROM m10_active_rules ORDER BY rule_id ASC, version DESC"
                ).fetchall()
        return [EvolutionRuleEnvelope.model_validate_json(str(r["envelope_json"])) for r in rows]

    def list_latest_active_rules(
        self,
        job_slug: str | None = None,
        target_stage: str | None = None,
    ) -> list[EvolutionRuleEnvelope]:
        all_rows = self.list_rule_versions()
        latest_by_id: dict[str, EvolutionRuleEnvelope] = {}
        for env in all_rows:
            if env.rule_id not in latest_by_id or env.version > latest_by_id[env.rule_id].version:
                latest_by_id[env.rule_id] = env
        out: list[EvolutionRuleEnvelope] = []
        for env in latest_by_id.values():
            if env.status != "ACTIVE":
                continue
            if job_slug and env.job_slug != job_slug:
                continue
            if target_stage and env.target_stage != target_stage:
                continue
            out.append(env)
        return out
