# TRACE: M2-FN-01 / M2-FN-02 / M2-FN-03 / M2-FN-04 / M2-IMPL-01 / M2-IMPL-04 -> docs/modules/M2-ingestion-redaction/functional.md
"""M2 简历收集、质量隔离、防作弊扫描与双态脱敏主服务。"""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import HandoffEventRecord, HandoffEventType, ParsedResumeEnvelope
from aihr.kernel.handoff import HandoffBus

from .adapters import unpack_safe_zip
from .parser import parse_and_scan_bytes
from .redactor import build_dual_views_and_verify_email
from .store import ParsedResumeStore


class IngestionService:
    def __init__(self, kernel: SQLiteKernel, depot: EnvelopeDepot, handoff_bus: HandoffBus) -> None:
        self.kernel = kernel
        self.depot = depot
        self.handoff_bus = handoff_bus
        self.store = ParsedResumeStore(kernel)

    def ingest_single(
        self,
        job_slug: str,
        filename: str,
        raw_bytes: bytes,
        *,
        channel: str = "manual_import",
        submitted_email: str | None = None,
        submitted_name: str | None = None,
        candidate_id_override: str | None = None,
        emit_event: bool = True,
    ) -> tuple[ParsedResumeEnvelope, bool, HandoffEventRecord | None]:
        """处理单份简历；返回 (信封, 是否幂等命中已有记录, 触发的交接事件)。"""
        # 前置硬握手：必须先有 M1 岗位标尺（未发布直接抛 HTTP 409）
        blueprint = self.depot.require_blueprint(job_slug)
        sha = hashlib.sha256(raw_bytes).hexdigest()

        existing = self.store.find_by_sha(job_slug, sha)
        if existing is not None:
            return existing, True, None

        cid = candidate_id_override or f"cand_{uuid.uuid4().hex[:10]}"
        raw = parse_and_scan_bytes(filename, raw_bytes)
        vault, blind = build_dual_views_and_verify_email(
            cid,
            raw,
            submitted_email=submitted_email,
            submitted_name=submitted_name,
        )
        env = ParsedResumeEnvelope(
            candidate_id=cid,
            job_slug=blueprint.slug,
            blueprint_version=blueprint.version,
            source_sha256=sha,
            source_filename=filename,
            channel=channel,
            parse_status="OK" if raw.parse_status == "OK" else "QUARANTINE_RETRY",
            quarantine_reason=raw.quarantine_reason,
            tampering_signals=raw.hidden_segments,
            identity_vault=vault,
            blind_eval_view=blind,
        )
        self.store.save(env)
        self.depot.publish_envelope(
            "ParsedResumeEnvelope",
            cid,
            env.parse_status,
            "M2",
            env,
        )

        ev: HandoffEventRecord | None = None
        # 硬红线：仅 parse_status == OK 的脱敏简历才允许触发下游 M3 与 M9
        if emit_event and env.parse_status == "OK":
            ev = self.handoff_bus.emit(
                HandoffEventType.RESUME_PARSED,
                "M2",
                cid,
                f"简历「{filename}」脱敏通过（防作弊信号 {len(env.tampering_signals)} 条），并行移交 M3 与 M9",
            )
        return env, False, ev

    def ingest_upload(
        self,
        job_slug: str,
        filename: str,
        raw_bytes: bytes,
        *,
        channel: str = "manual_import",
        submitted_email: str | None = None,
        submitted_name: str | None = None,
        emit_event: bool = True,
    ) -> dict[str, Any]:
        # 先校验 M1 岗位标尺存在
        self.depot.require_blueprint(job_slug)
        items: list[tuple[str, bytes]]
        if filename.lower().endswith(".zip"):
            items = unpack_safe_zip(raw_bytes)
        else:
            items = [(filename, raw_bytes)]

        accepted: list[dict[str, Any]] = []
        deduplicated: list[dict[str, Any]] = []
        quarantined: list[dict[str, Any]] = []

        for member_name, member_bytes in items:
            env, was_dup, ev = self.ingest_single(
                job_slug,
                member_name,
                member_bytes,
                channel=channel,
                submitted_email=submitted_email if len(items) == 1 else None,
                submitted_name=submitted_name if len(items) == 1 else None,
                emit_event=emit_event,
            )
            item_info = {
                "candidate_id": env.candidate_id,
                "source_filename": env.source_filename,
                "parse_status": env.parse_status,
                "quarantine_reason": env.quarantine_reason,
                "tampering_count": len(env.tampering_signals),
                "email_verified": env.identity_vault.email_verified,
                "deduplicated": was_dup,
                "event_id": ev.event_id if ev else None,
                "envelope": env.model_dump(mode="json"),
            }
            if was_dup:
                deduplicated.append(item_info)
            elif env.parse_status == "OK":
                accepted.append(item_info)
            else:
                quarantined.append(item_info)

        return {
            "job_slug": job_slug,
            "total_files": len(items),
            "accepted_count": len(accepted),
            "deduplicated_count": len(deduplicated),
            "quarantined_count": len(quarantined),
            "items": accepted + deduplicated + quarantined,
        }
