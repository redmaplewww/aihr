# TRACE: M9-FN-01 / M9-FN-04 / M9-IMPL-01 / M9-IMPL-04 -> docs/modules/M9-knowledge-hub/functional.md
"""M9 专属私有四表（m9_kb_documents / m9_kb_chunks / m9_project_slices / m9_oss_fingerprints）存储。"""

from __future__ import annotations

import json
from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.envelopes import utc_now_iso

_M9_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m9_kb_documents (
            doc_id TEXT PRIMARY KEY,
            asset_type TEXT NOT NULL,
            job_slug TEXT,
            title TEXT NOT NULL,
            content_text TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            tech_stack_json TEXT NOT NULL,
            source_ref TEXT,
            version INTEGER NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS m9_kb_chunks (
            chunk_id TEXT PRIMARY KEY,
            doc_id TEXT NOT NULL,
            chunk_text TEXT NOT NULL,
            skeleton_tokens_json TEXT NOT NULL,
            embedding_json TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_m9_chunks_doc
            ON m9_kb_chunks (doc_id);
        CREATE TABLE IF NOT EXISTS m9_project_slices (
            slice_id TEXT PRIMARY KEY,
            doc_id TEXT NOT NULL,
            project_summary TEXT NOT NULL,
            tech_stack_json TEXT NOT NULL,
            skeleton_signature TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_m9_slices_sig
            ON m9_project_slices (skeleton_signature);
        CREATE TABLE IF NOT EXISTS m9_oss_fingerprints (
            fp_id TEXT PRIMARY KEY,
            upstream_repo_url TEXT NOT NULL,
            repo_name TEXT NOT NULL,
            signature_tokens_json TEXT NOT NULL,
            key_paths_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """,
    ),
]


class KnowledgeStore:
    def __init__(self, kernel: SQLiteKernel) -> None:
        self.kernel = kernel
        self.kernel.apply_module_migrations("M9", _M9_MIGRATIONS)

    def save_document_with_chunks(
        self,
        *,
        doc_id: str,
        asset_type: str,
        job_slug: str | None,
        title: str,
        content_text: str,
        tags: list[str],
        tech_stack: list[str],
        source_ref: str,
        version: int,
        status: str,
        chunks: list[tuple[str, str, list[str], list[float] | None]],
        project_slice: tuple[str, str, list[str], str] | None = None,
    ) -> None:
        now = utc_now_iso()
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m9_kb_documents
                    (doc_id, asset_type, job_slug, title, content_text, tags_json, tech_stack_json, source_ref, version, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(doc_id) DO UPDATE SET
                    asset_type = excluded.asset_type,
                    job_slug = excluded.job_slug,
                    title = excluded.title,
                    content_text = excluded.content_text,
                    tags_json = excluded.tags_json,
                    tech_stack_json = excluded.tech_stack_json,
                    source_ref = excluded.source_ref,
                    version = excluded.version,
                    status = excluded.status
                """,
                (
                    doc_id,
                    asset_type,
                    job_slug,
                    title,
                    content_text,
                    json.dumps(tags, ensure_ascii=False),
                    json.dumps(tech_stack, ensure_ascii=False),
                    source_ref,
                    version,
                    status,
                    now,
                ),
            )
            conn.execute("DELETE FROM m9_kb_chunks WHERE doc_id=?", (doc_id,))
            for chunk_id, chunk_text, tokens, emb in chunks:
                conn.execute(
                    """
                    INSERT INTO m9_kb_chunks (chunk_id, doc_id, chunk_text, skeleton_tokens_json, embedding_json)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        chunk_id,
                        doc_id,
                        chunk_text,
                        json.dumps(tokens, ensure_ascii=False),
                        json.dumps(emb) if emb is not None else None,
                    ),
                )
            if project_slice is not None:
                slice_id, summary, stack, signature = project_slice
                conn.execute("DELETE FROM m9_project_slices WHERE doc_id=?", (doc_id,))
                conn.execute(
                    """
                    INSERT INTO m9_project_slices (slice_id, doc_id, project_summary, tech_stack_json, skeleton_signature)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (slice_id, doc_id, summary, json.dumps(stack, ensure_ascii=False), signature),
                )

    def get_document(self, doc_id: str) -> dict[str, Any] | None:
        with self.kernel.connect() as conn:
            row = conn.execute("SELECT * FROM m9_kb_documents WHERE doc_id=?", (doc_id,)).fetchone()
        return self._row_to_doc(row) if row is not None else None

    def list_documents(self, asset_type: str | None = None, job_slug: str | None = None) -> list[dict[str, Any]]:
        clauses = ["status != 'ARCHIVED'"]
        params: list[Any] = []
        if asset_type:
            clauses.append("asset_type = ?")
            params.append(asset_type)
        if job_slug:
            clauses.append("(job_slug = ? OR job_slug IS NULL)")
            params.append(job_slug)
        sql = f"SELECT * FROM m9_kb_documents WHERE {' AND '.join(clauses)} ORDER BY created_at DESC"
        with self.kernel.connect() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [self._row_to_doc(r) for r in rows]

    def delete_document(self, doc_id: str) -> bool:
        with self.kernel.connect() as conn:
            cur = conn.execute("DELETE FROM m9_kb_documents WHERE doc_id=?", (doc_id,))
            conn.execute("DELETE FROM m9_kb_chunks WHERE doc_id=?", (doc_id,))
            conn.execute("DELETE FROM m9_project_slices WHERE doc_id=?", (doc_id,))
            return cur.rowcount > 0

    def save_oss_fingerprint(
        self,
        *,
        fp_id: str,
        upstream_repo_url: str,
        repo_name: str,
        signature_tokens: list[str],
        key_paths: list[str],
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m9_oss_fingerprints
                    (fp_id, upstream_repo_url, repo_name, signature_tokens_json, key_paths_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(fp_id) DO UPDATE SET
                    upstream_repo_url = excluded.upstream_repo_url,
                    repo_name = excluded.repo_name,
                    signature_tokens_json = excluded.signature_tokens_json,
                    key_paths_json = excluded.key_paths_json,
                    updated_at = excluded.updated_at
                """,
                (
                    fp_id,
                    upstream_repo_url,
                    repo_name,
                    json.dumps(signature_tokens, ensure_ascii=False),
                    json.dumps(key_paths, ensure_ascii=False),
                    now,
                ),
            )
        return {
            "fp_id": fp_id,
            "upstream_repo_url": upstream_repo_url,
            "repo_name": repo_name,
            "signature_tokens": signature_tokens,
            "key_paths": key_paths,
            "updated_at": now,
        }

    def list_oss_fingerprints(self) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            rows = conn.execute("SELECT * FROM m9_oss_fingerprints ORDER BY repo_name ASC").fetchall()
        return [
            {
                "fp_id": str(r["fp_id"]),
                "upstream_repo_url": str(r["upstream_repo_url"]),
                "repo_name": str(r["repo_name"]),
                "signature_tokens": list(json.loads(str(r["signature_tokens_json"]))),
                "key_paths": list(json.loads(str(r["key_paths_json"]))),
                "updated_at": str(r["updated_at"]),
            }
            for r in rows
        ]

    def fetch_all_chunks(self) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            rows = conn.execute(
                """
                SELECT c.chunk_id, c.doc_id, c.chunk_text, c.skeleton_tokens_json, c.embedding_json,
                       d.asset_type, d.job_slug, d.title, d.tags_json, d.source_ref, d.tech_stack_json
                FROM m9_kb_chunks c
                JOIN m9_kb_documents d ON d.doc_id = c.doc_id
                WHERE d.status != 'ARCHIVED'
                """
            ).fetchall()
        return [
            {
                "chunk_id": str(r["chunk_id"]),
                "doc_id": str(r["doc_id"]),
                "chunk_text": str(r["chunk_text"]),
                "tokens": list(json.loads(str(r["skeleton_tokens_json"]))),
                "embedding": json.loads(str(r["embedding_json"])) if r["embedding_json"] else None,
                "asset_type": str(r["asset_type"]),
                "job_slug": str(r["job_slug"]) if r["job_slug"] else None,
                "title": str(r["title"]),
                "tags": list(json.loads(str(r["tags_json"]))),
                "tech_stack": list(json.loads(str(r["tech_stack_json"]))),
                "source_ref": str(r["source_ref"] or ""),
            }
            for r in rows
        ]

    def fetch_all_slices(self) -> list[dict[str, Any]]:
        with self.kernel.connect() as conn:
            rows = conn.execute(
                """
                SELECT s.slice_id, s.doc_id, s.project_summary, s.tech_stack_json, s.skeleton_signature,
                       d.title, d.asset_type
                FROM m9_project_slices s
                JOIN m9_kb_documents d ON d.doc_id = s.doc_id
                """
            ).fetchall()
        return [
            {
                "slice_id": str(r["slice_id"]),
                "doc_id": str(r["doc_id"]),
                "title": str(r["title"]),
                "asset_type": str(r["asset_type"]),
                "project_summary": str(r["project_summary"]),
                "tech_stack": list(json.loads(str(r["tech_stack_json"]))),
                "skeleton_signature": str(r["skeleton_signature"]),
            }
            for r in rows
        ]

    @staticmethod
    def _row_to_doc(row: Any) -> dict[str, Any]:
        return {
            "doc_id": str(row["doc_id"]),
            "asset_type": str(row["asset_type"]),
            "job_slug": str(row["job_slug"]) if row["job_slug"] else None,
            "title": str(row["title"]),
            "content_text": str(row["content_text"]),
            "tags": list(json.loads(str(row["tags_json"]))),
            "tech_stack": list(json.loads(str(row["tech_stack_json"]))),
            "source_ref": str(row["source_ref"] or ""),
            "version": int(row["version"]),
            "status": str(row["status"]),
            "created_at": str(row["created_at"]),
        }
