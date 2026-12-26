# TRACE: M3-FN-01 / M3-FN-04 / M3-FN-06 / M3-IMPL-01 / M3-IMPL-06 -> docs/modules/M3-static-forensics/functional.md
"""M3 专属私有三表（m3_forensic_ledgers / m3_repo_audits / m3_docker_runs）持久化。"""

from __future__ import annotations

import json
from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.envelopes import ForensicLedgerEnvelope, utc_now_iso

_M3_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m3_forensic_ledgers (
            candidate_id TEXT PRIMARY KEY,
            job_slug TEXT NOT NULL,
            analysis_mode TEXT NOT NULL,
            envelope_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS m3_repo_audits (
            audit_id TEXT PRIMARY KEY,
            candidate_id TEXT NOT NULL,
            repo_url TEXT NOT NULL,
            originality_tier TEXT NOT NULL,
            diff_summary_json TEXT,
            agentops_json TEXT,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_m3_repo_candidate
            ON m3_repo_audits (candidate_id);
        CREATE TABLE IF NOT EXISTS m3_docker_runs (
            run_id TEXT PRIMARY KEY,
            audit_id TEXT NOT NULL,
            boot_status TEXT NOT NULL,
            docs_blocked_verified INTEGER NOT NULL,
            ux_report_json TEXT,
            created_at TEXT NOT NULL
        );
        """,
    ),
]


class ForensicsStore:
    def __init__(self, kernel: SQLiteKernel) -> None:
        self.kernel = kernel
        self.kernel.apply_module_migrations("M3", _M3_MIGRATIONS)

    def save_ledger(self, env: ForensicLedgerEnvelope) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m3_forensic_ledgers (candidate_id, job_slug, analysis_mode, envelope_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(candidate_id) DO UPDATE SET
                    analysis_mode = excluded.analysis_mode,
                    envelope_json = excluded.envelope_json,
                    created_at = excluded.created_at
                """,
                (env.candidate_id, env.job_slug, env.analysis_mode, env.model_dump_json(), utc_now_iso()),
            )

    def get_ledger(self, candidate_id: str) -> ForensicLedgerEnvelope | None:
        with self.kernel.connect() as conn:
            row = conn.execute(
                "SELECT envelope_json FROM m3_forensic_ledgers WHERE candidate_id=?",
                (candidate_id,),
            ).fetchone()
        return ForensicLedgerEnvelope.model_validate_json(str(row["envelope_json"])) if row is not None else None

    def list_ledgers(self, job_slug: str | None = None) -> list[ForensicLedgerEnvelope]:
        with self.kernel.connect() as conn:
            if job_slug:
                rows = conn.execute(
                    "SELECT envelope_json FROM m3_forensic_ledgers WHERE job_slug=? ORDER BY created_at DESC",
                    (job_slug,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT envelope_json FROM m3_forensic_ledgers ORDER BY created_at DESC"
                ).fetchall()
        return [ForensicLedgerEnvelope.model_validate_json(str(r["envelope_json"])) for r in rows]

    def save_repo_audit(
        self,
        *,
        audit_id: str,
        candidate_id: str,
        repo_url: str,
        originality_tier: str,
        diff_summary: dict[str, Any] | None,
        agentops: dict[str, Any] | None,
    ) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO m3_repo_audits
                    (audit_id, candidate_id, repo_url, originality_tier, diff_summary_json, agentops_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    audit_id,
                    candidate_id,
                    repo_url,
                    originality_tier,
                    json.dumps(diff_summary, ensure_ascii=False) if diff_summary else None,
                    json.dumps(agentops, ensure_ascii=False) if agentops else None,
                    utc_now_iso(),
                ),
            )

    def list_repo_audits(self, candidate_id: str) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM m3_repo_audits WHERE candidate_id=? ORDER BY created_at DESC",
                (candidate_id,),
            ).fetchall()
        return [
            {
                "audit_id": str(r["audit_id"]),
                "candidate_id": str(r["candidate_id"]),
                "repo_url": str(r["repo_url"]),
                "originality_tier": str(r["originality_tier"]),
                "diff_summary": json.loads(str(r["diff_summary_json"])) if r["diff_summary_json"] else None,
                "agentops": json.loads(str(r["agentops_json"])) if r["agentops_json"] else None,
                "created_at": str(r["created_at"]),
            }
            for r in rows
        ]

    def save_docker_run(
        self,
        *,
        run_id: str,
        audit_id: str,
        boot_status: str,
        docs_blocked_verified: bool,
        ux_report: dict[str, Any] | None,
    ) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO m3_docker_runs
                    (run_id, audit_id, boot_status, docs_blocked_verified, ux_report_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    audit_id,
                    boot_status,
                    1 if docs_blocked_verified else 0,
                    json.dumps(ux_report, ensure_ascii=False) if ux_report else None,
                    utc_now_iso(),
                ),
            )

    def get_docker_run(self, run_id: str) -> dict[str, Any] | None:
        with self.kernel.connect() as conn:
            row = conn.execute("SELECT * FROM m3_docker_runs WHERE run_id=?", (run_id,)).fetchone()
        if row is None:
            return None
        return {
            "run_id": str(row["run_id"]),
            "audit_id": str(row["audit_id"]),
            "boot_status": str(row["boot_status"]),
            "docs_blocked_verified": bool(row["docs_blocked_verified"]),
            "ux_report": json.loads(str(row["ux_report_json"])) if row["ux_report_json"] else None,
            "created_at": str(row["created_at"]),
        }
