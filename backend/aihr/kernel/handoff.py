# TRACE: M0-FN-04 / M0-DES-04 / M0-IMPL-04 / M0-DEMO-03 / M0-DEMO-04 -> docs/modules/M0-kernel-studio/functional.md
"""双模阶段交接事件总线（HandoffBus）：支持正式级联推进与未挂载下游优雅停靠。"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import Callable

from .db_core import SQLiteKernel
from .envelopes import HandoffEventRecord, HandoffEventType, utc_now_iso


@dataclass(frozen=True)
class HandoffEvent:
    event_id: str
    event_type: HandoffEventType
    producer_module: str
    subject_id: str
    payload_summary: str = ""
    cascade: bool = True


HandoffHandler = Callable[[HandoffEvent], None]

DEFAULT_EVENT_TARGETS: dict[HandoffEventType, list[str]] = {
    HandoffEventType.BLUEPRINT_PUBLISHED: ["M2", "M3", "M4", "M5", "M6", "M7"],
    HandoffEventType.RESUME_PARSED: ["M3", "M9"],
    HandoffEventType.KNOWLEDGE_INDEXED: ["M3", "M10"],
    HandoffEventType.FORENSICS_COMPLETED: ["M4", "M10"],
    HandoffEventType.SCORING_ROUTED: ["M5", "M10"],
    HandoffEventType.INVITATION_UPDATED: ["M6", "M7", "M10"],
    HandoffEventType.EXAM_GRADED: ["M5", "M8", "M10"],
    HandoffEventType.INTERVIEW_COMPLETED: ["M8", "M10"],
    HandoffEventType.DOSSIER_SYNTHESIZED: ["M9", "M10"],
    HandoffEventType.EVOLUTION_RULE_PUBLISHED: ["M3", "M9"],
}


class HandoffBus:
    """统一路由跨模块交接事件并持久化到 m0_handoff_events 供总控台透视。"""

    def __init__(
        self,
        kernel: SQLiteKernel,
        declared_targets: dict[HandoffEventType, list[str]] | None = None,
    ) -> None:
        self.kernel = kernel
        self.declared_targets = dict(declared_targets or DEFAULT_EVENT_TARGETS)
        self._subscribers: dict[HandoffEventType, list[tuple[str, HandoffHandler]]] = {}

    def subscribe(
        self,
        event_type: HandoffEventType | str,
        consumer_module: str,
        handler: HandoffHandler,
    ) -> None:
        et = HandoffEventType(event_type)
        bucket = self._subscribers.setdefault(et, [])
        bucket.append((consumer_module, handler))

    def emit(
        self,
        event_type: HandoffEventType | str,
        producer_module: str,
        subject_id: str,
        payload_summary: str = "",
        *,
        cascade: bool = True,
    ) -> HandoffEventRecord:
        et = HandoffEventType(event_type)
        event_id = f"evt_{uuid.uuid4().hex[:12]}"
        created_at = utc_now_iso()
        declared = list(self.declared_targets.get(et, []))
        subs = list(self._subscribers.get(et, []))

        if not cascade:
            status = "SANDBOX_ISOLATED"
            targets = [m for m, _ in subs] or declared
            detail = payload_summary or "单模块沙盘隔离回放，未触发外部下游级联"
        elif not subs:
            status = "AWAITING_DOWNSTREAM_MODULE"
            targets = declared
            detail = (
                f"{payload_summary + '；' if payload_summary else ''}"
                f"交接物已封存入仓，待下游模块 {', '.join(declared) or '（无）'} 挂载后消费"
            )
        else:
            event = HandoffEvent(
                event_id=event_id,
                event_type=et,
                producer_module=producer_module,
                subject_id=subject_id,
                payload_summary=payload_summary,
                cascade=cascade,
            )
            triggered: list[str] = []
            try:
                for consumer_mod, handler in subs:
                    handler(event)
                    triggered.append(consumer_mod)
            except Exception as exc:
                self._persist_event(
                    event_id=event_id,
                    event_type=et,
                    producer_module=producer_module,
                    subject_id=subject_id,
                    targets=triggered or declared,
                    dispatch_status="HALTED_ON_ERROR",
                    detail=f"下游级联中断：{exc}",
                    created_at=created_at,
                )
                raise
            status = "CASCADED"
            targets = triggered
            detail = payload_summary or f"已自动级联通知 {', '.join(triggered)}"

        return self._persist_event(
            event_id=event_id,
            event_type=et,
            producer_module=producer_module,
            subject_id=subject_id,
            targets=targets,
            dispatch_status=status,
            detail=detail,
            created_at=created_at,
        )

    def _persist_event(
        self,
        *,
        event_id: str,
        event_type: HandoffEventType,
        producer_module: str,
        subject_id: str,
        targets: list[str],
        dispatch_status: str,
        detail: str,
        created_at: str,
    ) -> HandoffEventRecord:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m0_handoff_events
                    (event_id, event_type, producer_module, subject_id, target_modules_json, dispatch_status, detail, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    event_type.value,
                    producer_module,
                    subject_id,
                    json.dumps(targets, ensure_ascii=False),
                    dispatch_status,
                    detail,
                    created_at,
                ),
            )
        return HandoffEventRecord(
            event_id=event_id,
            event_type=event_type,
            producer_module=producer_module,
            subject_id=subject_id,
            target_modules=targets,
            dispatch_status=dispatch_status,
            detail=detail,
            created_at=created_at,
        )

    def list_events(self, subject_id: str | None = None, limit: int = 50) -> list[HandoffEventRecord]:
        with self.kernel.connect() as conn:
            if subject_id:
                rows = conn.execute(
                    """
                    SELECT * FROM m0_handoff_events
                    WHERE subject_id=? ORDER BY created_at DESC LIMIT ?
                    """,
                    (subject_id, int(limit)),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM m0_handoff_events ORDER BY created_at DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
        return [
            HandoffEventRecord(
                event_id=str(r["event_id"]),
                event_type=HandoffEventType(str(r["event_type"])),
                producer_module=str(r["producer_module"]),
                subject_id=str(r["subject_id"]),
                target_modules=list(json.loads(str(r["target_modules_json"]))),
                dispatch_status=str(r["dispatch_status"]),
                detail=str(r["detail"] or ""),
                created_at=str(r["created_at"]),
            )
            for r in rows
        ]
