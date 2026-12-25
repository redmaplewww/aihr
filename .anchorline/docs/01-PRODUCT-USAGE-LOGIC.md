<!-- anchorline-source-sha256: 816300f9d741e238836f4f65549618bbe85b52b7810c90598911a12f3fd93111 -->
<!-- anchorline-doc-sha256: 336246a9679e7479d477456e7e5f456605b6a7a95f85b8936d2864e27b93394a -->
# 01 · 产品维度规范与使用逻辑图解说明 (`PRD-*`)

> **所属项目**：AIHR 模块化智能招聘攻防系统 ｜ **基线状态**：已锁定 (v1.0) ｜ **Revision**：`r5` ｜ **同源渲染**：由 `.anchorline/baseline.json` 自动生成，严禁手改本文档


本文档对应架构流程图 [`../diagrams/project-flowchart.svg`](../diagrams/project-flowchart.svg) 顶层 **L1 产品维度泳道**。任何代码或功能修改若在未获 `AMD-*` 批准的情况下改变了下述已锁定节点的 `usage_logic`（用户操作序列、系统反馈契约或公共入口），均将被审计器判定为 **`UNAPPROVED_USAGE_DRIFT`**。

## `PRD-001` UL-01 九模块有向交接拓扑总台与四段式单模块回放沙盘（v1 · 进行中 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：九模块有向交接拓扑总台与“上游输入→内部步进→下游交接”四段式回放沙盘。
- **通俗详解 (`plain_detail`)**：系统的总控沙盘与交接透视镜：在顶部画布一眼看清 M1..M8 之间谁依赖谁的什么信封、靠什么事件交接；点进任意模块不仅能看它内部怎么一步步走，还能直接看到它从上游接过了什么数据、处理完又把什么信封和事件交给了下游。
- **设计初衷 (`design_rationale`)**：把“内部工作逻辑解耦”与“跨模块显式交接”同时可视化：既能在总台看清整条 M1->M8 交接链，又能单独拎出任一模块喂入上游标准信封验清楚它的输入、内部处理和下游交接物。
- **目标角色与场景**：项目负责人 / 架构验收人 / 协作开发者 — 一屏看懂九模块之间的依赖交接链，并能逐模块透明验收内部工作流与上下游交接物。
- **交互入口面**：九模块交接拓扑与四段式步进演示总台 (/, /studio)
- **受保护公共入口标识**：`GET /studio`, `GET /api/m0/topology`, `GET /api/m0/handoffs/{candidate_id}`, `POST /api/m0/demo/{scenario_id}`
- **明确非目标**：总台外壳本身不硬编码具体岗位业务评分规则，均通过标准模块插件与交接协议动态装配

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 负责人打开 / 或 /studio 总控工作台 | 展示 M1->M8 节点挂载状态及节点间传递的八大标准信封与 7 类 HandoffBus 事件连线 | 全链路有向交接拓扑清晰可见 |
| Step 2 | 点选任意模块并点击内置正/反攻防演示样本按钮 | 同屏展示喂入该模块的上游交接信封、内部逐步守卫耗时，以及写入 EnvelopeDepot 的下游输出信封与级联事件记录 | 单模块内部逻辑与上下游交接边界一次验清 |

### 验收标准 (Acceptance Criteria)

- [ ] 首屏 /studio 清晰展示 M1->M8 有向信封交接拓扑图（含每条交接边传递的 Envelope 名称、触发事件与当前模块挂载状态）
- [ ] 任意模块的演示沙盘统一采用四段式交接透视：左选攻防样本 -> 上看『接收的上游交接信封』 -> 中看『本模块内部工作流步进』 -> 右看『写入 EnvelopeDepot 的输出信封与触发的 HandoffBus 事件』
- [ ] 当下游某模块尚未开发挂载时，交接事件诚实显示 AWAITING_DOWNSTREAM_MODULE 停靠状态，零报错零白屏

## `PRD-002` UL-02 岗位标尺定义、多通道防注入简历投递与双态盲审入仓动线（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：跨 M0+M1+M2 的岗位标尺对齐、防注入投递脱敏与入口自动交接动线。
- **通俗详解 (`plain_detail`)**：串联 M0+M1+M2 的入口业务动线：HR 先配好岗位五维标尺与反套皮字典发布进交接仓；候选人投递或 HR 传 ZIP 包时先核对岗位标尺，再跑乱码隔离、1pt 白字越狱抓捕与双态盲审脱敏——好简历自动发信号交接给 M3 静态验真，坏文件原地停在隔离区等重传。
- **设计初衷 (`design_rationale`)**：招聘入口不是孤立传文件：必须先与 M1 岗位标尺对齐握手，再在入口把坏件隔离、白字注入取证与实名/盲评双视图拆分干净，只把合格盲审信封通过事件总线交接给下游。
- **目标角色与场景**：HR 招聘运营 / 应聘候选人 — 确保每份入库简历都绑定明确岗位标尺、剥离身份偏见、抓出白字注入，并自动安全地交接给初筛验真流水线。
- **交互入口面**：岗位蓝图台 (/studio/m1)、候选人公开投递页 (/apply/:jobSlug) 与采集脱敏台 (/studio/m2)
- **受保护公共入口标识**：`PUT /api/m1/blueprints/{slug}`, `GET /apply/{job_slug}`, `POST /api/m2/public/jobs/{job_slug}/apply`, `POST /api/m2/import`
- **明确非目标**：首期不直连真实企业 HR 邮箱服务器，保留 ImapReadonlyAdapterProtocol 标准扩展口

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | HR 在 /studio/m1 确认默认 AI Agent 蓝图或新建/更新岗位标尺 | 校验五维权重合法后生成新版本 BlueprintSnapshot 写入 M0 EnvelopeDepot 并注册确定性硬门禁端口 | BlueprintSnapshot 在 M0 交接仓就绪 |
| Step 2 | 候选人在 /apply/:jobSlug 提交简历或 HR 在 /studio/m2 批量导入简历/ZIP 包 | 核验岗位存在性后完成解包去重、1pt 白字扫描与双态脱敏，将 ParsedResumeEnvelope 存入交接仓并对 OK 档案发出 resume.parsed 交接信号（乱码件停驻 QUARANTINE_RETRY） | 合格简历自动交接下游，坏件安全停驻隔离区 |

### 验收标准 (Acceptance Criteria)

- [ ] 在 /studio/m1 新建或热更新岗位蓝图时，立即向 M0 EnvelopeDepot 发布新版本 BlueprintSnapshot 并广播 blueprint.published 事件
- [ ] 候选人访问 /apply/:jobSlug 投递或 HR 在 /studio/m2 批量上传单文件/中文名 ZIP 时，M2 必须先经 M0 校验 M1 对应岗位蓝图存在（不存在返回 404/409），绝不收下无标尺归属的孤儿简历
- [ ] M2 完成 1pt 白字越狱扫描与双态脱敏后，将 ParsedResumeEnvelope 写入 M0 EnvelopeDepot；若 parse_status==OK 自动发布 resume.parsed 事件交接 M3，若为损坏乱码件则停驻 QUARANTINE_RETRY 阻断向下游错误交接

## `PRD-003` UL-03 五探针静态验真、双轴四象限算分与灰区批复发函级联流（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：跨 M1..M5 的五探针取证 → 原文引证双轴分流 → 灰区拍板与批复发函级联动线。
- **通俗详解 (`plain_detail`)**：跨 M1+M2+M3+M4+M5 的初筛与安全发函主干动线：简历脱敏入仓后自动触发 M3 五探针验真（查悬浮指标、工程伤疤、年代穿越、LSH 套皮、假代码仓），完毕自动交接 M4 对照原文引号算能力分与真实性账单并落入四象限；准入者与高分可疑灰区者自动交接进 M5——灰区由人拍板、发函核对 M2 真回邮并一键批准后，正式激活专属笔试通行令牌。
- **设计初衷 (`design_rationale`)**：把初筛的三个专业分工模块（M3 纯客观取证 → M4 有引证双轴算分路由 → M5 灰区人工拍板与发函安全闸门）通过 HandoffBus 串成一条自动化但遇险必停的防误杀级联流水线。
- **目标角色与场景**：招聘负责人 / HR 审核员 — 全自动跑完繁重的静态验真与原文核对算分，同时把灰区裁决和对外发信牢牢握在人工安全闸门手里。
- **交互入口面**：静态取证台 (/studio/m3)、双轴四象限分流台 (/studio/m4) 与灰区发函审批箱 (/studio/m5)
- **受保护公共入口标识**：`POST /api/m3/inspect/{candidate_id}`, `POST /api/m4/evaluate/{candidate_id}`, `POST /api/m5/gray-queue/{candidate_id}/decide`, `POST /api/m5/outbox/{outbox_id}/approve`
- **明确非目标**：不在初筛阶段直接判定录用，初筛终点是安全激活笔试令牌并锁定待拷打疑点靶单

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 简历完成 M2 解析入仓（或在 /studio/m3..m4 审阅取证证据卡与四象限算分账单） | HandoffBus 自动驱动 M3 五探针取证与 M4 原文引证双轴算分，将过线与灰区名单交接至 M5（硬淘汰与低匹配归档，503 故障进隔离重试） | 自动级联生成取证台账与四象限双轴分流结论 |
| Step 2 | HR 在 /studio/m5 对灰区候选人拍板放行，并在发函审批箱预览正文后点击“批准并发送” | 校验 M2 回邮合法后投递通知，将 InvitationTokenEnvelope 更新为 SENT 并在同行亮起“打开候选人笔试台”直达入口 | SENT 态笔试签名令牌在交接仓正式激活 |

### 验收标准 (Acceptance Criteria)

- [ ] M3 接过 M2 的盲评简历与 M1 的技术年代字典/套皮库完成五探针取证，将 ForensicLedgerEnvelope（含 HYP-* 疑点种子）写入交接仓并自动触发 M4 双轴算分
- [ ] M4 汇合 M1 Rubric 与硬门禁求值端口、M2 盲评原文（做无真引证强制降档）与 M3 取证账本产出五态 ScoringRouteEnvelope，对 EXAM_ELIGIBLE 与 PAUSED_GRAY_REVIEW 自动交接至 M5
- [ ] M5 汇合 M4 路由结论、M1 outbound_mode 与 M2 IdentityVault.email_verified：灰区档案停驻等待人工一键拍板，无效回邮硬阻断为 BLOCKED_INVALID_EMAIL，合法过线档案经 APPROVAL_GATE 人工批准（或 FULL_AUTO）后签发 SENT 态笔试令牌写入交接仓

## `PRD-004` UL-04 35 分钟三段式诱饵灰盒笔试、准入握手与面试函回流动线（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：跨 M1+M3+M5+M6 的令牌准入握手、三段式诱饵沙箱笔试、供词锁定与面试发函回流动线。
- **通俗详解 (`plain_detail`)**：跨 M0+M1+M3+M5+M6 的实操笔试与回流发函动线：候选人点开 M5 已批准激活的笔试链接，系统结合他简历在 M3 暴露的核心疑点定制一人一卷灰盒排障+容错重构考卷；点击交卷同秒弹出 90 秒弹窗直接追问他刚改的那几行 Diff；判卷过线后自动把结果交接回 M5 生成面试邀约待发函，并把他在笔试里承诺的技术参数锁入交接仓留给下一关面试对质。
- **设计初衷 (`design_rationale`)**：M6 笔试绝不是孤立在线判题器：往前要跟 M5 验激活令牌、跟 M1/M3 拿题包和简历疑点；往后考过了要回流 M5 发面试通知，还要把候选人亲手写下的容错参数锁成呈堂证供交接给 M7 面试官去抓前后矛盾。
- **目标角色与场景**：应聘候选人 / 技术评审官 / HR — 用真代码排障暗桩和 90 秒本人 Diff 追问筛掉 AI 代写，并把过线者的技术供词无缝交接到下一轮面试与发函队列。
- **交互入口面**：候选人 35 分钟三段式笔试台 (/exam/:token) 与笔试交接沙盘 (/studio/m6)
- **受保护公共入口标识**：`GET /exam/{token}`, `POST /api/m6/sessions/{token}/start`, `POST /api/m6/sessions/{token}/run-smoke`, `POST /api/m6/sessions/{token}/submit`, `POST /api/m6/sessions/{token}/submit-defense`
- **明确非目标**：不强制安装客户端或开启摄像头，完全依靠同构变异、表面报错诱饵、净空沙箱与 90s 本人 Diff 追问反代写

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 候选人点击已批准的专属笔试链接 /exam/:token 进入工作台并运行公开冒烟测试 | 经 M0 校验 SENT 态 EXAM 令牌后，结合 M1 题包与 M3 简历疑点加载多文件+故障日志编辑器与模块 B 重构题（零红方术语泄露） | 通过 M5 令牌握手并装填定制同构变异考卷 |
| Step 2 | 候选人完成模块 A 排障与模块 B 方案作答后点击“提交答卷” | 冻结代码提交，精准解析本人改动文件与行号，使用原生 <dialog closedby='none'> 弹出服务端 90 秒倒计时确认追问 | 锁定本人代码并触发服务端 90 秒行级盲测 |
| Step 3 | 提交 90 秒行级追问回答（或倒计时归零自动收卷） | 完成净空沙箱四级判卷与 LockedCommitment 抽取写入交接仓；过线者自动触发 M5 入列面试邀约函（未过线或逾期归档） | 封存笔试信封、锁定供词并自动回流 M5 入列面试待发函 |

### 验收标准 (Acceptance Criteria)

- [ ] 候选人访问 /exam/:token 开考时，M6 必须通过 M0 EnvelopeDepot 与 M5 握手校验 EXAM 令牌处于 SENT 激活态（PENDING_APPROVAL 未批复或跨用途令牌一律返回 409/403 阻断），并读取 M1 题包配置与 M3 最高优疑点主张组装一人一卷考题
- [ ] 在净空环境变量子进程沙箱完成模块 A 四级诱饵判卷、模块 B 简历容错重构参数抽取（固化为 LockedCommitment）及交卷同秒原生 <dialog closedby='none'> 90 秒本人 Diff 行级盲测
- [ ] 完赛封存 ExamAssessmentEnvelope 写入交接仓并发布 exam.graded 事件：若 passed==True 自动回流交接 M5 生成待批复（或自动发送）的 INTERVIEW 面试邀约函，同时将 LockedCommitment 供词锁留在交接仓供 M7 面试对质

## `PRD-005` UL-05 免摄像头红蓝对抗面试、跨材料供词对质与分屏战术雷达动线（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：跨 M1+M3+M5+M6+M7 的免摄像头五级漏斗面试、跨关笔试供词对质与 25s 反提词器动线。
- **通俗详解 (`plain_detail`)**：跨 M0+M1+M3+M5+M6+M7 的多维合围对抗面试动线：校验激活面试令牌后，战术规划器左手拿着候选人简历在 M3 暴露的悬浮指标/假代码行号，右手拿着他刚在 M6 笔试里签字画押的容错参数供词，指挥零写权发问官按五级剥洋葱步步紧逼、抛技术伪命题诱饵，并在发现 5 秒长停顿念稿特征时切入 25 秒短句快问打断；完赛后立即发信号通知 M8 出具终审法庭卷宗。
- **设计初衷 (`design_rationale`)**：红蓝面试最致命的杀招就是“跨关供词锁”：把 M3 抓出的简历水分/假仓库行号和 M6 笔试刚锁死的参数承诺全部汇集到 TacticalPlanner 手里，配合合理谬误诱饵与 25 秒限时快问，无需开摄像头就能让包装客和 AI 提词器自相矛盾崩盘。
- **目标角色与场景**：应聘候选人 / 技术终审官 — 无需摄像头即可打通简历、笔试、面试三关供词锁，彻底问穿包装客与实时 AI 提词器并把过程透明展现在分屏雷达上。
- **交互入口面**：免摄像头混合面试间 (/interview/:token) 与左右分屏红蓝对抗沙盘 (/studio/m7)
- **受保护公共入口标识**：`GET /interview/{token}`, `POST /api/m7/sessions/{token}/start`, `POST /api/m7/sessions/{token}/turn`, `POST /api/m7/sessions/{token}/finish`
- **明确非目标**：绝不要求开启摄像头或采集视频画面，依靠跨阶段供词对质、技术伪命题诱饵与 25s 交互时间窗对抗提词器

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 候选人访问已批复发送的 /interview/:token（或负责人在 /studio/m7 打开左右分屏战术雷达） | 经 M0 校验 SENT 态 INTERVIEW 令牌后，加载简历疑点种子与笔试锁定参数承诺，渲染语音/文字+同屏微白板工作台（含中文输入法 isComposing 保护） | 装配 M1+M3+M6 全套跨关交接弹药并开启免摄像头面试间 |
| Step 2 | 候选人逐轮语音/文字与白板作答直至面试收官 | 同题追击空话、核对笔试供词冲突触发 L5 当面对质、命中提词器遥测亮起 25 秒红条倒计时，右屏雷达同步更新单调核验分曲线 | 完成五级漏斗、诱饵测试、跨材料对质与 25s 快问核证 |
| Step 3 | 结束面试会话 | 将 InterviewAssessmentEnvelope 写入 M0 EnvelopeDepot 并发布 interview.completed 事件触发 M8 终审合成 | 封存面试信封并自动交接 M8 合成终审卷宗 |

### 验收标准 (Acceptance Criteria)

- [ ] 候选人访问 /interview/:token 时，M7 必须经 M0 握手校验 M5 SENT 态 INTERVIEW 令牌，并同时从交接仓拉取 M1 面试剧本、M3 静态疑点台账（HYP-* 与 FAKE_AGENT_STUB 行号）及 M6 笔试信封（LockedCommitment 参数承诺与 SUSPECTED_AI_PROXY_EXAM 标记）
- [ ] 三权分立引擎按五级漏斗推进：空话同题升层不跳题（连续 2 轮锁死 EVADED）、投喂合理谬误诱饵、一旦口述与 M3 代码证据或 M6 笔试锁定参数冲突立即触发 L5_CROSS_ARTIFACT_CONFRONT 点名原话当面对质、检出提词器动力学特征下一轮强制切入 25 秒快问红条打断
- [ ] /studio/m7 左右分屏上帝雷达同屏透视对话流与后台跨模块证据命中状态；面试完结封存 InterviewAssessmentEnvelope 并发布 interview.completed 事件自动交接 M8 合成终审卷宗

## `PRD-006` UL-06 全链路信封汇聚、法庭级三维验真终审卷宗与全局转化漏斗动线（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：跨 M1..M8 全链路信封汇聚的全局闭合漏斗与法庭级三维验真终审卷宗驾驶舱。
- **通俗详解 (`plain_detail`)**：汇聚全系统 M1..M7 所有交接信封的终审汇报驾驶舱：顶部一条完整闭合的全局转化漏斗实时统计每关人数与隔离/灰区/淘汰分布；下方按挤干水分后的核验真分排出终审榜单，点开原生 <dialog> 弹窗即可并排对照“简历里怎么吹的、笔试代码实测怎样、面试五级追问下怎么露馅的”，并附带现成的真人终面追问弹药。
- **设计初衷 (`design_rationale`)**：整个系统的全部耦合交接最终在 M8 汇合变现：把前七个模块接力沉淀下来的所有不可变证据信封对齐成一张法庭级三维供词对质表和闭合漏斗，让老板一屏看清挤掉了多少水分、铁证在哪一行、终面该问哪三句话。
- **目标角色与场景**：项目老板 / 用人部门终审主管 — 两分钟看透每位候选人跨三关的真实实力与前后供词矛盾，拿着铁证与终面弹药高效做出录用决策。
- **交互入口面**：三维验真终审卷宗驾驶舱与全局转化漏斗看板 (/studio/m8)
- **受保护公共入口标识**：`POST /api/m8/synthesize/{candidate_id}`, `GET /api/m8/dossiers`, `GET /api/m8/dossiers/{candidate_id}`, `GET /api/m8/funnel-overview`
- **明确非目标**：不替代线下薪酬谈判与 HR 行政入职系统，专注交付零水分技术验真终审决策卷宗

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 老板打开 /studio/m8 终审驾驶舱（或点播 M8-DEMO-01..03 三类典型全信封链对照样本） | 聚合 M2..M8 交接仓信封实时展示各阶段转化漏斗与异常分支计数，按核验真分排列候选人并直观标注水分挤压差值 | 全链路闭合转化漏斗与挤水分排行总览就绪 |
| Step 2 | 点击任一候选人“查看终审卷宗” | 弹出原生 <dialog> 法庭级卷宗，并排展示简历×笔试×面试三维供词对质矩阵、三大决定性切片与 2~3 条真人终面追问弹药 | 一屏完成三维证据链溯源与终面拍板 |

### 验收标准 (Acceptance Criteria)

- [ ] M8 订阅 exam.graded / interview.completed 事件（同时支持手动触发重算），从 M0 EnvelopeDepot 纯只读汇聚 M1..M7 全部阶段交接信封，自动合成五档终审定性、水分挤压差值 (claimed - verified) 与 AI 协同画像
- [ ] 点击候选人打开原生 <dialog> 法庭级《候选人三维验真终审卷宗》，并排呈现【M2/M3 简历原文主张】×【M3 Git / M6 笔试实测证据】×【M7 面试逼问供词】×【最终裁决】三维对质表、Top-3 决定性攻防切片与 2~3 条真人终面追问弹药
- [ ] 顶部全局转化漏斗实时聚合 M2(入库/乱码隔离) -> M4(双轴过线/灰区/硬淘汰) -> M5(已发函) -> M6(笔试通过) -> M7(面试完赛) -> M8(推荐终面) 全链路闭合人数，对中途止步候选人诚实展示已完成阶段快照零崩溃

