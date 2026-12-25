<!-- anchorline-source-sha256: 7c14eba874c463e82d0460e86e5721ee2b90fd8d0e6479dbc8347a45057e556f -->
<!-- anchorline-doc-sha256: 96abad25ced422722f4316ea87a1ea0f86db24b53b5a547cd8a14301d0176203 -->
# 04 · 代码·功能·产品三维耦合矩阵与受控变更日志

> **所属项目**：AIHR 模块化智能招聘攻防系统 ｜ **基线状态**：已锁定 (v2.0) ｜ **Revision**：`r6` ｜ **同源渲染**：由 `.anchorline/baseline.json` 自动生成，严禁手改本文档


## 1. 全链路三维耦合追踪表 (`Product ↔ Function ↔ Workflow/Prompt ↔ Code`)

| 产品节点 (PRD) | 功能契约 (FN) | 工作流 / 提示词 (WF / PRM) | 代码模块与归属路径 (CD) | 当前状态 |
| --- | --- | --- | --- | --- |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-002` 配置岗位要求、收集简历并隐去个人隐私<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头七层四维 AI 追问面试与三位一体前端防作弊护栏<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-000` M0 跨模块档案交接仓、事件总线与三大只读端口功能 | `WF-001`, `WF-002`, `WF-003`, `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`) | 进行中 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-002` 配置岗位要求、收集简历并隐去个人隐私<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头七层四维 AI 追问面试与三位一体前端防作弊护栏 | `FN-001` M1 岗位六维标尺发布与硬淘汰判断功能 | `WF-001`, `WF-002` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-001` M1 岗位要求与淘汰红线配置 (m1_blueprint_gates) (`docs/modules/M1-blueprint-gates/**`) | 待开发 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-002` 配置岗位要求、收集简历并隐去个人隐私<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-002` M2 简历批量解析、白字拦截与隐私脱敏交接功能 | `WF-001`, `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-002` M2 简历收集与隐私脱敏 (m2_ingestion_redaction) (`docs/modules/M2-ingestion-redaction/**`) | 待开发 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头七层四维 AI 追问面试与三位一体前端防作弊护栏<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-003` M3 全量 LLM 深度查假、开源 Diff、AgentOPS 与 Docker 盲盒实测功能 | `WF-001`, `WF-003`, `WF-004`, `PRM-003`, `PRM-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-003` M3 简历深度查假与实测核验 (m3_static_forensics) (`docs/modules/M3-static-forensics/**`) | 待开发 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗 | `FN-004` M4 原文引证六维均衡打分与五态分流功能 | `WF-001` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-004` M4 六维均衡打分与初筛分流 (m4_scoring_router) (`docs/modules/M4-scoring-router/**`) | 待开发 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头七层四维 AI 追问面试与三位一体前端防作弊护栏<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗 | `FN-005` M5 灰区人工复核、考试发信审批与令牌激活功能 | `WF-001`, `WF-002`, `WF-003` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-005` M5 人工复核与考试发信 (m5_outbox_gate) (`docs/modules/M5-outbox-gate/**`) | 待开发 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头七层四维 AI 追问面试与三位一体前端防作弊护栏<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗 | `FN-006` M6 18 分钟轻量实战笔试与及格回流功能 | `WF-002` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-006` M6 18 分钟轻量实战笔试 (m6_adversarial_exam) (`docs/modules/M6-adversarial-exam/**`) | 待开发 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-005` 免摄像头七层四维 AI 追问面试与三位一体前端防作弊护栏<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗 | `FN-007` M7 七层四维 AI 追问面试与三位一体前端防作弊功能 | `WF-003`, `PRM-001`, `PRM-002` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-007` M7 免摄像头七层 AI 追问面试 (m7_redblue_interview) (`docs/modules/M7-redblue-interview/**`) | 待开发 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-008` M8 全证据终审报告汇总与全局漏斗功能 | `WF-003`, `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-008` M8 终审报告与招聘漏斗 (m8_executive_dossier) (`docs/modules/M8-executive-dossier/**`) | 待开发 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-002` 配置岗位要求、收集简历并隐去个人隐私<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-009` M9 招聘全景知识库入库、标杆收藏与混合召回功能 | `WF-001`, `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-009` M9 招聘全景知识库 (m9_knowledge_hub) (`docs/modules/M9-knowledge-hub/**`) | 待开发 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-010` M10 筛查经验观察、影子回测与受控自进化功能 | `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-010` M10 筛查经验观察与自进化引擎 (m10_evolution_observer) (`docs/modules/M10-evolution-observer/**`) | 待开发 |

## 2. 待审变更单台账 (`PAMD-*`)

_暂无待审或已裁决的 `PAMD-*` 变更单。_

## 3. 受控基线变更台账 (`AMD-*`)

_自最高基线锁定以来，尚无基线修订单记录。_

## 4. 三线验证证据台账 (`EVD-*`)

_暂无验证证据记录。_
