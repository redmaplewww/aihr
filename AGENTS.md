# AIHR 项目最高开发基线（AGENTS.md）

- **立项与最新基线批准日期**：2026-12-25
- **批准来源**：用户确认「内部工作逻辑物理隔离 × 跨模块经 `M0` 信封交接仓与事件总线显式耦合交接」九模块基线、四段式交接工作流沙盘标准与三档文档对齐规范
- **单一真源定位**：本文件与 `.anchorline/baseline.json`、`docs/00-BASELINE-CHARTER.md` 共同构成本仓库（`AIHR`）的最高工程宪章。随仓内置零第三方依赖的 AnchorLine 治理引擎（`tools/anchorline/`、`.agents/`、`.mcp.json` 与 `scripts/setup_anchorline.py`），供多人协同开发。早期本地原型归档于未入库的 `_legacy_v0/`（仅本地只读参考，严禁混入正式运行路径）。

---

## 1. 「内部工作逻辑解耦 × 跨模块显式依赖交接」架构铁律

1. **九模块职责分工与有向依赖拓扑（`M0` 交接微内核 + `M1..M8` 业务模块）**：
   - `M0`：`m0_kernel_studio`（八大不可变信封契约、**跨模块信封交接仓 `EnvelopeDepot`**、**双模阶段交接事件总线 `HandoffBus`**、分表前缀迁移器、无状态安全/网关原语 + `/studio` 全链路交接拓扑与四段式步进沙盘外壳）
   - `M1`：`m1_blueprint_gates`（依赖 `M0` → 向 `M2..M8` 发布版本化 `BlueprintSnapshot` 岗位标尺，并向内核注册 `HardGateEvaluatorPort` 确定性硬门禁求值端口）
   - `M2`：`m2_ingestion_redaction`（依赖 `M0 + M1` 校验岗位存在性 → 公开投递/ZIP 采集、乱码熵隔离、白字越狱扫描、双态脱敏与回邮逐字核验 → 向 `M0` 写入 `ParsedResumeEnvelope` 并发布 `resume.parsed` 交接 `M3/M4/M5/M8`）
   - `M3`：`m3_static_forensics`（依赖 `M0 + M1 + M2`、订阅 `resume.parsed` → 五探针静态真实性取证 → 向 `M0` 写入 `ForensicLedgerEnvelope` 并发布 `forensics.completed` 交接 `M4` 算分、`M6` 模块 B 出题、`M7` 五级追问与 `M8` 终审对质）
   - `M4`：`m4_scoring_router`（依赖 `M0 + M1 + M2 + M3`、订阅 `forensics.completed` → 原文引号强校验锚定计分、`Capability × Authenticity` 双轴算分与五态防误杀路由 → 向 `M0` 写入 `ScoringRouteEnvelope` 并发布 `scoring.routed` 交接 `M5` 与 `M8`）
   - `M5`：`m5_outbox_gate`（双向交接枢纽：依赖 `M0 + M1 + M2 + M4 + M6`，同时订阅 `M4` `scoring.routed` 与 `M6` `exam.graded` 回流 → 灰区人工拍板、`APPROVAL_GATE / FULL_AUTO` 发函审批与 `SENT` 态 HMAC 专属令牌激活 → 为 `M6/M7` 提供开考/开面准入握手）
   - `M6`：`m6_adversarial_exam`（依赖 `M0 + M1 + M3 + M5` → 前置握手 `M5` `SENT` 态笔试令牌，结合 `M3` 疑点运行一人一卷诱饵灰盒净空沙箱、模块 B `LockedCommitment` 供词抽取与交卷同秒 `90s` 本人 Diff 追问 → 向 `M0` 写入 `ExamAssessmentEnvelope` 并发布 `exam.graded` 回流 `M5` 发面试函、交接 `M7` 供词锁与 `M8` 卷宗）
   - `M7`：`m7_redblue_interview`（依赖 `M0 + M1 + M3 + M5 + M6` → 前置握手 `M5` `SENT` 态面试令牌，合围 `M3` 静态疑点与 `M6` `LockedCommitment` 笔试供词锁，运行三权分立五级剥洋葱、合理谬误诱饵、`L5` 跨材料当面对质与 `25s` 反提词器打断 → 向 `M0` 写入 `InterviewAssessmentEnvelope` 并发布 `interview.completed` 交接 `M8`）
   - `M8`：`m8_executive_dossier`（全链路交接收口层：依赖 `M0 + M1..M7`，订阅 `exam.graded / interview.completed` → 从 `EnvelopeDepot` 纯只读汇聚各阶段信封，合成《候选人三维验真终审卷宗》与全局闭合转化漏斗）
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
