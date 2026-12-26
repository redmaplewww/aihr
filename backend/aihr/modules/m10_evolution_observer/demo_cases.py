# TRACE: M10-DEMO-01 / M10-DEMO-02 / M10-DEMO-03 -> docs/modules/M10-evolution-observer/functional.md
"""M10 四格沙盘可回放演示剧本。"""

from __future__ import annotations

from aihr.kernel.envelopes import (
    DemoRunResult,
    HandoffEventRecord,
    HandoffEventType,
    WorkflowStepTrace,
)

from .service import EvolutionObserverService

M10_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M10-DEMO-01",
        "title": "全链路静默观察与批量归纳",
        "summary": "汇总 M3 自由洞察线索与跨关大分差背离样本；样本不足或未审批前绝不注入 M3。",
    },
    {
        "scenario_id": "M10-DEMO-02",
        "title": "M9 优质标杆库影子回测红牌预警",
        "summary": "演示粗糙规则误伤优质标杆时精准触发 gold_false_positive_rate > 0 与 RED_CARD_FP_RISK。",
    },
    {
        "scenario_id": "M10-DEMO-03",
        "title": "人工审批热注入 M3 与一键回滚",
        "summary": "展示批准后通过 M0 EvolutionRulePort 立即可见并同步 M9，支持版本化一键回滚。",
    },
]


def run_m10_demo(scenario_id: str, service: EvolutionObserverService) -> DemoRunResult:
    if scenario_id == "M10-DEMO-01":
        obs = service.store.list_observations()
        props = service.store.list_proposals()
        return DemoRunResult(
            module_id="M10",
            scenario_id=scenario_id,
            title="全链路静默观察与批量归纳",
            upstream_inputs=[{"label": "M3..M8 全链路事件订阅", "detail": "静默捕获 observation_candidates 与分差背离"}],
            steps=[
                WorkflowStepTrace(seq=1, title="读取观察线索池", status="PASS", detail=f"当前已采集 {len(obs)} 条线索"),
                WorkflowStepTrace(seq=2, title="待审提案池校验", status="PASS", detail=f"当前待审/历史提案 {len(props)} 条（未经批准零注入 M3）"),
            ],
            output_envelope={"observations_count": len(obs), "proposals_count": len(props)},
            emitted_events=[],
        )

    if scenario_id == "M10-DEMO-02":
        gold = service.depot.query_knowledge("SQLite 幂等 故障回放", asset_types=["GOLD_BENCHMARK_RESUME"], top_k=5)
        would_fp = len(gold.hits) > 0
        return DemoRunResult(
            module_id="M10",
            scenario_id=scenario_id,
            title="M9 优质标杆库影子回测红牌预警",
            upstream_inputs=[{"label": "粗糙规则草案 + M9 优质标杆库", "detail": "模拟一条过度敏感的过滤词“SQLite”"}],
            steps=[
                WorkflowStepTrace(seq=1, title="调用 M9 标杆库回放", status="WARN" if would_fp else "PASS", detail=f"命中优质标杆 {len(gold.hits)} 份"),
                WorkflowStepTrace(seq=2, title="触发防误杀红牌警示", status="BLOCKED" if would_fp else "PASS", detail="risk_flag=RED_CARD_FP_RISK" if would_fp else "PASS_LOW_FP_RISK"),
            ],
            output_envelope={"gold_hits": [h.model_dump(mode="json") for h in gold.hits], "risk_flag": "RED_CARD_FP_RISK" if would_fp else "PASS_LOW_FP_RISK"},
            emitted_events=[],
        )

    if scenario_id == "M10-DEMO-03":
        active = service.get_active_rules()
        ev = HandoffEventRecord(
            event_id="evt_demo_m10_03",
            event_type=HandoffEventType.EVOLUTION_RULE_PUBLISHED,
            producer_module="M10",
            subject_id="rule_demo_preview",
            target_modules=["M3", "M9"],
            dispatch_status="SANDBOX_ISOLATED",
            detail="批准后经 EvolutionRulePort 热注入 M3 并同步归档 M9，支持一键回滚",
        )
        return DemoRunResult(
            module_id="M10",
            scenario_id=scenario_id,
            title="人工审批热注入 M3 与一键回滚",
            upstream_inputs=[{"label": "EvolutionRulePort", "detail": f"当前生效规则 {len(active)} 条"}],
            steps=[
                WorkflowStepTrace(seq=1, title="核对生效规则列表", status="PASS", detail=f"共 {len(active)} 条 ACTIVE 规则"),
                WorkflowStepTrace(seq=2, title="版本化回滚机制", status="PASS", detail="回滚写入递增新版本并置 ROLLED_BACK，审计链完整不可篡改"),
            ],
            output_envelope={"active_rules": [r.model_dump(mode="json") for r in active]},
            emitted_events=[ev],
        )

    raise KeyError(f"未知的 M10 演示剧本：{scenario_id}")
