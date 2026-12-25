# TRACE: M0-FN-05 / M0-DES-05 / M0-IMPL-05 / M0-DEMO-04 -> docs/modules/M0-kernel-studio/functional.md
"""十一模块注册中心与全链路有向交接拓扑蓝图。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from fastapi import FastAPI

from .db_core import SQLiteKernel
from .depot import EnvelopeDepot
from .handoff import HandoffBus

ModuleMountFn = Callable[[FastAPI, SQLiteKernel, EnvelopeDepot, HandoffBus], None]


@dataclass
class AIHRModuleDescriptor:
    module_id: str
    title: str
    short_summary: str
    depends_on_modules: list[str] = field(default_factory=list)
    upstream_envelopes: list[str] = field(default_factory=list)
    produced_envelope: str = ""
    subscribed_events: list[str] = field(default_factory=list)
    emitted_events: list[str] = field(default_factory=list)
    doc_path: str = ""
    demo_ids: list[str] = field(default_factory=list)
    mounted: bool = False
    order: int = 0
    mount: ModuleMountFn | None = None

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "module_id": self.module_id,
            "title": self.title,
            "short_summary": self.short_summary,
            "depends_on_modules": self.depends_on_modules,
            "upstream_envelopes": self.upstream_envelopes,
            "produced_envelope": self.produced_envelope,
            "subscribed_events": self.subscribed_events,
            "emitted_events": self.emitted_events,
            "doc_path": self.doc_path,
            "demo_ids": self.demo_ids,
            "mounted": self.mounted,
            "order": self.order,
        }


@dataclass(frozen=True)
class HandoffEdgeDescriptor:
    edge_id: str
    from_module: str
    to_module: str
    carrier: str
    channel_type: str
    precondition: str
    summary: str

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "edge_id": self.edge_id,
            "from_module": self.from_module,
            "to_module": self.to_module,
            "carrier": self.carrier,
            "channel_type": self.channel_type,
            "precondition": self.precondition,
            "summary": self.summary,
        }


def build_default_descriptors() -> list[AIHRModuleDescriptor]:
    """按 v2.0 十一模块建议推进顺序构建拓扑元数据（仅 M0 初始已挂载）。"""
    return [
        AIHRModuleDescriptor(
            module_id="M0",
            title="系统底座与流程总控台",
            short_summary="统一保管 10 类冻结交接档案、9 类主干事件路由与 3 个只读内核端口，提供总控台与四格演示框。",
            produced_envelope="EnvelopeDepot / HandoffBus",
            doc_path="docs/modules/M0-kernel-studio/functional.md",
            demo_ids=["M0-DEMO-01", "M0-DEMO-02", "M0-DEMO-03", "M0-DEMO-04"],
            mounted=True,
            order=1,
        ),
        AIHRModuleDescriptor(
            module_id="M1",
            title="岗位要求与淘汰红线",
            short_summary="配置六维权重（单项 ≤25%）、18 分钟笔试题包、七层面试切屏阈值与确定性硬淘汰规则。",
            depends_on_modules=["M0"],
            produced_envelope="BlueprintSnapshot",
            emitted_events=["blueprint.published"],
            doc_path="docs/modules/M1-blueprint-gates/functional.md",
            demo_ids=["M1-DEMO-01", "M1-DEMO-02", "M1-DEMO-03"],
            order=2,
        ),
        AIHRModuleDescriptor(
            module_id="M2",
            title="简历收集与隐私脱敏",
            short_summary="核对岗位后接收投递与 ZIP 批量简历，拦截损坏乱码件与白字作弊，拆出隐私与盲评正文。",
            depends_on_modules=["M0", "M1"],
            upstream_envelopes=["BlueprintSnapshot"],
            produced_envelope="ParsedResumeEnvelope",
            emitted_events=["resume.parsed"],
            doc_path="docs/modules/M2-ingestion-redaction/functional.md",
            demo_ids=["M2-DEMO-01", "M2-DEMO-02", "M2-DEMO-03", "M2-DEMO-04"],
            order=3,
        ),
        AIHRModuleDescriptor(
            module_id="M9",
            title="招聘全景知识库",
            short_summary="统一沉淀脱敏简历、项目切片、优质标杆简历、技术栈、开源指纹与自由情报，提供混合召回。",
            depends_on_modules=["M0", "M2"],
            upstream_envelopes=["ParsedResumeEnvelope", "ExecutiveDossierEnvelope"],
            produced_envelope="KnowledgeSyncEnvelope",
            subscribed_events=["resume.parsed", "dossier.synthesized", "evolution.rule_published"],
            emitted_events=["knowledge.indexed"],
            doc_path="docs/modules/M9-knowledge-hub/functional.md",
            demo_ids=["M9-DEMO-01", "M9-DEMO-02", "M9-DEMO-03"],
            order=4,
        ),
        AIHRModuleDescriptor(
            module_id="M3",
            title="简历深度查假与实测核验",
            short_summary="全量 LLM 必查五项+自由洞察、联动 M9 雷同标杆、个人 Toy 提权/开源 Diff、轻量 AgentOPS 与 Docker 盲盒实测。",
            depends_on_modules=["M0", "M1", "M2", "M9"],
            upstream_envelopes=["BlueprintSnapshot", "ParsedResumeEnvelope", "KnowledgeSyncEnvelope", "EvolutionRuleEnvelope"],
            produced_envelope="ForensicLedgerEnvelope",
            subscribed_events=["resume.parsed"],
            emitted_events=["forensics.completed"],
            doc_path="docs/modules/M3-static-forensics/functional.md",
            demo_ids=["M3-DEMO-01", "M3-DEMO-02", "M3-DEMO-03", "M3-DEMO-04"],
            order=5,
        ),
        AIHRModuleDescriptor(
            module_id="M4",
            title="六维均衡打分与初筛分流",
            short_summary="原文引证强校验降档，六维防失衡（单维 ≤25%、扣分递减、无仓平滑重归一）与五向分流。",
            depends_on_modules=["M0", "M1", "M2", "M3"],
            upstream_envelopes=["BlueprintSnapshot", "ParsedResumeEnvelope", "ForensicLedgerEnvelope"],
            produced_envelope="ScoringRouteEnvelope",
            subscribed_events=["forensics.completed"],
            emitted_events=["scoring.routed"],
            doc_path="docs/modules/M4-scoring-router/functional.md",
            demo_ids=["M4-DEMO-01", "M4-DEMO-02", "M4-DEMO-03"],
            order=6,
        ),
        AIHRModuleDescriptor(
            module_id="M5",
            title="人工复核与考试发信",
            short_summary="承接初筛待复核/过线与笔试及格回流名单，HR 拍板并审核发送考试通知激活专属链接。",
            depends_on_modules=["M0", "M1", "M2", "M4"],
            upstream_envelopes=["BlueprintSnapshot", "ParsedResumeEnvelope", "ScoringRouteEnvelope", "ExamAssessmentEnvelope"],
            produced_envelope="InvitationTokenEnvelope",
            subscribed_events=["scoring.routed", "exam.graded"],
            emitted_events=["invitation.updated"],
            doc_path="docs/modules/M5-outbox-gate/functional.md",
            demo_ids=["M5-DEMO-01", "M5-DEMO-02", "M5-DEMO-03"],
            order=7,
        ),
        AIHRModuleDescriptor(
            module_id="M6",
            title="18 分钟轻量实战笔试",
            short_summary="10 分钟代码修复透明单测 + 8 分钟结合简历短设计（取消 90s Diff 追问），温和基础防作弊。",
            depends_on_modules=["M0", "M1", "M3", "M5"],
            upstream_envelopes=["InvitationTokenEnvelope", "BlueprintSnapshot", "ForensicLedgerEnvelope"],
            produced_envelope="ExamAssessmentEnvelope",
            emitted_events=["exam.graded"],
            doc_path="docs/modules/M6-adversarial-exam/functional.md",
            demo_ids=["M6-DEMO-01", "M6-DEMO-02", "M6-DEMO-03"],
            order=8,
        ),
        AIHRModuleDescriptor(
            module_id="M7",
            title="免摄像头七层 AI 追问面试",
            short_summary="D1..D7 七层四维立体深挖、四源证据对质与禁复制水印/输入法检测/全屏防切屏护栏。",
            depends_on_modules=["M0", "M1", "M3", "M5", "M6", "M9"],
            upstream_envelopes=["InvitationTokenEnvelope", "BlueprintSnapshot", "ForensicLedgerEnvelope", "ExamAssessmentEnvelope"],
            produced_envelope="InterviewAssessmentEnvelope",
            emitted_events=["interview.completed"],
            doc_path="docs/modules/M7-redblue-interview/functional.md",
            demo_ids=["M7-DEMO-01", "M7-DEMO-02", "M7-DEMO-03"],
            order=9,
        ),
        AIHRModuleDescriptor(
            module_id="M8",
            title="终审报告与招聘漏斗",
            short_summary="只读汇总全流程记录（含盲盒产品体验分、开源 Diff、防作弊分级），生成终审对比报告与漏斗。",
            depends_on_modules=["M0", "M1", "M2", "M3", "M4", "M5", "M6", "M7"],
            upstream_envelopes=["BlueprintSnapshot", "ParsedResumeEnvelope", "ForensicLedgerEnvelope", "ScoringRouteEnvelope", "InvitationTokenEnvelope", "ExamAssessmentEnvelope", "InterviewAssessmentEnvelope"],
            produced_envelope="ExecutiveDossierEnvelope",
            subscribed_events=["exam.graded", "interview.completed"],
            emitted_events=["dossier.synthesized"],
            doc_path="docs/modules/M8-executive-dossier/functional.md",
            demo_ids=["M8-DEMO-01", "M8-DEMO-02", "M8-DEMO-03"],
            order=10,
        ),
        AIHRModuleDescriptor(
            module_id="M10",
            title="筛查经验观察与自进化引擎",
            short_summary="收集 M3 新线索与跨关偏差，AI 归纳规则并在 M9 标杆库影子回测，人工批准热注入与回滚。",
            depends_on_modules=["M0", "M3", "M4", "M5", "M6", "M7", "M8", "M9"],
            upstream_envelopes=["ForensicLedgerEnvelope", "ScoringRouteEnvelope", "ExamAssessmentEnvelope", "InterviewAssessmentEnvelope", "ExecutiveDossierEnvelope"],
            produced_envelope="EvolutionRuleEnvelope",
            subscribed_events=["forensics.completed", "scoring.routed", "exam.graded", "interview.completed", "dossier.synthesized", "invitation.updated"],
            emitted_events=["evolution.rule_published"],
            doc_path="docs/modules/M10-evolution-observer/functional.md",
            demo_ids=["M10-DEMO-01", "M10-DEMO-02", "M10-DEMO-03"],
            order=11,
        ),
    ]


def build_default_edges() -> list[HandoffEdgeDescriptor]:
    return [
        HandoffEdgeDescriptor("E01", "M1", "M0", "BlueprintSnapshot + blueprint.published", "信封与只读端口", "六维权重合法且单项 ≤25%", "向交接仓发布岗位标准并注册 HardGateEvaluatorPort"),
        HandoffEdgeDescriptor("E02", "M0", "M2", "BlueprintSnapshot", "前置校验", "投递岗位必须在 M1 已发布", "接收简历前校验目标岗位存在并绑定版本号"),
        HandoffEdgeDescriptor("E03", "M2", "M3", "ParsedResumeEnvelope (resume.parsed)", "交接事件", "parse_status == OK（仅盲评正文）", "正常简历脱敏后自动触发 M3 全量 LLM 深度查假与盲测"),
        HandoffEdgeDescriptor("E04", "M2", "M9", "ParsedResumeEnvelope (resume.parsed)", "交接事件", "parse_status == OK（仅盲评正文）", "并行把脱敏简历切片索引入 M9 招聘全景知识库"),
        HandoffEdgeDescriptor("E05", "M9", "M3", "KnowledgeBasePort (Top-K 候选)", "内核只读端口", "严禁返回机械抄袭定罪", "召回相似模板、开源指纹与优质标杆供 M3 LLM 语义裁定"),
        HandoffEdgeDescriptor("E06", "M10", "M3", "EvolutionRulePort (已批准规则)", "内核只读端口", "经 M9 标杆库影子回测与人工批准", "将团队最新审查经验动态注入 M3 LLM 审查提示词"),
        HandoffEdgeDescriptor("E07", "M3", "M4", "ForensicLedgerEnvelope (forensics.completed)", "交接事件", "LLM 完整审查（故障停驻重试）", "交付五项必查、自由洞察、原创 Diff 与盲盒 UX 报告给 M4 算分"),
        HandoffEdgeDescriptor("E08", "M3", "M10", "observation_candidates[]", "交接事件", "自由洞察发现潜在共性规律", "上报新型包装或隐性闪光点线索供 M10 批量归纳"),
        HandoffEdgeDescriptor("E09", "M4", "M5", "ScoringRouteEnvelope (scoring.routed)", "交接事件", "EXAM_ELIGIBLE 或 PAUSED_GRAY_REVIEW", "过线进笔试发信箱，高分存疑进灰区人工复核队列"),
        HandoffEdgeDescriptor("E10", "M2", "M5", "IdentityVault.email_verified", "受控实名信封", "仅 M5 与 M8 可读实名隐私", "发信前二次核验邮箱是否在原文真实出现，防退信误发"),
        HandoffEdgeDescriptor("E11", "M5", "M6", "InvitationTokenEnvelope(EXAM, SENT)", "准入握手", "outbox_status == SENT（未批复 409）", "激活态笔试链接解锁 18 分钟轻量实战笔试"),
        HandoffEdgeDescriptor("E12", "M6", "M5", "ExamAssessmentEnvelope (exam.graded)", "回流事件", "passed == True", "笔试及格自动回流 M5 生成面试邀约待发函"),
        HandoffEdgeDescriptor("E13", "M5", "M7", "InvitationTokenEnvelope(INTERVIEW, SENT)", "准入握手", "outbox_status == SENT（未批复 409）", "激活态面试链接解锁免摄像头七层追问面试"),
        HandoffEdgeDescriptor("E14", "M3", "M7", "疑点 + 开源 git diff + Docker 盲测 Bug", "跨关弹药", "只读读取已封存 M3 信封", "给 M7 七层追问输送开源净改动与真实用户踩出的 Bug"),
        HandoffEdgeDescriptor("E15", "M6", "M7", "笔试代码 + design_notes[]", "跨关弹药", "只读读取已封存 M6 信封", "把候选人 18 分钟笔试代码与设计笔记带入面试自然深挖"),
        HandoffEdgeDescriptor("E16", "M7", "M8", "InterviewAssessmentEnvelope (interview.completed)", "交接事件", "对 M1..M7 保持 100% 纯只读", "完赛触发 M8 汇聚全证据终审报告与招聘转化漏斗"),
        HandoffEdgeDescriptor("E17", "M8", "M9", "ExecutiveDossierEnvelope (dossier.synthesized)", "沉淀事件", "需 HR 一键标星确认", "将高核验真分优秀档案晋升收藏入优质标杆库"),
    ]


class ModuleRegistry:
    """管理所有已声明与已挂载模块，为 /studio 输出完整有向拓扑图。"""

    def __init__(self) -> None:
        self._modules: dict[str, AIHRModuleDescriptor] = {
            desc.module_id: desc for desc in build_default_descriptors()
        }
        self._edges: list[HandoffEdgeDescriptor] = build_default_edges()

    def register_and_mount(
        self,
        descriptor: AIHRModuleDescriptor,
        app: FastAPI,
        kernel: SQLiteKernel,
        depot: EnvelopeDepot,
        handoff_bus: HandoffBus,
    ) -> None:
        if descriptor.mount is not None:
            descriptor.mount(app, kernel, depot, handoff_bus)
        descriptor.mounted = True
        self._modules[descriptor.module_id] = descriptor

    def get(self, module_id: str) -> AIHRModuleDescriptor | None:
        return self._modules.get(module_id)

    def topology_snapshot(self, depot: EnvelopeDepot) -> dict[str, Any]:
        modules = sorted(self._modules.values(), key=lambda m: m.order)
        return {
            "baseline_version": "v2.0",
            "module_count": len(modules),
            "mounted_count": sum(1 for m in modules if m.mounted),
            "ports": depot.port_status(),
            "modules": [m.to_public_dict() for m in modules],
            "edges": [e.to_public_dict() for e in self._edges],
        }
