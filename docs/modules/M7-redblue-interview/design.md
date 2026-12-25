# M7 设计文档：免摄像头七层 AI 追问面试与前端防作弊护栏

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| `M5` 面试令牌握手、免摄像头混合台与 AST 级三权物理隔离 | `M7-DES-01` | `M7-FN-01` / `M7-DEMO-01` | `M7-IMPL-01` / `M7-TC-01` |
| 七层四维立体深挖引擎（`D1..D7` 取代五层线性） | `M7-DES-02` | `M7-FN-02` / `M7-DEMO-01` | `M7-IMPL-02` / `M7-TC-02` |
| 四源跨关弹药对质（含 `M9` 雷同、`M3` 开源 Diff、`Docker` 盲测 Bug、`M6` 笔记） | `M7-DES-03` | `M7-FN-03` / `M7-DEMO-02` | `M7-IMPL-03` / `M7-TC-03` |
| 三位一体前端防作弊护栏（禁复制/输入法焦点检测/全屏防切屏+可选 Kiosk 壳） | `M7-DES-04` | `M7-FN-04` / `M7-DEMO-03` | `M7-IMPL-04` / `M7-TC-04` |

---

## 1. 模块定位与 v2.0 重大升级说明

- **为什么升级**：
  1. 原来线性五层追问深度和角度不够，遇到老练的包装客或背稿高手容易被带偏；升级为 **「七层四维立体深挖引擎（`D1..D7`）」**，能按对方表现横向换招死磕空话者、自适应升档挖掘真高手；
  2. 原来 `25s` 限时快问打断体验生硬、对正常思考者不友好，且挡不住直接复制题目喂外部 AI 或切软件抄答案；**彻底取消 `25s` 快问**，改为 **「三位一体前端防作弊护栏」**：禁止复制网页信息 + 网页输入法/焦点/分屏检测 + 全屏防切屏强管控（并诚实分层声明纯 Web 边界、预留可选桌面锁壳接口 `KioskClientProtocol`）。
- **强依赖上游交接输入（四源合围）**：
  1. **`M5` `InvitationTokenEnvelope(INTERVIEW, SENT)`**：开面必做握手，未批复或混用 `EXAM` 令牌直接 `409/403`；
  2. **`M1` `BlueprintSnapshot`**：读取 `interview_playbook_id` 与切屏告警/收卷策略 `interview_focus_policy{warn_limit, critical_limit}`；
  3. **`M3` `ForensicLedgerEnvelope`**（含 **`M9` 召回的雷同片段**、**开源库 `git diff` 净改动行**、**Docker 盲盒用户实测踩到的产品动线/Bug**）；
  4. **`M6` `ExamAssessmentEnvelope`**：读取 18 分钟笔试代码快照与第 2 题 `design_notes[]`。
- **向下游输出的交接契约**：完赛封存 `InterviewAssessmentEnvelope` 并发射 **`interview.completed`**，自动触发 **`M8`**（终审报告）与 **`M10`**（偏差观察复盘）。

---

## 2. 核心架构机制设计

### M7-DES-01：`M5` 令牌握手与 AST 级三权物理隔离（绑定 `PRM-001` / `PRM-002`）
- `InterrogationPlanner`（确定性战术规划面）→ `InterviewerActor`（绑定 `PRM-001`，**AST 校验零数据库与零评分写权限**）→ `IndependentEvaluator`（绑定 `PRM-002`，视回答为不可信证词，越狱标 `INJECTION_BLOCKED` 零提分，漏洞坐实后单向只降不升）。

### M7-DES-02：七层四维立体深挖引擎（`D1..D7`）
- 四个正交攻击维度：**技术真实性 × 工程量化 × 极端抗压 × 跨源一致性**。
- 七层递进（支持空话横向换招死磕，连续闪避锁死 `EVADED`；真高手直通高阶深挖）：
  - **`D1` 个人代码边界剥离**：哪几行是你亲手写的、哪块是队友或开源库现成的；
  - **`D2` 量化参数与数量级反算**：现场反算 QPS、Token 成本、内存占用、延迟 P99 的量级账；
  - **`D3` 线上故障墓地与方案取舍**：最难查的一次线上翻车、放弃过哪个方案及为什么；
  - **`D4` 反事实极限施压**：流量暴涨 10 倍、模型预算砍半、下游依赖持续 30s 超时时怎么拆解；
  - **`D5` 同屏微白板手写核心伪码 / 状态转移**：离开长篇废话直接画数据流或写 10 行关键状态流转；
  - **`D6` 底层原理穿透 + 合理谬误辨伪**：平实抛入违背底层规律的“看似合理伪优化”诱饵测真伪（吞钩 `BAIT_SWALLOWED` / 识破 `BAIT_DEFEATED`）；
  - **`D7` 四源铁证交叉当面对质**：引用前后矛盾的具体证据原话与行号要求当面解释。

### M7-DES-03：四源跨关弹药对质装配
- 面试启动时自动从 `M0` 装填四源弹药池：`M3` 简历疑点与 `M9` 雷同参考、`M3` 开源库 `git diff` 净改动行、`M3` Docker 盲盒用户实测踩到的产品动线/Bug（例如“真实用户点提交按钮连续报错且没提示，为什么？”）、`M6` 18 分钟笔试代码与 `design_notes[]`。

### M7-DES-04：三位一体前端防作弊护栏（诚实分层，取消 `25s` 快问）
1. **防线 ① 禁止复制网页信息**：
   - CSS `user-select: none`；拦截 `copy`、`cut`、`contextmenu`、`dragstart`；拦截 `Ctrl/Cmd + C/X/A/S/P/U`、`F12`、`PrintScreen`；
   - **题面 Canvas 渲染 + 候选人编号半透明斜纹隐形水印**，加大截图 OCR 与二次传播溯源成本。
2. **防线 ② 网页输入法与焦点/分屏精细检测**：
   - 监听 `compositionstart / compositionupdate / compositionend` 与 `beforeinput`；
   - 禁用并拦截 `insertFromPaste` / `insertFromDrop`，监测**无正常按键/IME 组合输入却瞬间注入长文本**（标 `IME_ANOMALY`）；
   - 监听视口 `resize` 与 `screen.width / innerWidth` 比例变化，检测左右半屏对照 AI 窗口（标 `SPLIT_SCREEN_SUSPECTED`）。
3. **防线 ③ 禁止切软件 / 切屏强管控（诚实边界说明）**：
   - **Web 默认层**：开面必须进入 Browser Fullscreen 全屏锁定；一旦触发 `fullscreenchange` 退出全屏、`window.blur` 失焦或 `visibilitychange: hidden` 切标签页，**毫秒级高斯模糊/黑屏遮罩隐藏当前题目并暂停输入**，精确记录离焦时间与累计次数，按蓝图策略分级：`CLEAN` → `WARN`（黄条提醒需重回全屏继续）→ `CRITICAL`（标 `FOCUS_VIOLATION_CRITICAL` 或超限自动收卷）。
   - **诚实技术边界与可选桌面 Kiosk 锁壳**：纯浏览器受操作系统安全沙箱限制，**无法在 OS 底层物理拦截 `Alt+Tab`、`Win` 键、副屏或手机拍照**；因此本模块同步预留可插拔的 **`KioskClientProtocol`**（兼容 Safe Exam Browser / 极简 Tauri 桌面锁壳），当企业要求系统级锁死切软件时可无缝启用。

```mermaid
flowchart LR
    Up["四源弹药合围:\nM5 激活令牌 + M3 疑点/M9 雷同\n+ 开源 git diff + Docker 盲测 Bug + M6 笔记"] --> Guard["三位一体前端防作弊护栏\n禁复制水印 | 输入法与分屏检测 | 全屏防切屏\n(预留可选 KioskClientProtocol)"]
    Guard --> Engine["M7 七层四维立体深挖 (D1..D7)\nPlanner -> Actor(零写权) -> Evaluator(只降不升)"]
    Engine -->|"publish(InterviewAssessmentEnvelope)\n+ emit(interview.completed)"| Down["M8 终审报告 & M10 偏差复盘"]
```
