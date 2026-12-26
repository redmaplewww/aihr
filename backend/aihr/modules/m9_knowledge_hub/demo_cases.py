# TRACE: M9-DEMO-01 / M9-DEMO-02 / M9-DEMO-03 -> docs/modules/M9-knowledge-hub/functional.md
"""M9 四格沙盘可回放演示剧本。"""

from __future__ import annotations

from aihr.kernel.envelopes import (
    DemoRunResult,
    HandoffEventRecord,
    HandoffEventType,
    KnowledgeAssetType,
    WorkflowStepTrace,
)

from .indexer import PIIViolationError, assert_deidentified_text
from .service import KnowledgeHubService

M9_DEMO_CATALOG: list[dict[str, str]] = [
    {
        "scenario_id": "M9-DEMO-01",
        "title": "六类资产入库与明文隐私拒收",
        "summary": "检查预置种子资产与开源指纹，并演示未脱敏手机号入库必被 HTTP 422 拦回。",
    },
    {
        "scenario_id": "M9-DEMO-02",
        "title": "换壳模板与开源指纹混合召回",
        "summary": "经 M0 KnowledgeBasePort 检索疑似 MetaGPT / LangChain+FAISS 项目，返回候选与上游链接。",
    },
    {
        "scenario_id": "M9-DEMO-03",
        "title": "标杆档案晋升与知识库索引同步",
        "summary": "展示优质标杆样本如何沉淀并供 M3 语义对比与 M10 影子回测防误杀调用。",
    },
]


def run_m9_demo(scenario_id: str, service: KnowledgeHubService) -> DemoRunResult:
    service.ensure_seeds()
    if scenario_id == "M9-DEMO-01":
        docs = service.store.list_documents()
        blocked_msg = ""
        try:
            assert_deidentified_text("候选人手机 13800138000，测试拦截")
        except PIIViolationError as exc:
            blocked_msg = str(exc)
        return DemoRunResult(
            module_id="M9",
            scenario_id=scenario_id,
            title="六类资产入库与明文隐私拒收",
            upstream_inputs=[{"label": "默认种子与入库表单", "detail": "含技术栈节点、模板库、开源指纹、标杆样本与自由情报"}],
            steps=[
                WorkflowStepTrace(seq=1, title="核对已入库资产", status="PASS", detail=f"当前共 {len(docs)} 份脱敏文档、{len(service.store.list_oss_fingerprints())} 条开源库指纹"),
                WorkflowStepTrace(seq=2, title="明文 PII 强拦截校验", status="BLOCKED", detail=blocked_msg),
            ],
            output_envelope={"asset_count": len(docs), "pii_blocked": blocked_msg},
            emitted_events=[],
        )

    if scenario_id == "M9-DEMO-02":
        res = service.depot.query_knowledge(
            "基于 MetaGPT 多 Agent Planner Coder Reviewer 自动写代码并结合 LangChain FAISS 聊天",
            top_k=4,
        )
        return DemoRunResult(
            module_id="M9",
            scenario_id=scenario_id,
            title="换壳模板与开源指纹混合召回",
            upstream_inputs=[{"label": "M3 经 M0 KnowledgeBasePort 发起查询", "detail": "仅召回 Top-K 候选，绝不机械定罪"}],
            steps=[
                WorkflowStepTrace(seq=1, title="执行三层混合召回", status="PASS", detail=f"模式={res.retrieval_mode}，召回 {len(res.hits)} 条候选"),
                WorkflowStepTrace(seq=2, title="附加开源上游对照链接", status="PASS", detail=f"命中含上游 URL 的记录：{sum(1 for h in res.hits if h.upstream_repo_url)} 条"),
            ],
            output_envelope=res.model_dump(mode="json"),
            emitted_events=[],
        )

    if scenario_id == "M9-DEMO-03":
        gold = service.store.list_documents(asset_type=KnowledgeAssetType.GOLD_BENCHMARK_RESUME.value)
        ev = HandoffEventRecord(
            event_id="evt_demo_m9_03",
            event_type=HandoffEventType.KNOWLEDGE_INDEXED,
            producer_module="M9",
            subject_id=gold[0]["doc_id"] if gold else "kb_seed_gold_001",
            target_modules=["M3", "M10"],
            dispatch_status="SANDBOX_ISOLATED",
            detail="优质标杆已完成索引，供 M3 标杆对标与 M10 防误杀影子回测使用",
        )
        return DemoRunResult(
            module_id="M9",
            scenario_id=scenario_id,
            title="标杆档案晋升与知识库索引同步",
            upstream_inputs=[{"label": "M8 ExecutiveDossierEnvelope", "detail": "HR 标星确认后晋升，严禁带入实名 PII"}],
            steps=[
                WorkflowStepTrace(seq=1, title="核对优质标杆库", status="PASS", detail=f"当前标杆库共 {len(gold)} 份高质量脱敏参考"),
                WorkflowStepTrace(seq=2, title="生成相似簇聚类概览", status="PASS", detail=f"当前聚合成 {len(service.compute_clusters())} 个项目骨架簇"),
            ],
            output_envelope={"gold_benchmarks": gold[:3], "clusters": service.compute_clusters()[:5]},
            emitted_events=[ev],
        )

    raise KeyError(f"未知的 M9 演示剧本：{scenario_id}")
