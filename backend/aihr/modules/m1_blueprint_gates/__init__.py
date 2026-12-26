# TRACE: M1-FN-01 / M1-FN-02 / M1-FN-03 / M1-IMPL-01 -> docs/modules/M1-blueprint-gates/functional.md
"""M1 模块入口：挂载岗位标准表、发布内置默认蓝图并注册 HardGateEvaluatorPort。"""

from __future__ import annotations

from fastapi import FastAPI

from aihr.kernel.db_core import SQLiteKernel
from aihr.kernel.depot import EnvelopeDepot
from aihr.kernel.handoff import HandoffBus
from aihr.kernel.registry import AIHRModuleDescriptor

from .hard_gates import HardGateRegistry
from .router import build_m1_router
from .store import BlueprintStore


def mount_m1(
    app: FastAPI,
    kernel: SQLiteKernel,
    depot: EnvelopeDepot,
    handoff_bus: HandoffBus,
) -> None:
    store = BlueprintStore(kernel, depot, handoff_bus)
    registry = HardGateRegistry()
    store.ensure_builtins()
    # 注册确定性硬淘汰只读端口供 M4/M6 消费
    depot.register_hard_gate_evaluator(registry.evaluate_all)
    app.state.m1_store = store
    app.state.m1_hard_gates = registry
    app.include_router(build_m1_router(store, registry))


def get_descriptor() -> AIHRModuleDescriptor:
    return AIHRModuleDescriptor(
        module_id="M1",
        title="岗位要求与淘汰红线",
        short_summary="配置六维权重（单项 ≤25%）、18 分钟笔试题包、七层面试切屏阈值与确定性硬淘汰规则。",
        depends_on_modules=["M0"],
        produced_envelope="BlueprintSnapshot",
        emitted_events=["blueprint.published"],
        doc_path="docs/modules/M1-blueprint-gates/functional.md",
        demo_ids=["M1-DEMO-01", "M1-DEMO-02", "M1-DEMO-03"],
        order=2,
        mount=mount_m1,
    )
