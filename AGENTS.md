# AIHR 项目最高开发基线（AGENTS.md）

- **立项与最新基线批准日期**：2026-12-25
- **批准来源**：用户确认九模块正交解耦基线、单模块工作流演示标准与三档文档对齐规范，并批准定锁 `v1.0` 多人协作基线
- **单一真源定位**：本文件与 `.anchorline/baseline.json`、`docs/00-BASELINE-CHARTER.md` 共同构成本仓库（`AIHR`）的最高工程宪章。随仓内置零第三方依赖的 AnchorLine 治理引擎（`tools/anchorline/`、`.agents/`、`.mcp.json` 与 `scripts/setup_anchorline.py`），供多人跨设备/跨 AI 工具协同开发。早期本地原型归档于未入库的 `_legacy_v0/`（仅本地只读参考，严禁混入正式运行路径）。

---

## 1. 模块解耦与逐模块推进铁律（防“一锅乱炖”）

1. **九模块正交物理隔离（`M0` 微内核 + `M1..M8` 业务模块）**：
   - `M0`：`m0_kernel_studio`（微内核信封基类、分表迁移器、无状态公共原语 + 全流程拓扑与单模块演示沙盘外壳）
   - `M1`：`m1_blueprint_gates`（可替换岗位蓝图 `JobBlueprint` 与确定性硬门禁注册表 `HardGateRule`）
   - `M2`：`m2_ingestion_redaction`（手动/批量采集、乱码熵隔离、白字 Prompt 注入扫描、双态脱敏与邮箱逐字核验）
   - `M3`：`m3_static_forensics`（五重静态真实性取证引擎：指标含水量、工程伤疤、时空穿越、MinHash LSH 反套皮、Git AST 深潜）
   - `M4`：`m4_scoring_router`（有引证行为锚定计分、`Capability × Authenticity` 正交双轴算分与四路分流决策）
   - `M5`：`m5_outbox_gate`（`PAUSED_GRAY_REVIEW` 灰区人工拍板、`APPROVAL_GATE / FULL_AUTO` 发函闸门、HMAC 签名令牌与投递传输）
   - `M6`：`m6_adversarial_exam`（一人一卷同构变异、三文件灰盒诱饵排障、受限隔离子进程沙箱、模块 B 供词锁定、交卷瞬时 90s Diff 行级追问）
   - `M7`：`m7_redblue_interview`（三权分立 `TacticalPlanner` + 零写权 `InterviewerActor` + `IndependentEvaluator`、五级剥洋葱、合理谬误诱饵、25s 反提词器打断、免摄像头语音/文字/微白板工作台）
   - `M8`：`m8_executive_dossier`（只读汇聚各阶段信封，生成《候选人三维验真终审卷宗》与全局转化看板）
2. **严禁中心化大杂烩与横向反向引用**：
   - **禁止**建立几百行的全局 `schemas.py`、全局 `db.py` 或单文件千行 `AdminPage.tsx`。每个模块独占 `backend/aihr/modules/m{i}_*/`、`frontend/src/modules/m{i}_*/` 与 `tests/modules/m{i}_*/`。
   - 模块间**严禁互相 `import` 内部实现**，唯一合法通信媒介是 `backend/aihr/kernel/envelopes.py` 中定义的**只读版本化信封契约（Immutable Envelope DTO）**。
3. **逐模块点名派发与强制可视化演示**：
   - **一次只做一个获批模块**：未获用户明确下发某模块编号（如“下发 M0”）前，严禁越权连推后续模块。
   - **每模块必带可视化工作流与一键演示沙盘**：任何业务模块交付时，必须在前端工作室提供「① 本模块内部工作流步进状态图 ② 2～4 组预置正/反攻防样本一键回放 ③ 输入输出信封实时透视」，且验收通过后保持本地演示服务在线供用户检阅。

---

## 2. 「设计文档 ↔ 功能文档 ↔ 实现文档」三档对齐铁律

每个模块在 `docs/modules/M{i}-<slug>/` 下必须维护三份正交且严格双向对齐的文档：
1. **职责正交不复读**：`design.md` 写架构边界、算法/博弈原理、状态守卫与输入输出信封；`functional.md` 写用户可见工作流步骤、界面状态反馈、**预置样本演示剧本（`DEMO-*`）**与去 AI 味文案白名单；`implementation.md` 写独占物理写集、禁改路径、精确代码/API/表签名与 1:1 自动化测试单（直接作为任务下发单）。
2. **同源编号双向全射（零黑盒、零私货）**：同一能力点在三档中使用同源主干号（`Mx-DES-k ↔ Mx-FN-k / Mx-DEMO-k ↔ Mx-IMPL-k / Mx-TC-k`）。设计文档有的机制，功能文档必须有可见工作流节点或演示入口；实现文档不准出现设计/功能文档未定义的私货接口或未获批硬阈值。
3. **共享词汇、信封字段与异常分支一致**：状态枚举、信封字段名与异常隔离分支（如乱码隔离、白字注入、沙箱超时、提词器打断）在三档中一字不差。变更需求必须**先同步改齐三档文档并获批**，再动源码。

---

## 3. 已获批核心业务与安全红线

1. **首期岗位与可替换底座**：默认内置 `ai-agent-engineer`（AI Agent 研发工程师），所有岗位蓝图、硬淘汰规则、采集通道、外发传输、笔试题包、面试剧本全部插件化可替换。
2. **采集与发函安全门**：首期落地手动公开投递 + HR 单份/ZIP 批量导入（预留 `ImapReadonlyAdapter`）；默认 `APPROVAL_GATE` 半自动批复发函（支持切 `FULL_AUTO`），回邮必须在表单或简历可见原文逐字命中。
3. **硬淘汰与防误杀**：仅确定性客观事实（白字/隐藏层 Prompt 注入 `GATE_PROMPT_INJECTION`、岗位显式硬底线 `GATE_BLUEPRINT_HARD_REQ`、笔试逾期 `GATE_EXAM_EXPIRED`）允许自动硬淘汰；启发式信号严禁静默一票清零；解析/网络/模型异常一律进 `QUARANTINE_RETRY` 隔离重试。
4. **安全、隐私与 UI 规范**：零明文密钥（生产密钥统一通过环境变量运行时注入，严禁硬编码入库或写入日志）；笔试代码必须在剥离敏感环境变量的隔离子进程沙箱中执行并超时强杀进程树；UI 严格遵守 `clean-ui-copy`（零英文装饰眉标、零假静态 KPI 卡、候选人端零红方战术词泄漏）与 `modern-web-guidance`（原生 `<dialog>.showModal()`、响应式容器查询表格、无障碍页签、输入法 `isComposing` 保护）。

---

## 4. 执行器通道批准记录

- **2026-12-25**：因当前终端沙箱禁用子进程外网访问（代理拦截为 `:1`），经用户明确批准，采用 Antigravity 内置子代理 `invoke_subagent(TypeName="self", Model="flash")` 按单个模块的 `implementation.md` 执行物理隔离写集编码与自测，由主控模型（Gemini Carbon）执行独立代码审阅与复跑验收。
