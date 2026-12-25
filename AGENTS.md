# AIHR 项目最高开发基线（AGENTS.md）

- **立项与最新基线批准日期**：2026-12-25
- **批准来源**：用户确认「内部工作逻辑物理隔离 × 跨模块经 `M0` 信封交接仓与事件总线显式耦合交接」九模块基线、四段式交接工作流沙盘标准与三档文档对齐规范
- **单一真源定位**：本文件与 `.anchorline/baseline.json`、`docs/00-BASELINE-CHARTER.md` 共同构成本仓库（`AIHR`）的最高工程宪章。随仓内置零第三方依赖的 AnchorLine 治理引擎（`tools/anchorline/`、`.agents/`、`.mcp.json` 与 `scripts/setup_anchorline.py`），供多人协同开发。早期本地原型归档于未入库的 `_legacy_v0/`（仅本地只读参考，严禁混入正式运行路径）。

---

## 1. 「内部工作逻辑解耦 × 跨模块显式依赖交接」架构铁律

1. **九模块职责分工与有向依赖拓扑（`M0` 底座总控 + `M1..M8` 业务模块）**：
   - `M0` **系统底座与流程总控台**（`m0_kernel_studio`）：统一保管八大交接档案（`EnvelopeDepot`）、负责跨模块自动流转（`HandoffBus`）、分表迁移与公共安全原语，并提供 `/studio` 全流程衔接图与单模块分步演示总控台
   - `M1` **岗位要求与淘汰红线**（`m1_blueprint_gates`，依赖 `M0`）：配置岗位评分权重、防伪词库、及格线与硬性淘汰条件，向 `M0` 发布版本化 `BlueprintSnapshot` 并注册 `HardGateEvaluatorPort` 供 `M2..M8` 统一调用
   - `M2` **简历收集与隐私脱敏**（`m2_ingestion_redaction`，依赖 `M0 + M1`）：核对岗位存在后接收网页投递/ZIP 批量导入，拦截损坏乱码件与 1pt 隐藏白字作弊，拆出真实联系方式与盲评正文写入 `ParsedResumeEnvelope` 并触发 `resume.parsed` 交接 `M3/M4/M5/M8`
   - `M3` **简历查假与代码核验**（`m3_static_forensics`，依赖 `M0 + M1 + M2`）：订阅 `resume.parsed` 自动排查夸大数字、时间线造假、培训班套模板与空壳 GitHub 代码仓，写入 `ForensicLedgerEnvelope` 并触发 `forensics.completed` 交接 `M4` 算分、`M6` 出题、`M7` 追问与 `M8` 终审
   - `M4` **简历打分与初筛分流**（`m4_scoring_router`，依赖 `M0 + M1 + M2 + M3`）：订阅 `forensics.completed` 严格核对简历原文依据打分（无原话引证自动降档），按“能力分 × 可信度”做五向防误杀分流，写入 `ScoringRouteEnvelope` 并触发 `scoring.routed` 交接 `M5` 与 `M8`
   - `M5` **人工复核与考试发信**（`m5_outbox_gate`，依赖 `M0 + M1 + M2 + M4 + M6`）：同时承接 `M4` 初筛待复核/过线名单与 `M6` 笔试及格回流名单，支持 HR 拍板、核验真实邮箱、经 `APPROVAL_GATE / FULL_AUTO` 发出通知并激活 `SENT` 态专属考试链接，解锁 `M6/M7` 开考/开面准入
   - `M6` **防代写在线实战笔试**（`m6_adversarial_exam`，依赖 `M0 + M1 + M3 + M5`）：校验 `M5` 已发送笔试链接，结合 `M3` 简历疑点生成 35 分钟隔离沙箱代码排障题与本人项目改写题（提取 `LockedCommitment` 技术承诺），交卷同秒弹窗 `90s` 追问本人改动行；完赛写入 `ExamAssessmentEnvelope` 并触发 `exam.graded` 回流 `M5` 发面试通知、移交 `M7/M8`
   - `M7` **免摄像头 AI 追问面试**（`m7_redblue_interview`，依赖 `M0 + M1 + M3 + M5 + M6`）：校验 `M5` 已发送面试链接，合围 `M3` 简历疑点与 `M6` 笔试技术承诺开展五层深度追问、技术陷阱测试、前后矛盾当面对质与 `25s` 快问反提词器，写入 `InterviewAssessmentEnvelope` 并触发 `interview.completed` 交接 `M8`
   - `M8` **终审报告与招聘漏斗**（`m8_executive_dossier`，依赖 `M0 + M1..M7`）：订阅 `exam.graded / interview.completed` 从 `EnvelopeDepot` 只读汇总全流程记录，生成“简历 × 笔试 × 面试”三方对比终审报告、挤水分差值、终面追问清单与全局转化人数漏斗
2. **明确解耦什么、耦合什么（拒绝大杂烩，也拒绝断头孤岛）**：
   - **解耦内部工作逻辑**：严禁建立单文件几百行的全局 `schemas.py`、全局 `db.py` 或千行 `AdminPage.tsx`；业务模块 `m1_*..m8_*` 之间**严禁直接横向 `import` 内部私有实现或 SQL 直查对方 `m{i}_*` 私有工作表**。
   - **显式耦合上下游交接**：所有跨模块数据依赖、前置状态握手（不满足统一抛 `HandoffPreconditionError` -> HTTP `409`）与自动级联推进，**统一通过 `M0` 的 `envelopes.py`、`EnvelopeDepot`（内核表 `m0_envelopes`）与 `HandoffBus`（内核表 `m0_handoff_events`）显式完成**。
3. **逐模块点名派发与四段式交接可视化演示**：
   - **一次只做一个获批模块**：按有向依赖拓扑顺序，未获用户明确下发某模块编号（如“下发 M0”）前，严禁越权连推后续模块；下游模块尚未挂载时，`HandoffBus` 自动将交接事件标记为 `AWAITING_DOWNSTREAM_MODULE` 优雅停靠。
   - **每模块必带交接可视化沙盘**：任何模块交付时，必须在 `/studio/m{i}` 同屏展示「① 接收的上游交接信封输入 ② 本模块内部工作流步进状态图 ③ 2～4 组预置正/反攻防样本一键回放 ④ 写入 `EnvelopeDepot` 的下游输出信封与触发的 `HandoffBus` 事件」。

---

## 2. 「设计文档 ↔ 功能文档 ↔ 实现文档」三档对齐铁律

每个模块在 `docs/modules/M{i}-<slug>/` 下必须维护三份正交且严格双向对齐的文档：
1. **职责正交且显式写清上下游交接**：`design.md` 写架构机制、状态守卫以及**上游依赖前置条件与下游交接冲击面**；`functional.md` 写用户可见工作流、**上下游信封交接界面反馈与 `DEMO-*` 回放剧本**；`implementation.md` 写独占写集、禁改路径、**`EnvelopeDepot / HandoffBus` 注入与事件订阅签名**及 `1:1` 自动化测试单（含跨模块交接握手断言）。
2. **同源编号双向全射（零黑盒、零私货）**：同一能力点在三档中使用同源主干号（`Mx-DES-0k ↔ Mx-FN-0k / Mx-DEMO-* ↔ Mx-IMPL-0k / Mx-TC-0k`）。
3. **共享词汇、信封字段、交接事件与异常分支一致**：八大信封名、7 类 `HandoffBus` 事件名、交接阻断码（HTTP `409`）与异常停驻分支（`QUARANTINE_RETRY`、`PAUSED_GRAY_REVIEW`、`PENDING_APPROVAL`）在三档中一字不差。变更需求必须**先评估上下游耦合波及链、同步改齐关联模块三档文档并获批**，再动源码。

---

## 3. 已获批核心业务与安全红线

1. **首期岗位与可替换底座**：默认内置 `ai-agent-engineer`（AI Agent 研发工程师），所有岗位蓝图、硬淘汰规则、采集通道、外发传输、笔试题包、面试剧本全部插件化可替换。
2. **采集与发函安全门**：首期落地手动公开投递 + HR 单份/ZIP 批量导入（预留 `ImapReadonlyAdapter`）；默认 `APPROVAL_GATE` 半自动批复发函（支持切 `FULL_AUTO`），回邮必须在表单或简历可见原文逐字命中；`IdentityVault` 实名信息仅受控交接给 `M5` 发函与 `M8` 终审，严禁流入 `M3/M4` 盲评链路。
3. **硬淘汰与防误杀**：仅确定性客观事实（`GATE_PROMPT_INJECTION`、`GATE_BLUEPRINT_HARD_REQ`、`GATE_EXAM_EXPIRED`）允许自动硬淘汰；启发式信号严禁静默一票清零；解析/网络/模型异常一律停驻 `QUARANTINE_RETRY` 隔离重试，严禁向下游错误交接低分。
4. **安全、隐私与 UI 规范**：零明文密钥（生产密钥统一通过环境变量运行时注入，严禁硬编码入库或写入日志）；笔试代码必须在剥离敏感环境变量的隔离子进程沙箱中执行并超时强杀进程树；UI 严格遵守 `clean-ui-copy` 与 `modern-web-guidance`（原生 `<dialog>.showModal()`、响应式容器查询表格、无障碍页签、输入法 `isComposing` 保护、候选人端零红方战术词泄漏）。

---

## 4. 执行器通道批准记录

- **2026-12-25**：因当前终端沙箱禁用子进程外网访问（代理拦截为 `:1`），经用户明确批准，采用 Antigravity 内置子代理 `invoke_subagent(TypeName="self", Model="flash")` 按单个模块的 `implementation.md` 执行物理隔离写集编码与自测，由主控模型（Gemini Carbon）执行独立代码审阅与复跑验收。
