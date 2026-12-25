# TRACE: M0-FN-02 / M0-DES-02 / M0-IMPL-02 -> docs/modules/M0-kernel-studio/functional.md
"""SQLite WAL 连接内核与分模块表名前缀强校验迁移器。"""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .envelopes import utc_now_iso

_CREATE_TABLE_RE = re.compile(
    r"\bCREATE\s+(?:TEMP\s+|TEMPORARY\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?([A-Za-z_][A-Za-z0-9_]*)[`\"\]]?",
    re.IGNORECASE,
)
_CREATE_INDEX_ON_RE = re.compile(
    r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?[A-Za-z_][A-Za-z0-9_]*[`\"\]]?\s+ON\s+[`\"\[]?([A-Za-z_][A-Za-z0-9_]*)[`\"\]]?",
    re.IGNORECASE,
)

_M0_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m0_schema_migrations (
            module_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            applied_at TEXT NOT NULL,
            PRIMARY KEY (module_id, version)
        );
        """,
    ),
    (
        2,
        """
        CREATE TABLE IF NOT EXISTS m0_envelopes (
            envelope_type TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            version INTEGER NOT NULL DEFAULT 1,
            status_tag TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            produced_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (envelope_type, subject_id, version)
        );
        CREATE INDEX IF NOT EXISTS idx_m0_envelopes_subject
            ON m0_envelopes (subject_id, envelope_type, version);
        """,
    ),
    (
        3,
        """
        CREATE TABLE IF NOT EXISTS m0_handoff_events (
            event_id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            producer_module TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            target_modules_json TEXT NOT NULL,
            dispatch_status TEXT NOT NULL,
            detail TEXT,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_m0_handoff_subject
            ON m0_handoff_events (subject_id, created_at);
        """,
    ),
]


def _validate_ddl_prefix(module_id: str, sql: str) -> None:
    expected_prefix = f"{module_id.lower()}_"
    tables = _CREATE_TABLE_RE.findall(sql) + _CREATE_INDEX_ON_RE.findall(sql)
    for table_name in tables:
        if not table_name.lower().startswith(expected_prefix):
            raise ValueError(
                f"分表隔离越界：模块 {module_id} 只允许操作 '{expected_prefix}*' 前缀表，拒绝操作 '{table_name}'"
            )


class SQLiteKernel:
    """统一管理 SQLite WAL 连接与按模块前缀隔离的幂等迁移。"""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.apply_module_migrations("M0", _M0_MIGRATIONS)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            conn.execute("PRAGMA busy_timeout=15000;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def apply_module_migrations(self, module_id: str, migrations: list[tuple[int, str]]) -> list[int]:
        mod_key = module_id.upper()
        applied_now: list[int] = []
        # 先做全量前缀校验，再动数据库，确保越界 DDL 零副作用
        for _, sql in migrations:
            _validate_ddl_prefix(mod_key, sql)

        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS m0_schema_migrations (
                    module_id TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    applied_at TEXT NOT NULL,
                    PRIMARY KEY (module_id, version)
                );
                """
            )
            existing = {
                int(row["version"])
                for row in conn.execute(
                    "SELECT version FROM m0_schema_migrations WHERE module_id = ?",
                    (mod_key,),
                ).fetchall()
            }
            for version, sql in sorted(migrations, key=lambda x: x[0]):
                if version in existing:
                    continue
                conn.executescript(sql)
                conn.execute(
                    "INSERT INTO m0_schema_migrations (module_id, version, applied_at) VALUES (?, ?, ?)",
                    (mod_key, int(version), utc_now_iso()),
                )
                applied_now.append(int(version))
        return applied_now

    def list_tables(self) -> list[str]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        return [str(r["name"]) for r in rows]

    def health_info(self) -> dict[str, Any]:
        with self.connect() as conn:
            journal_mode = str(conn.execute("PRAGMA journal_mode;").fetchone()[0]).lower()
            fk_enabled = bool(conn.execute("PRAGMA foreign_keys;").fetchone()[0])
        tables = self.list_tables()
        return {
            "db_path": str(self.db_path),
            "journal_mode": journal_mode,
            "foreign_keys": fk_enabled,
            "tables": tables,
            "table_count": len(tables),
        }
