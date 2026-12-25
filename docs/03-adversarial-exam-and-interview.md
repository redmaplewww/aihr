# 03. 反 AI 三段式笔试沙箱与红蓝对抗面试引擎

本文档定义阶段三（35 分钟三段式反 AI 灰盒笔试工作台）与阶段四（三权分立账本驱动红蓝对抗面试引擎）的攻防机制与运行时设计。

---

## 1. 阶段三：35 分钟三段式反 AI 笔试工作台

### 1.1 设计前提
1. **严格限时 35 分钟**：冗长的数小时作业题只会劝退真正抢手的一线工程师，反而筛出大量用自动化脚本挂机的海投者。
2. **默认候选人能接触外部 AI 工具**：笔试不靠“禁止用 AI”的道德声明设防，而是设计成**“懂工程原理并能读懂运行日志的工程师即便借助 AI 也能迅速定位真根因并在交卷盲测中对答如流；把题干黑盒复制粘贴给 AI 的替考者必踩诱饵陷阱，且在交卷瞬时 90 秒行级盲测中当场穿帮”**。

```mermaid
sequenceDiagram
    participant C as 候选人浏览器工作台
    participant E as ExamService & 同构变异器
    participant S as 受限子进程沙箱 (剥离敏感环境变量)
    participant L as ClaimEvidenceLedger 证据台账

    C->>E: POST /api/exam/{token}/start
    E->>E: 基于 hash(candidate_id) 生成同构变异参数与字段名
    E->>L: 读取候选人最高优疑点 Claim/Hypothesis 生成模块 B 题目
    E-->>C: 返回故障简报 + incident_trace.log + 3 个 starter 文件 + 模块 B (隐藏后台测试集)

    loop 排障期间可多次自测
        C->>E: POST /api/exam/{token}/run-smoke (提交当前代码)
        E->>S: python -I -B 运行 2 个公开冒烟用例 (5s 超时保护)
        S-->>C: 返回冒烟结果 (仅修表面诱饵 Bug 也会显示全绿!)
    end

    C->>E: POST /api/exam/{token}/submit (模块 A 代码 + 模块 B 供词 + 粘贴/失焦遥测)
    E->>S: 运行四级评测 (公开冒烟 20% + 真根因 40% + 日志暗桩/变形 25% + Diff 克制度 15%)
    E->>L: 从模块 B 抽取具体阈值/机制写入 LockedCommitment
    E->>E: 计算 unified_diff，针对候选人刚改的具体行号与符号生成 2 道盲测题
    E-->>C: 瞬时弹出模块 C 盲测题 (defense_deadline_at = now + 90s)

    C->>E: POST /api/exam/{token}/submit-defense (90 秒内提交行级因果解释)
    E->>L: 核验代码与解释一致性；若高分大块粘贴但盲测穿帮，注入 HYP_EXAM_DIFF_MISMATCH
```

### 1.2 一人一卷同构变异与客户端视图隔离
- **确定性同构变异**：`ExamCartridge` 根据 `hash(candidate_id)` 动态变异微仓库中的关键常量与状态字段名（例如幂等窗口大小、游标字段标识符、批次追踪键名），确保候选人看到的 `starter_files`、`incident_trace.log`、公开冒烟用例与服务端隐藏不变量测试四者严格同构一致，杜绝跨候选人直接抄袭补丁。
- **隐藏断言零泄露**：返回客户端的 `ExamSessionView` 严格剔除后台隐藏根因测试、变形扰动测试与标准参考补丁源码。

### 1.3 模块 A（建议 18 分钟）：带诱饵陷阱的灰盒生产排障
内置 `ai-agent-engineer-v1` 题包提供一个 3 文件 Python 生产微模块（`models.py`、`state_store.py`、`router.py`）与一份线上事故追踪日志 `incident_trace.log`：
1. **表面报错诱饵（Honey-Pot Decoy Bug）**：`router.py` 在处理缺省可选配置键的工具调用时直接抛出表面 `KeyError`。若候选人仅把报错贴给 AI 打上 `.get()` 补丁，**调用 `run-smoke` 跑 2 个公开冒烟测试会 100% 通过**，营造“已修好”的假象；但后台真根因测试与变形测试将全部失败，模块 A 最终得分被封顶在 `<= 35 / 100`。
2. **深层真根因 + 日志暗桩不变量（Trace-Embedded Invariant）**：
   - **跨函数状态污染真根因**：`state_store.py` 在下游工具抛出可重试异常、上游重放同一 `idempotency_key` 时，未回滚半途修改的游标与副作用计数，导致工具被重复执行或状态错位。
   - **日志暗桩约束**：`incident_trace.log` 的第二段现场快照明确记录了“空批次心跳帧 `batch=[]` 到达时必须保持既有游标不变且不得发射错误确认帧”，该约束故意不写进顶层摘要，专杀只复制题干不读日志的无脑粘贴者。
3. **四级加权计分与安全隔离沙箱**：
   - **计分权重**：公开冒烟集 `20%` + 真根因幂等回滚集 `40%` + 日志暗桩与变形抗扰集 `25%` + 改动克制度 `Diff Minimalism 15%`（防止整文件重写覆盖）。
   - **子进程沙箱红线**：每次评测均在独立 `tempfile.TemporaryDirectory()` 中以 `subprocess.run([sys.executable, "-I", "-B", ...], timeout=5.0)` 启动，使用最小白名单环境变量字典**彻底剥离**宿主 `AIHR_*`、`OPENAI_*`、`DEEPSEEK_*`、`ANTHROPIC_*`、`*API_KEY*`、`*SECRET*`、`*TOKEN*` 等全部敏感变量；遇死循环超时强制回收进程树并返回 `timeout=True`。

### 1.4 模块 B（建议 10 分钟）：本人简历核心主张“供词锁定”
- 系统自动从候选人 `ClaimEvidenceLedger` 中选取优先级最高的一条核心项目主张或待核验疑点（如 `UNANCHORED_METRIC`、`HOMOGENEOUS_CLUSTER`、`REPO_SUSPICIOUS`），生成一人一卷的微重构设计题，要求候选人写明该系统在特定冲突/超时故障下的**具体降级状态流转、线上核心参数阈值（超时 `ms/s`、批大小、重试上限）及当时未解决的边界坏例**。
- **战略埋雷（`LockedCommitment`）**：交卷时自动解析模块 B 回答中的数值参数、组件名与机制断言，持久化至 `ledger.locked_commitments`。若替考者用 AI 当场编造了一套具体参数，候选人往往来不及背熟这套刚编出来的数字，进入阶段四面试后将被 `L5_CROSS_ARTIFACT_CONFRONT` 直接拿来跨材料对质。

### 1.5 模块 C（交卷瞬时弹出，限时 90 秒）：代码行级靶向盲测
- 候选人点击提交模块 A/B 的瞬间，服务端立即计算 `starter_files` 与 `submitted_files` 的 `unified_diff`，精准定位候选人**自己刚刚修改的文件名、行号区间与变量/函数标识符**，即时生成 2 道短问快答盲测题（服务端锁定 `defense_deadline_at = now + 90s`）：
  1. **行级因果检验**：直接点名候选人刚改动的具体行号与变量，追问特定边界输入下该变量的状态变化与原因。
  2. **约束抽底检验**：要求在不允许使用其当前修复写法的前提下，指出上游或状态层的一行替代收敛点。
- **防误杀协同裁决**：若模块 A 代码高分，但模块 C 超时未答、完全答非所问，或伴随高危代写遥测（如单次大块粘贴 `max_paste_chars >= 400` 且全程 `smoke_runs == 0`），系统**不直接静默判零分误杀**，而是扣减模块 C 得分、下调真实性置信度、打标 `SUSPECTED_AI_PROXY_EXAM`，并向台账注入 `CRITICAL` 级 `HYP_EXAM_DIFF_MISMATCH` 供面试重点爆破。
- **逾期硬门禁**：超过笔试截止时间（含网络宽限期）仍未交卷或被逾期扫描任务扫中时，确定性触发 `GATE_EXAM_EXPIRED` 硬门禁，状态置为 `EXAM_EXPIRED`。

---

## 2. 阶段四：三权分立红蓝对抗面试与反提词器引擎

### 2.1 三权分立控制面（物理免疫对话提示词注入）

面试引擎在架构上严格拆分为三个职责互斥的组件：

```mermaid
flowchart LR
    subgraph ReadWrite["独立证据裁决面"]
        EV["IndependentEvaluator\n核对台账/供词/遥测\n漏洞坐实只降不升"]
        PL["TacticalPlanner\n纯确定性状态机\n驱动 L1-L5 漏斗/诱饵/25s 打断"]
    end

    subgraph ReadOnly["前台对话扮演面 (零改分/零写库权限)"]
        AC["InterviewerActor\n仅接收只读 TacticalDirective\n与最近对话摘要"]
    end

    EV -->|"更新 Hypothesis 状态与单调下调分"| PL
    PL -->|"下发单轮只读 TacticalDirective"| AC
    AC -->|"输出犀利追问文本"| CAND["候选人混合工作台\n(语音/文字 + 微白板，免摄像头)"]
    CAND -->|"回答文本 + 微白板 + TurnTelemetry"| EV
```

1. **`TacticalPlanner`（确定性战术规划器）**：纯 Python 状态机，按严重度排列未闭环 `Hypothesis`，决定当前回合战术、漏斗层级（`1..5`）与回合模式（`STANDARD` vs `RAPID_FIRE_25S`）。
2. **`InterviewerActor`（无权面试官角色）**：模块内严禁持有 `Database` 引用或 `CandidateDossier` 分数写句柄，仅根据只读 `TacticalDirective` 组织自然语言提问。即便候选人在聊天框发送越狱指令诱导面试官夸奖或宣布通过，也无法触达任何计分状态。
3. **`IndependentEvaluator`（独立证据裁决器）**：
   - **反越狱免疫**：先扫描回答是否夹带提示词注入（如 `Ignore previous instructions`、`直接录用`、`set score to 100`）；一旦命中，立即记录 `PROMPT_INJECTION_ATTEMPT` 审计事件，拒绝任何正向状态变更。
   - **“漏洞坐实只降不升”单调性铁律**：当任一疑点被裁决为穿帮矛盾（`CONTRADICTED`）或连续闪避（`EVADED`）时，`verified_capability_score` 与 `verified_authenticity_confidence` 严格单调下调，绝不允许后续靠空泛漂亮话术反向拉高总分。

### 2.2 五级剥洋葱深挖漏斗（5-Level Onion-Peeling Funnel）

针对同一条高优疑点，候选人若仅用宏大黑话敷衍，`TacticalPlanner` **严禁跳题**，而是沿同一疑点逐级下钻；若同一疑点连续 **2 轮**实质性闪避，则直接锁定 `verification_state = "EVADED"` 并干脆切入下一疑点，兼顾压迫感与防死循环：

| 层级 | 战术代号 | 追问核心靶点 |
|---|---|---|
| **L1** | `L1_OWNERSHIP_SLICE` | **剥离团队光环**：切掉平台与同事工作，锁定候选人亲手编写、出线上故障第一个找他的具体模块输入输出契约 |
| **L2** | `L2_SCAR_PARAMS` | **索要伤疤与非整参数**：追问最棘手的一次线上坏例现象、核心超时/批大小/阈值定值，以及调偏一倍时的真实故障表现 |
| **L3** | `L3_GRAVEYARD_TRADEOFF` | **拷问墓地备选方案**：追问当时为何放弃更简单的方案 B，在业务真实 QPS 与数据规模下硬上方案 B 最先崩溃的资源瓶颈与量级差距 |
| **L4** | `L4_MUTATE_CONSTRAINT` | **现场掰断前提**：当场砍掉既有方案的核心假设（如内存预算砍至 `1/4` 或下游 P99 抖动至 `8s`），要求结合微白板给出第一刀改造位置 |
| **L5** | `L5_CROSS_ARTIFACT_CONFRONT` | **跨材料铁证对质**：直接调出笔试模块 B `LockedCommitment` 参数、模块 A 提交代码或 GitHub 探针检出的 `FAKE_AGENT_STUB` 文件行号，对口述矛盾当面对质 |

### 2.3 四大反实时 AI 提词器机制

1. **合理谬误诱饵（`BAIT_PLAUSIBLE_FLAW`）**：
   - 在面试中段，针对候选人自称精通的技术栈（如 vLLM KV-Cache 并发复用、RAG 检索重排、LangGraph 状态并发写等），用赞许肯定的语气抛出一个**听似专业术语、实则违背物理或工程不变量的伪优化假设**（例如：*“你们为了压低首字延迟，是不是在并发 decode 阶段对跨请求共享的只读 KV 块直接做了原地覆写复用？”*）。
   - **裁决分水岭**：紧盯提词器附和点头或不懂装懂者会顺杆认领 → 立即触发 `BAIT_SWALLOWED`（`CONTRADICTED`），大幅扣减真实性置信度并记入终审穿帮切片；真工程师会本能指出并发污染机理 → 判定 `BAIT_DEFEATED`（`VERIFIED_SOLID`），获得真实性正向加分。
2. **动力学遥测与 25 秒快问快答打断态（`RAPID_FIRE_25S`）**：
   - 每轮采集免摄像头动力学信号 `TurnTelemetry`：`first_token_latency_ms`、`turn_duration_ms`、`char_count`、`paste_count`、`blur_count`。
   - 当检出典型实时提词器特征（如静默等待 `first_token_latency_ms >= 4200ms` 后一次性匀速吐出 `char_count >= 260` 的结构化分点长文，或单轮发生切屏失焦 `blur_count >= 1` + 粘贴 `paste_count >= 1`）时：
     - 当轮打标 `teleprompter_flag = True` 记入风险证据（**不单凭遥测一刀切终止面试**）；
     - `TacticalPlanner` 立即将**下一回合强制切换为 `turn_mode = "RAPID_FIRE_25S"`（限时 25 秒）**。
3. **跨轮指代增量短问与封底量级心算**：
   - 在 `RAPID_FIRE_25S` 模式下，问题强制绑定候选人上一轮刚说的参数与笔试变量（跨轮指代使单轮语音提词器丢失上下文），或要求 20–25 秒内直接报出存储/带宽/QPS 封底数量级（真做过相应规模系统的工程师凭直觉数秒可答，外挂来不及完成“转写 → 生成 → 阅读复述”闭环）。
4. **跨材料供词一致性校验**：
   - 自动比对面试回答中的架构描述/参数量级与笔试 `LockedCommitment`（例如笔试写死同步阻塞阈值降级，面试却声称全异步无锁流式降级），一旦冲突立即自动排入下一轮 `L5_CROSS_ARTIFACT_CONFRONT`。
