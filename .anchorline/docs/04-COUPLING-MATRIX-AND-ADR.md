<!-- anchorline-source-sha256: e716a30936d63d40f2198793ede52da8cfde06ad3b2c0edaef726dc0c2d3d011 -->
<!-- anchorline-doc-sha256: cb51683aefe0fd65c4574974d5367b18188bacec277386b0e5eea491ea77ae60 -->
# 04 · 代码·功能·产品三维耦合矩阵与受控变更日志

> **所属项目**：AIHR 模块化智能招聘攻防系统 ｜ **基线状态**：已锁定 (v2.6) ｜ **Revision**：`r37` ｜ **同源渲染**：由 `.anchorline/baseline.json` 自动生成，严禁手改本文档


## 1. 全链路三维耦合追踪表 (`Product ↔ Function ↔ Workflow/Prompt ↔ Code`)

| 产品节点 (PRD) | 功能契约 (FN) | 工作流 / 提示词 (WF / PRM) | 代码模块与归属路径 (CD) | 当前状态 |
| --- | --- | --- | --- | --- |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-002` 配置岗位要求、收集简历并隐去个人隐私<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头五维全息人物侧写与自由追击 AI 面试<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-000` M0 跨模块档案交接仓、事件总线与三大只读端口功能 | `WF-001`, `WF-002`, `WF-003`, `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-002` 配置岗位要求、收集简历并隐去个人隐私<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头五维全息人物侧写与自由追击 AI 面试 | `FN-001` M1 岗位六维标尺发布与硬淘汰判断功能 | `WF-001`, `WF-002` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-001` M1 岗位要求与淘汰红线配置 (m1_blueprint_gates) (`docs/modules/M1-blueprint-gates/**`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-002` 配置岗位要求、收集简历并隐去个人隐私<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-002` M2 简历批量解析、白字拦截与隐私脱敏交接功能 | `WF-001`, `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-002` M2 简历收集与隐私脱敏 (m2_ingestion_redaction) (`docs/modules/M2-ingestion-redaction/**`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头五维全息人物侧写与自由追击 AI 面试<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-003` M3 全量 LLM 深度查假、开源 Diff、AgentOPS 与 Docker 盲盒实测功能 | `WF-001`, `WF-003`, `WF-004`, `PRM-003`, `PRM-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-003` M3 简历深度查假与实测核验 (m3_static_forensics) (`docs/modules/M3-static-forensics/**`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗 | `FN-004` M4 原文引证六维均衡打分与五态分流功能 | `WF-001` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-004` M4 六维均衡打分与初筛分流 (m4_scoring_router) (`docs/modules/M4-scoring-router/**`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头五维全息人物侧写与自由追击 AI 面试<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗 | `FN-005` M5 灰区人工复核、考试发信审批与令牌激活功能 | `WF-001`, `WF-002`, `WF-003` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-005` M5 人工复核与考试发信 (m5_outbox_gate) (`docs/modules/M5-outbox-gate/**`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-004` 18 分钟轻量友好实战笔试与及格回流发面试信<br>`PRD-005` 免摄像头五维全息人物侧写与自由追击 AI 面试<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗 | `FN-006` M6 18 分钟轻量实战笔试与及格回流功能 | `WF-002` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-006` M6 18 分钟轻量实战笔试 (m6_adversarial_exam) (`docs/modules/M6-adversarial-exam/**`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-005` 免摄像头五维全息人物侧写与自由追击 AI 面试<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗 | `FN-007` M7 五维全息人物侧写自由追击面试与三位一体前端防作弊功能 | `WF-003`, `PRM-001`, `PRM-002` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-007` M7 免摄像头五维全息自由追问面试 (m7_redblue_interview) (`docs/modules/M7-redblue-interview/**`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-006` 候选人全证据终审报告与全局招聘漏斗<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-008` M8 全证据终审报告汇总与全局漏斗功能 | `WF-003`, `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-008` M8 终审报告与招聘漏斗 (m8_executive_dossier) (`docs/modules/M8-executive-dossier/**`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-002` 配置岗位要求、收集简历并隐去个人隐私<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-009` M9 招聘全景知识库入库、标杆收藏与混合召回功能 | `WF-001`, `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-009` M9 招聘全景知识库 (m9_knowledge_hub) (`docs/modules/M9-knowledge-hub/**`) | 已验真 |
| `PRD-001` 全流程进度总控台与单模块分步演示<br>`PRD-003` 全量 LLM 深度查假、Docker 盲盒实测、六维均衡打分与人工发信<br>`PRD-007` 招聘全景知识库沉淀与 AI 审查经验受控自进化闭环 | `FN-010` M10 筛查经验观察、影子回测与受控自进化功能 | `WF-004` | `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio) (`AGENTS.md`)<br>`CD-010` M10 筛查经验观察与自进化引擎 (m10_evolution_observer) (`docs/modules/M10-evolution-observer/**`) | 已验真 |

## 2. 待审变更单台账 (`PAMD-*`)

_暂无待审或已裁决的 `PAMD-*` 变更单。_

## 3. 受控基线变更台账 (`AMD-*`)

| 修订单 ID | 版本跃迁 | 变更目标 | 变更原因 | 产品使用逻辑影响说明 | 批准来源 | 时间 |
| --- | --- | --- | --- | --- | --- | --- |
| `AMD-001` | `v2.0` → `v2.1` | `PRD-005` | 用户否定固定七层与伪代码，批准升级为不锁流程的五维人物全息侧写自由追击面试引擎（支持随境适度八股、开发/AI习惯与性格归因侧写） | PRD-005/FN-007/WF-003/PRM-001/PRM-002 同步切换至 ai-agent-holistic-freeflow-v2；保留免摄像头与三位一体前端防作弊护栏及公共 URL 路由 | user_chat_20261227 | 2026-12-26T17:46:49+00:00 |
| `AMD-002` | `v2.1` → `v2.2` | `FN-007` | 用户否定固定七层与伪代码，批准升级为不锁流程的五维人物全息侧写自由追击面试引擎（支持随境适度八股、开发/AI习惯与性格归因侧写） | PRD-005/FN-007/WF-003/PRM-001/PRM-002 同步切换至 ai-agent-holistic-freeflow-v2；保留免摄像头与三位一体前端防作弊护栏及公共 URL 路由 | user_chat_20261227 | 2026-12-26T17:46:50+00:00 |
| `AMD-003` | `v2.2` → `v2.3` | `WF-003` | 用户否定固定七层与伪代码，批准升级为不锁流程的五维人物全息侧写自由追击面试引擎（支持随境适度八股、开发/AI习惯与性格归因侧写） | PRD-005/FN-007/WF-003/PRM-001/PRM-002 同步切换至 ai-agent-holistic-freeflow-v2；保留免摄像头与三位一体前端防作弊护栏及公共 URL 路由 | user_chat_20261227 | 2026-12-26T17:46:50+00:00 |
| `AMD-004` | `v2.3` → `v2.4` | `PRM-001` | 用户否定固定七层与伪代码，批准升级为不锁流程的五维人物全息侧写自由追击面试引擎（支持随境适度八股、开发/AI习惯与性格归因侧写） | PRD-005/FN-007/WF-003/PRM-001/PRM-002 同步切换至 ai-agent-holistic-freeflow-v2；保留免摄像头与三位一体前端防作弊护栏及公共 URL 路由 | user_chat_20261227 | 2026-12-26T17:46:50+00:00 |
| `AMD-005` | `v2.4` → `v2.5` | `PRM-002` | 用户否定固定七层与伪代码，批准升级为不锁流程的五维人物全息侧写自由追击面试引擎（支持随境适度八股、开发/AI习惯与性格归因侧写） | PRD-005/FN-007/WF-003/PRM-001/PRM-002 同步切换至 ai-agent-holistic-freeflow-v2；保留免摄像头与三位一体前端防作弊护栏及公共 URL 路由 | user_chat_20261227 | 2026-12-26T17:46:50+00:00 |
| `AMD-006` | `v2.5` → `v2.6` | `PRD-005` | 修正 PRD-005.usage_logic 标准字段名 user_action/system_response | 无行为变化，仅确保基线文档表格完整渲染 | user_chat_20261227 | 2026-12-26T17:47:13+00:00 |

## 4. 三线验证证据台账 (`EVD-*`)

| 证据 ID | 验证轨道 | 覆盖节点 | 执行命令 / 验证方法 | 结果摘要 | 结论 |
| --- | --- | --- | --- | --- | --- |
| `EVD-001` | `code` | `CD-000` | `tsc --noEmit && vite build && compileall && pytest tests/modules/test_m0_kernel_studio.py -v --tb=short` | 前端 TypeScript 零错误、vite build 362ms 产包、Python compileall 零错误、M0 全套 6 项单测 0.70s 全绿（含 10 类 frozen 信封、WAL 分表隔离、HMAC 防串用、HTTP 409/403、3 大只读端口、优雅停靠与 TRACE 锚点全量扫描）。 | **PASS** |
| `EVD-002` | `function` | `FN-000` | `POST /api/m0/demo/M0-DEMO-01..04 + POST /api/m0/test-precondition-409 + GET /api/m0/topology + GET /api/m0/health` | 四组内置演示剧本（M0-DEMO-01..04）真实执行通过：前置隔离/未批复握手返回 HTTP 409、三大只读端口联调成功、未挂载下游记 AWAITING_DOWNSTREAM_MODULE、拓扑返回 11 模块与 17 条交接边。 | **PASS** |
| `EVD-003` | `product` | `PRD-001` | `browser subagent QA on http://127.0.0.1:8765/studio` | 浏览器实测 6/6 全过，零 console 报错、零失败请求：纯中文 11 模块衔接图、点击交接边原生弹窗、四格面板回放 M0-DEMO-01..04、待开发模块诚实提示、系统运行状态弹窗显示 WAL 与 m0_* 表及 3 个只读端口。 | **PASS** |
| `EVD-004` | `code` | `CD-000` | `tsc --noEmit && vite build && python -m compileall -q backend tests run_server.py && python -m pytest tests/modules/test_m0_kernel_studio.py -v --tb=short` | M0 内核与总控台源码编译通过（tsc 0 错、vite build 362ms、compileall 0 错），docs/01-TRACEABILITY-INDEX.md 锚点对齐且 AGENTS.md 同步后 6/6 pytest 全绿（0.56s）。 | **PASS** |
| `EVD-005` | `function` | `FN-000` | `python -m pytest tests/modules/test_m0_kernel_studio.py -v --tb=short` | M0-TC-01..05 全量通过（10 类不可变信封、HandoffBus 级联/停靠、三大只读端口、409 前置阻断、HMAC 隔离与 LLM 严格异常分类）及源码 # TRACE: 锚点核验 6/6 全绿。 | **PASS** |
| `EVD-006` | `product` | `PRD-001` | `浏览器子代理端到端交互验真 http://127.0.0.1:8765/studio（纯中文四格演示、11 模块拓扑、409 拦截弹窗、零控制台报错）` | 11 模块拓扑与三大只读端口连线清晰展示，四格分步沙盘演示通过，HTTP 409 前置阻断弹窗正常，6/6 项界面验真全部通过，零控制台与网络错误。 | **PASS** |
| `EVD-007` | `code` | `CD-000, CD-001, CD-002, CD-003, CD-004, CD-005, CD-006, CD-007, CD-008, CD-009, CD-010` | `python -m compileall -q backend run_server.py && tsc --noEmit && vite build && python -m pytest tests/modules/ -v --tb=short` | M0..M10 全部 11 模块前后端编译通过（tsc 0 错、vite build 215ms、22 张分模块隔离 SQLite 表、3 大只读端口全部挂载），31/31 pytest 全绿（11.80s）。 | **PASS** |
| `EVD-008` | `function` | `FN-000, FN-001, FN-002, FN-003, FN-004, FN-005, FN-006, FN-007, FN-008, FN-009, FN-010` | `python -m pytest tests/modules/ -v --tb=short + live HTTP smoke (11/11 modules, 10/10 demos 200 OK)` | 全部 11 模块契约与红线实测通过：M1 单维≤25%/确定性门禁、M2 防zip-slip/白字越狱/脱敏、M9 零PII混合召回、M3 全量LLM禁正则/真实git diff/轻量AgentOPS/盲盒禁读文档、M4 防偏科衰减/4-6重归一、M5 双向发信门禁、M6 18分钟无90s弹窗、M7 七层追问无25s快问+AST零写权+防作弊、M8 只读闭合漏斗、M10 标杆库红牌影子回测与热注入回滚。 | **PASS** |
| `EVD-009` | `code` | `CD-000, CD-001, CD-002, CD-003, CD-004, CD-005, CD-006, CD-007, CD-008, CD-009, CD-010` | `python -m pytest tests/modules/ -v --tb=short && tsc --noEmit && vite build` | 界面瑞士编辑风美化（clean-ui-copy + 单行滚动导航轨 + 响应式表格）、内置 6 名仿真候选人幂等种子数据与 llm_gateway.py trust_env=False / JSON 围栏解析修复均编译通过，32/32 pytest 全绿，vite build 212ms。 | **PASS** |
| `EVD-010` | `function` | `FN-000, FN-001, FN-002, FN-003, FN-004, FN-005, FN-006, FN-007, FN-008, FN-009, FN-010` | `live aispot-ds (deepseek-v4.1-flash-1214) E2E via twin inject on http://127.0.0.1:8765` | 真实大模型联调全通过：M3(46.7s) LLM_FULL_REVIEW 五项必查+5条自由洞察+5条线索并级联M4(EXAM_ELIGIBLE,70.0,4/6)；M6(6.3s) 代码60/60+真实LLM短设计35/40总分95；M10(17.5s) 合成2条规则提案并在M9标杆库精准触发RED_CARD_FP_RISK红牌预警。 | **PASS** |
| `EVD-011` | `code` | `PRD-001, FN-000, FN-001, FN-002, FN-003, FN-004, FN-005, FN-006, FN-007, FN-008, FN-009, FN-010, CD-000, CD-006, CD-007, CD-008` | `python -m pytest tests/modules/ -q --tb=short && tsc --noEmit && vite build` | 32/32 pytest passed, tsc 0 errors, vite build 122ms (index-C2nIwCvP.js) | **PASS** |
| `EVD-012` | `function` | `FN-000, FN-006, FN-007, FN-008` | `httpx live smoke against http://127.0.0.1:8765 with aispot-ds` | seed force=true 6 candidates; M6 lin 92/6 cases/1240 chars & chen 68/2 fails; M7 6 turns/7 traj points; M8 meta-competencies 100/97/80.9 vs 38/35.5/42.1; /studio serves index-C2nIwCvP.js | **PASS** |
| `EVD-013` | `code` | `PRD-001, FN-000, FN-001, FN-002, FN-003, FN-004, FN-005, FN-006, FN-007, FN-008, FN-009, FN-010, CD-000, CD-006, CD-007, CD-008` | `python -m pytest tests/modules/ -q --tb=short && tsc --noEmit && vite build` | 32/32 pytest passed; tsc 0 errors; vite build 114ms (37 modules, index-3feFO0di.js); App.tsx decoupled via import.meta.glob | **PASS** |
| `EVD-014` | `function` | `FN-000, FN-006, FN-007, FN-008` | `httpx live smoke against http://127.0.0.1:8765 with aispot-ds` | seed force=true 6 candidates; M6 lin 92/6 cases & chen 68/2 fails; M7 6 turns/7 traj points; M8 meta 100/97/80.9 vs 38/35.5/42.1; /studio serves verified 290kB bundle | **PASS** |
| `EVD-015` | `code` | `PRD-005, PRD-006, FN-000, FN-001, FN-007, FN-008, CD-000, CD-001, CD-007, CD-008` | `python -m pytest tests/modules/ -q --tb=short && tsc --noEmit && vite build` | 32/32 pytest passed (incl. zero pseudocode/25s & negation attribution regression); tsc 0 errors; vite build 342ms (37 modules, index-DB6bvztP.js) | **PASS** |
| `EVD-016` | `function` | `FN-007, FN-008` | `live aispot-ds multi-round grilling against http://127.0.0.1:8765` | Wang 8 rounds (cap=86.67, auth=100, STRONG_RECOMMEND, BAIT_DEFEATED, 偏内归因) & Zhao 6 rounds autonomous close (cap=77.0, auth=65.0, dev_habits=45.0, GRAY_HUMAN_REVIEW, WARN); 4 completed interviews persisted | **PASS** |
