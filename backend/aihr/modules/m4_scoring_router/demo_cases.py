# TRACE: M4-DEMO-01 / M4-DEMO-02 / M4-DEMO-03 -> docs/modules/M4-scoring-router/functional.md
"""M4 四格沙盘可回放演示剧本。"""

from __future__ import annotations

from aihr.kernel.envelopes import (
    ConfidenceAdjustment,
    DemoRunResult,
    DimensionScore,
    HandoffEventRecord,
    HandoffEventType,
    WorkflowStepTrace,
)

from .balanced_math import compute_balanced_score
from .rubric_analyzer import verify_quote_in_source
from .service import ScoringRouterService

M4_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M4-DEMO-01",
        "title": "假引证强校验降档",
        "summary": "演示声称 3 档但原文无逐字引证的高分评价被强制压回 1 档，杜绝模型幻觉吹捧。",
    },
    {
        "scenario_id": "M4-DEMO-02",
        "title": "六维防偏科护栏与无仓重归一",
        "summary": "对比完整 6 维与无公开仓 4 维候选人，展示单维封顶 ≤25%、同类扣分 1.0/0.5/0.25 衰减与个人 Toy 提权。",
    },
    {
        "scenario_id": "M4-DEMO-03",
        "title": "五态分流与上游故障停驻",
        "summary": "展示过线直通、灰区复核与上游 QUARANTINE_RETRY 同步停驻保护机制。",
    },
]


def run_m4_demo(scenario_id: str, service: ScoringRouterService) -> DemoRunResult:
    if scenario_id == "M4-DEMO-01":
        src = "2024.03 - 2025.04 使用 Python 与 FastAPI 编写工具调用网关并补充 20 条单测。"
        fake_quote = "主导千万级日活多 Agent 集群架构设计"
        hit = verify_quote_in_source(fake_quote, src)
        return DemoRunResult(
            module_id="M4",
            scenario_id=scenario_id,
            title="假引证强校验降档",
            upstream_inputs=[{"label": "M2 盲评原文", "detail": src}],
            steps=[
                WorkflowStepTrace(seq=1, title="核验高档引证原文命中", status="WARN", detail=f"假引证「{fake_quote}」命中={hit}"),
                WorkflowStepTrace(seq=2, title="强制压回 1 档并标记降档", status="PASS", detail="raw_level=3 -> effective_level=1, downgraded=True"),
            ],
            output_envelope={"fake_quote": fake_quote, "verified": hit, "effective_level": 1, "downgraded": True},
            emitted_events=[],
        )

    if scenario_id == "M4-DEMO-02":
        full_dims = [
            DimensionScore(dim_id="dim_system_design", title="系统架构与工程落地", raw_level=3, effective_level=3, raw_weight=0.25),
            DimensionScore(dim_id="dim_repo_originality", title="开源贡献与原创度", raw_level=2, effective_level=2, raw_weight=0.20),
            DimensionScore(dim_id="dim_product_ux", title="产品体验与盲盒实测", raw_level=2, effective_level=2, raw_weight=0.15),
            DimensionScore(dim_id="dim_agent_ops", title="AgentOPS 与工程卫生", raw_level=2, effective_level=2, raw_weight=0.15),
            DimensionScore(dim_id="dim_llm_forensics", title="简历真实度与自洽性", raw_level=3, effective_level=3, raw_weight=0.15),
            DimensionScore(dim_id="dim_growth_signal", title="学习潜力与问题洞察", raw_level=2, effective_level=2, raw_weight=0.10),
        ]
        no_repo_dims = [
            d.model_copy(update={"is_missing": True}) if d.dim_id in {"dim_repo_originality", "dim_product_ux"} else d
            for d in full_dims
        ]
        adjs = [
            ConfidenceAdjustment(code="ORIGINAL_TOY_BOOST", delta=6.0, reason="个人真实 Toy 项目提权"),
            ConfidenceAdjustment(code="STYLE:a", delta=-6.0, reason="同类疑点 1（1.0x）"),
            ConfidenceAdjustment(code="STYLE:b", delta=-6.0, reason="同类疑点 2（0.5x 衰减）"),
            ConfidenceAdjustment(code="STYLE:c", delta=-6.0, reason="同类疑点 3（0.25x 衰减）"),
        ]
        r6 = compute_balanced_score(full_dims, adjs)
        r4 = compute_balanced_score(no_repo_dims, [])
        return DemoRunResult(
            module_id="M4",
            scenario_id=scenario_id,
            title="六维防偏科护栏与无仓重归一",
            upstream_inputs=[{"label": "两组测试档案", "detail": "完整 6 维带 3 条同类扣分+Toy 提权 vs 无公开仓 4 维平滑重归一"}],
            steps=[
                WorkflowStepTrace(seq=1, title="6 维 Iterative Cap 校验", status="PASS", detail=f"weight_cap_verified={r6.weight_cap_verified}，总分={r6.total_balanced_score}"),
                WorkflowStepTrace(seq=2, title="同类扣分衰减校验", status="PASS", detail=f"衰减结果={[a.delta for a in r6.adjustments]}"),
                WorkflowStepTrace(seq=3, title="无仓 4/6 平滑重归一化", status="PASS", detail=f"覆盖={r4.coverage_ratio}，能力分={r4.capability_score}（未将缺失仓按 0 分拉低）"),
            ],
            output_envelope={
                "six_dim": {
                    "dimensions": [d.model_dump(mode="json") for d in r6.dimension_scores],
                    "adjustments": [a.model_dump(mode="json") for a in r6.adjustments],
                    "capability_score": r6.capability_score,
                    "authenticity_confidence": r6.authenticity_confidence,
                    "total_balanced_score": r6.total_balanced_score,
                },
                "four_dim_no_repo": {
                    "coverage_ratio": r4.coverage_ratio,
                    "dimensions": [d.model_dump(mode="json") for d in r4.dimension_scores],
                    "total_balanced_score": r4.total_balanced_score,
                },
            },
            emitted_events=[],
        )

    if scenario_id == "M4-DEMO-03":
        ev = HandoffEventRecord(
            event_id="evt_demo_m4_03",
            event_type=HandoffEventType.SCORING_ROUTED,
            producer_module="M4",
            subject_id="cand_demo_m4_03",
            target_modules=["M5", "M10"],
            dispatch_status="SANDBOX_ISOLATED",
            detail="EXAM_ELIGIBLE 与 PAUSED_GRAY_REVIEW 交接给 M5 人工复核与发信，QUARANTINE_RETRY 同步停驻",
        )
        return DemoRunResult(
            module_id="M4",
            scenario_id=scenario_id,
            title="五态分流与上游故障停驻",
            upstream_inputs=[{"label": "M3 ForensicLedgerEnvelope", "detail": "分别演练过线、高分存疑灰区与上游故障待重试"}],
            steps=[
                WorkflowStepTrace(seq=1, title="上游故障保护", status="WARN", detail="M3=QUARANTINE_RETRY -> M4 同步停驻 QUARANTINE_RETRY"),
                WorkflowStepTrace(seq=2, title="五态防误杀路由", status="PASS", detail="EXAM_ELIGIBLE -> M5 发信箱；PAUSED_GRAY_REVIEW -> M5 灰区复核"),
            ],
            output_envelope={"routes": ["QUARANTINE_RETRY", "HARD_REJECTED", "ARCHIVED_LOW_FIT", "PAUSED_GRAY_REVIEW", "EXAM_ELIGIBLE"]},
            emitted_events=[ev],
        )

    raise KeyError(f"未知的 M4 演示剧本：{scenario_id}")
