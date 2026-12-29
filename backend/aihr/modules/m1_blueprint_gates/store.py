# TRACE: M1-FN-01 / M1-FN-02 / M1-DES-02 / M1-IMPL-02 -> docs/modules/M1-blueprint-gates/functional.md
"""M1 专属私有表（m1_blueprints）持久化与 M0 EnvelopeDepot/HandoffBus 双写同步。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.envelopes import BlueprintSnapshot, InterviewFocusPolicy, RubricDimension, utc_now_iso
from aihr.kernel.handoff import HandoffBus

from .builtin_ai_agent import build_default_ai_agent_blueprint

_M1_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS m1_blueprints (
            slug TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            payload_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """,
    ),
]


class BlueprintValidationError(ValueError):
    """岗位标准校验失败（权重和 ≠ 1.0、单维 > 25%、维度为空等），映射 HTTP 422。"""


class BlueprintUpsertRequest(BaseModel):
    slug: str | None = None
    title: str
    department: str = "研发中心"
    summary: str = ""
    rubric_dimensions: list[RubricDimension] = Field(default_factory=list)
    tech_release_catalog: dict[str, str] = Field(default_factory=dict)
    template_skeletons: list[str] = Field(default_factory=list)
    hard_requirements: list[str] = Field(default_factory=list)
    thresholds: dict[str, float] = Field(
        default_factory=lambda: {
            "pass_cap": 65.0,
            "gray_auth": 60.0,
            "exam_pass": 60.0,
            "max_dim_weight": 0.25,
        }
    )
    outbound_mode: Literal["APPROVAL_GATE", "FULL_AUTO"] = "APPROVAL_GATE"
    exam_cartridge_id: str = "ai-agent-project-challenge-v2"
    exam_duration_minutes: int = 45
    interview_playbook_id: str = "ai-agent-holistic-freeflow-v2"
    interview_focus_policy: InterviewFocusPolicy = Field(default_factory=InterviewFocusPolicy)


class BlueprintStore:
    """管理岗位标准版本化存储并双写至 M0 交接仓与事件总线。"""

    def __init__(self, kernel: SQLiteKernel, depot: EnvelopeDepot, handoff_bus: HandoffBus) -> None:
        self.kernel = kernel
        self.depot = depot
        self.handoff_bus = handoff_bus
        self.kernel.apply_module_migrations("M1", _M1_MIGRATIONS)

    def ensure_builtins(self) -> BlueprintSnapshot:
        existing = self.get_snapshot("ai-agent-engineer")
        if existing is not None:
            # 幂等确保交接仓中存在最新版本
            self.depot.publish_blueprint(existing)
            return existing
        default_bp = build_default_ai_agent_blueprint()
        self._save_row(default_bp)
        self.depot.publish_blueprint(default_bp)
        return default_bp

    def _save_row(self, snapshot: BlueprintSnapshot) -> None:
        with self.kernel.connect() as conn:
            conn.execute(
                """
                INSERT INTO m1_blueprints (slug, version, payload_json, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    version = excluded.version,
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (snapshot.slug, snapshot.version, snapshot.model_dump_json(), utc_now_iso()),
            )

    def list_snapshots(self) -> list[BlueprintSnapshot]:
        with self.kernel.connect() as conn:
            rows = conn.execute("SELECT payload_json FROM m1_blueprints ORDER BY slug ASC").fetchall()
        return [BlueprintSnapshot.model_validate_json(str(r["payload_json"])) for r in rows]

    def get_snapshot(self, slug: str) -> BlueprintSnapshot | None:
        with self.kernel.connect() as conn:
            row = conn.execute("SELECT payload_json FROM m1_blueprints WHERE slug = ?", (slug,)).fetchone()
        if row is None:
            return None
        return BlueprintSnapshot.model_validate_json(str(row["payload_json"]))

    @staticmethod
    def _validate_request(slug: str, payload: BlueprintUpsertRequest) -> None:
        if not slug.strip():
            raise BlueprintValidationError("岗位标识 slug 不能为空")
        if not payload.title.strip():
            raise BlueprintValidationError("岗位名称不能为空")
        if not payload.rubric_dimensions:
            raise BlueprintValidationError("评分维度列表不能为空")
        max_cap = float(payload.thresholds.get("max_dim_weight", 0.25))
        if max_cap > 0.25 + 1e-9 or max_cap <= 0:
            raise BlueprintValidationError("单维度权重上限 max_dim_weight 必须在 (0, 0.25] 范围内")
        total = sum(d.weight for d in payload.rubric_dimensions)
        if abs(total - 1.0) > 0.01:
            raise BlueprintValidationError(f"所有评分维度权重之和必须等于 1.0（当前为 {total:.3f}）")
        for dim in payload.rubric_dimensions:
            if dim.weight > max_cap + 1e-9:
                raise BlueprintValidationError(
                    f"维度「{dim.title}」权重 {dim.weight:.2f} 超过防单点失衡上限 {max_cap:.2f}"
                )
        if payload.exam_duration_minutes <= 0 or payload.exam_duration_minutes > 120:
            raise BlueprintValidationError("笔试时长必须在 1～120 分钟内")

    def upsert_blueprint(self, payload: BlueprintUpsertRequest, *, slug_override: str | None = None, emit_event: bool = True) -> BlueprintSnapshot:
        slug = (slug_override or payload.slug or "").strip().lower()
        self._validate_request(slug, payload)
        current = self.get_snapshot(slug)
        next_version = (current.version + 1) if current is not None else 1
        snapshot = BlueprintSnapshot(
            slug=slug,
            title=payload.title.strip(),
            department=payload.department.strip() or "研发中心",
            summary=payload.summary.strip(),
            rubric_dimensions=payload.rubric_dimensions,
            tech_release_catalog=payload.tech_release_catalog,
            template_skeletons=payload.template_skeletons,
            hard_requirements=payload.hard_requirements,
            thresholds=payload.thresholds,
            outbound_mode=payload.outbound_mode,
            exam_cartridge_id=payload.exam_cartridge_id,
            exam_duration_minutes=payload.exam_duration_minutes,
            interview_playbook_id=payload.interview_playbook_id,
            interview_focus_policy=payload.interview_focus_policy,
            version=next_version,
        )
        self._save_row(snapshot)
        self.depot.publish_blueprint(snapshot)
        if emit_event:
            self.handoff_bus.emit(
                "blueprint.published",
                "M1",
                snapshot.slug,
                f"发布岗位「{snapshot.title}」标准 v{snapshot.version}（单维上限 ≤25%，笔试 {snapshot.exam_duration_minutes} 分钟）",
            )
        return snapshot
