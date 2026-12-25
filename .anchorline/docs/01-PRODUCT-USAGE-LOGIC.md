<!-- anchorline-source-sha256: 5a28f107f77b5e0a80f091e6cdab0b01cfc52069809b4b02540abbc05350c438 -->
<!-- anchorline-doc-sha256: acfb7d4682c024b893c7abc96097f57abdc96e6a539109cb3d5d8085201dc02c -->
# 01 · 产品维度规范与使用逻辑图解说明 (`PRD-*`)

> **所属项目**：AIHR 模块化智能招聘攻防系统 ｜ **基线状态**：已锁定 (v1.0) ｜ **Revision**：`r14` ｜ **同源渲染**：由 `.anchorline/baseline.json` 自动生成，严禁手改本文档


本文档对应架构流程图 [`../diagrams/project-flowchart.svg`](../diagrams/project-flowchart.svg) 顶层 **L1 产品维度泳道**。任何代码或功能修改若在未获 `AMD-*` 批准的情况下改变了下述已锁定节点的 `usage_logic`（用户操作序列、系统反馈契约或公共入口），均将被审计器判定为 **`UNAPPROVED_USAGE_DRIFT`**。

## `PRD-000` M0 微内核契约总线与模块化工作流演示总台（v1 · 进行中 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：九模块拓扑总控台、八大冻结信封总线与三栏工作流步进回放底座。
- **通俗详解 (`plain_detail`)**：为负责人提供一目了然的九模块架构拓扑总台与标准化三栏步进演示底座：不仅从物理上锁死 8 大跨模块只读信封，还让每个模块在开发完当天就能点开看流程图、点按钮回放正反面真实案例。
- **设计初衷 (`design_rationale`)**：解决此前“全挤在一块看不到工作流程也没有演示”的核心痛点，把八大冻结信封与三栏可视化步进沙盘做成统一底座。
- **目标角色与场景**：项目总控 / 架构师 / 验收负责人 — 清晰掌控九模块解耦边界，无需翻代码即可在浏览器逐节点审阅每个模块的工作流程与正反例运行效果。
- **交互入口面**：Web 工作流拓扑与模块演示总台 (/, /studio)
- **受保护公共入口标识**：`GET /studio`, `GET /api/m0/health`, `GET /api/m0/topology`, `POST /api/m0/demo/{scenario_id}`
- **明确非目标**：M0 不包含任何具体岗位评分、笔试判题或面试对话业务逻辑

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 负责人访问 / 或 /studio 打开 AIHR 招聘工作流总台 | 首屏顶部展示 M1->M8 有向流水线节点卡、上下游信封连线与真实挂载状态（已就绪 / 待下发开发） | 九模块拓扑总台就绪 |
| Step 2 | 点击任意模块节点卡切换下方工作区 | 默认展开“工作流演示沙盘”页签，左栏列出内置正/反攻防样本按钮；若点击未开发模块则优雅展示契约说明零报错 | 进入三栏工作流步进沙盘 |
| Step 3 | 点击左栏任一演示样本按钮（如 M0-DEMO-01..03）触发回放 | 中栏按步骤高亮每关输入、判定守卫与耗时，右栏格式化展示最终吐出的只读 Envelope JSON 快照 | 完成单模块可视化流程验收 |

### 验收标准 (Acceptance Criteria)

- [ ] 打开 /studio 可直观查看 M0..M8 九模块拓扑卡片、输入输出信封连线与当前真实挂载状态
- [ ] 点击任意已就绪模块可进入统一三栏步进回放器（左选预置样本、中看步进耗时与守卫、右看只读信封 JSON）并一键回放 M0-DEMO-01..03
- [ ] 模块表前缀违规或信封原地修改在内核门禁中 100% 报错拦截

## `PRD-001` M1 可插拔岗位蓝图与确定性硬门禁规则中心（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：可热替换岗位画像蓝图（BlueprintSnapshot）与确定性硬门禁中心。
- **通俗详解 (`plain_detail`)**：透明展示并热配置岗位五维行为锚点、技术首发年代对照表、反套皮母版与确定性硬淘汰标尺，支持一键新建替换岗位并回放 M1-DEMO-01..03。
- **设计初衷 (`design_rationale`)**：首期打透 AI Agent 岗位标尺，同时通过 BlueprintSnapshot 与 HardGateRegistry 解耦，未来扩岗位零改核心引擎。
- **目标角色与场景**：HR / 招聘负责人 — 透明定义岗位评测标尺与硬淘汰红线，并验证底座随时可零代码扩展新岗位。
- **交互入口面**：岗位蓝图工作台与硬门禁沙盘 (/studio/m1)
- **受保护公共入口标识**：`GET /api/m1/blueprints`, `PUT /api/m1/blueprints/{slug}`, `POST /api/m1/hard-gates/dry-run`, `POST /api/m1/demos/{scenario_id}`
- **明确非目标**：首期不做复杂拖拽式规则画布，采用经过严格权重校验的结构化蓝图表单与试算器

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 在 /studio/m1 选择 AI Agent 研发工程师岗位蓝图 | 完整展示 5 个评分维度权重、0~3 级行为锚点、技术发布年代字典与反套皮教程模板库 | 岗位标尺透视展开 |
| Step 2 | 修改发函模式/阈值或打开原生 <dialog> 新建可替换岗位蓝图并保存 | 校验维度权重合法后持久化并自动递增蓝图版本 v1 -> v2（非法权重返回明确中文提示） | 新版本 BlueprintSnapshot 持久化落库 |
| Step 3 | 在演示沙盘运行 M1-DEMO-01..03 或硬门禁试算器 | 步进展示白字注入命中 GATE_PROMPT_INJECTION 硬阻断，而仅含同质化特征返回 hits=[] 零误杀放行 | 确认硬淘汰边界零误杀 |

### 验收标准 (Acceptance Criteria)

- [ ] 内置完整的 ai-agent-engineer BlueprintSnapshot(v1)（5 个 0~3 级行为锚点评分维度、技术首发年代字典、反套皮教程模板库）
- [ ] 支持在线修改发函模式（APPROVAL_GATE / FULL_AUTO）与阈值自动递增版本号，并通过原生 <dialog> 新建可替换岗位蓝图
- [ ] 确定性硬门禁仅在客观事实违规时返回 HardGateHit，教程同质化等启发式特征在 dry-run 中零误杀放行

## `PRD-002` M2 双通道简历采集、防注入解析与双态脱敏工作台（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：双通道简历投递导入、1pt 白字反注入、坏件隔离与双态盲评脱敏工作台。
- **通俗详解 (`plain_detail`)**：提供候选人公开网页投递与 HR 批量/ZIP 导入双通道，在四步可视化流水线中完成幂等核验、乱码隔离保护、1pt 白字越狱抓包及实名/盲评双栏脱敏对照，产出 ParsedResumeEnvelope。
- **设计初衷 (`design_rationale`)**：无需企业邮箱即可通过公开投递+ZIP 导入双通道跑通采集，并把坏件隔离、隐藏白字反注入与盲评脱敏一次性收口在入口。
- **目标角色与场景**：应聘候选人 / HR 运营 — 零门槛收集多格式简历，当场抓出隐藏白字越狱，确保坏件不误判、盲评不带偏见。
- **交互入口面**：候选人公开投递端 (/apply/:jobSlug) 与防注入/脱敏工作室 (/studio/m2)
- **受保护公共入口标识**：`GET /apply/{job_slug}`, `POST /api/m2/public/jobs/{job_slug}/apply`, `POST /api/m2/import`, `POST /api/m2/demos/{scenario_id}`
- **明确非目标**：首期不直连真实企业 HR 生产邮箱，预留 ImapReadonlyAdapterProtocol 标准只读增量同步协议

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 候选人在 /apply/:jobSlug 投递简历，或 HR 在 /studio/m2 上传多文件 / 中文名 ZIP 包 | 执行 SHA-256 幂等判重、乱码熵检测与隐藏层 1pt 白字越狱扫描，损坏件单独隔离进 QUARANTINE_RETRY | 文件进入四步解析管线 |
| Step 2 | 点击任意已解析档案打开双栏脱敏前后对照视图（或回放 M2-DEMO-01..04） | 左栏展示 IdentityVault 与邮箱原文逐字核验结论，右栏展示抹除姓名手机年龄但保留年月与仓库 URL 的 BlindEvalView | 封存 ParsedResumeEnvelope |

### 验收标准 (Acceptance Criteria)

- [ ] 候选人可通过 /apply/:jobSlug 公开投递，HR 可在 /studio/m2 上传多文件或 GBK 中文名 ZIP 批量导入且按同岗 SHA-256 幂等去重
- [ ] 损坏 PDF 或 PUA 乱码流自动转入 parse_status=QUARANTINE_RETRY 隔离待重传，混装 ZIP 中单文件故障不影响其余正常简历
- [ ] 精准揪出 PDF 1pt 白字 / HTML display:none 越狱指令记入 tampering_signals[]；双栏对照展示 IdentityVault（含回邮逐字核验）与 BlindEvalView（抹除姓名手机年龄、保留年月与仓库 URL）

## `PRD-003` M3 五探针静态真实性取证与真伪简历对照工作台（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：指标含水量、工程伤疤、年代穿越、LSH 反套皮与 AST 假仓库五重取证台。
- **通俗详解 (`plain_detail`)**：依次点亮指标含水量拆解、五锚点工程伤疤、时空年代穿越（如 2023 结项却写 MCP）、LSH 换壳教程碰撞与代码仓 AST 假 Agent 行号定位五枚探针，输出 ForensicLedgerEnvelope 与待拷打种子清单。
- **设计初衷 (`design_rationale`)**：用五把确定性手术刀对盲评简历和代码仓做静态法医验真，不误杀但把每一处包装水分都变成下游有据可查的追问靶标。
- **目标角色与场景**：招聘审核员 / 技术面试架构师 — 一眼看穿简历里的悬浮水分、年代穿越和空壳代码仓，并自动提炼出精准追问弹药。
- **交互入口面**：五探针静态验真工作台与真伪对照沙盘 (/studio/m3)
- **受保护公共入口标识**：`POST /api/m3/inspect/{candidate_id}`, `POST /api/m3/inspect-adhoc`, `GET /api/m3/ledgers/{candidate_id}`, `POST /api/m3/demos/{scenario_id}`
- **明确非目标**：不访问任何未授权私密代码库，仓库探针仅针对公开或离线受控检出的代码树做只读提交历史与 AST 扫描

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 在 /studio/m3 选择 M2 盲评档案、粘贴即时测试段落或一键点击 M3-DEMO-01..03 | 顶部依次点亮指标含水量、工程伤疤、时空穿越、LSH 反套皮、代码仓 AST 五个探针节点 | 五探针步进扫描完成 |
| Step 2 | 逐卡审阅静态取证证据面板 | 高亮呈现三色量化指标、年代穿越年月对照、套皮重合词元、假 Agent 源码文件:行号及自动生成的初始追问疑点清单 | 封存 ForensicLedgerEnvelope 与 HYP-* 追问种子 |

### 验收标准 (Acceptance Criteria)

- [ ] 五探针流水线完整可视化：① 指标含水量三色标注（带基线硬核指标 vs 悬浮百分比） → ② 五锚点工程伤疤雷达 → ③ 履历重叠与技术年代穿越 → ④ 64-perm LSH 反套皮聚类 → ⑤ 代码仓提交熵与 AST 假 Agent 行号定位
- [ ] 对悬浮百分比、缺伤疤黑话、年代穿越、换壳教程项目与单次 commit 静态字典假 Agent 自动生成带精确证据锚点的 HYP-* 初始追问种子
- [ ] /studio/m3 支持一键回放 M3-DEMO-01..03（含在临时目录实时构造真假两个本地 Git 仓库跑 AST 对比取证）

## `PRD-004` M4 双轴四象限证据链算分与防误杀分流工作台（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：原文引证强校验能力算分、真实性加减账单与双轴四象限防误杀分流台。
- **通俗详解 (`plain_detail`)**：在双轴四象限画布上直观呈现所有候选人分布，点击任一点位即可查看带原文引号校验的能力维度表与逐笔加减的真实性流水账，输出五态防误杀 ScoringRouteEnvelope。
- **设计初衷 (`design_rationale`)**：用“无原文引号不准给高分”锁死大模型幻觉，用“能力×真实性”正交四象限把高分可疑者精准拦进灰区而非误杀或盲放。
- **目标角色与场景**：招聘负责人 / HR 审核员 — 告别拍脑袋黑盒总分，看清每一分背后的原文引号和水分扣减账单，零误杀完成初筛分流。
- **交互入口面**：双轴四象限算分工作台与防误杀分流沙盘 (/studio/m4)
- **受保护公共入口标识**：`POST /api/m4/evaluate/{candidate_id}`, `GET /api/m4/routes`, `GET /api/m4/routes/{candidate_id}`, `POST /api/m4/demos/{scenario_id}`
- **明确非目标**：初筛算分只负责证据锚定与分流准入，不替代后续实操笔试与对抗面试做终审定级

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 触发候选人双轴评估或在 /studio/m4 运行 M4-DEMO-01..03 | 在 Capability × Authenticity 四象限图展示准入笔试、灰区待审、低匹配归档，并在侧栏展示硬门禁拦截与 503 隔离待重试 | 产出五态 ScoringRouteEnvelope 并落位四象限画布 |
| Step 2 | 点击画布上任意候选人点位查看算分账单 | 展开 5 维原文引证表（高亮缺真引证自动降档项）与真实性加减分逐笔流水账 | 完成透明算分核查 |

### 验收标准 (Acceptance Criteria)

- [ ] 能力分（0-100）逐维绑定简历原文引号 evidence_quote；若模型给出高档位但引证不在原文中，运行时强制降回 effective_level=1 并高亮提示
- [ ] 真实性置信度（0-100%）提供逐笔加减分透明流水账（哪项工程伤疤加分、哪项时空穿越扣分清清楚楚），在四象限画布上正交展示 Capability × Authenticity
- [ ] 严格执行五态防误杀路由：EXAM_ELIGIBLE、PAUSED_GRAY_REVIEW（高能低信进灰区绝不一票归零）、HARD_REJECTED、ARCHIVED_LOW_FIT、QUARANTINE_RETRY（网关 503/超时必进隔离重试）

## `PRD-005` M5 灰区拍板台、发函安全审批箱与专属令牌工作台（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：灰区一键拍板、半自动/全自动发函安全审批箱与已批复考核直达台。
- **通俗详解 (`plain_detail`)**：管理高分存疑候选人的灰区拍板与笔试/面试发函安全审批箱：支持原生 <dialog> 预览信件正文、拦截无效回邮、控制半自动/全自动外发，并在已发送行直接提供跳转候选人笔试台与面试间的快捷测试入口。
- **设计初衷 (`design_rationale`)**：把灰区拍板和发函闸门放在同一道人工可控防线上：既堵死幻觉邮箱误发和未批复抢跑，又提供免配真实邮箱即可一键跳转实测的本地发件箱直达能力。
- **目标角色与场景**：HR 运营 / 招聘负责人 — 把控每一封外发考核通知的安全闸门，同时免配企业邮箱也能一键跳进候选人视角验证全流程。
- **交互入口面**：灰区拍板台、发函安全审批箱与直达链接沙盘 (/studio/m5)
- **受保护公共入口标识**：`GET /api/m5/gray-queue`, `POST /api/m5/gray-queue/{candidate_id}/decide`, `GET /api/m5/outbox`, `POST /api/m5/outbox/{outbox_id}/approve`, `POST /api/m5/demos/{scenario_id}`
- **明确非目标**：不耦合营销邮件系统，专注考核邀约安全批复、HMAC 用途隔离令牌签发与本地/SMTP 双传输切换

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 过线候选人自动入箱，或 HR 在 /studio/m5 灰区队列点击“批准发笔试函验真” | 若回邮未逐字核验则标为 BLOCKED_INVALID_EMAIL；合法回邮在 APPROVAL_GATE 下进入 PENDING_APPROVAL 保护态 | 生成待批复发函记录（或硬阻断无效回邮） |
| Step 2 | HR 打开原生 <dialog> 预览信件正文无误后点击“批准并发送”（或回放 M5-DEMO-01..03） | 投递通知并将状态置为 SENT，同行立即亮起“打开候选人笔试台 / 面试间”快捷测试入口 | SENT 态专属签名令牌正式激活 |

### 验收标准 (Acceptance Criteria)

- [ ] 集中承接 PAUSED_GRAY_REVIEW 灰区队列，支持负责人审阅疑点后一键拍板“批准发笔试函验真”或“淘汰归档”
- [ ] 发函审批箱默认启用 APPROVAL_GATE（未批准前专属链接处于未激活保护态，下游开考请求必回 409），批准发送后立即激活并亮起本地一键打开候选人笔试台/面试间快捷入口；同时支持按岗位切换 FULL_AUTO
- [ ] email_verified=False 的档案自动置为 BLOCKED_INVALID_EMAIL 硬阻断外发，严禁使用猜测邮箱投递

## `PRD-006` M6 35 分钟三段式反 AI 灰盒笔试台与隔离沙箱沙盘（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：一人一卷诱饵灰盒排障、供词锁定微重构与交卷 90 秒本人 Diff 盲测台。
- **通俗详解 (`plain_detail`)**：候选人端提供免安装多文件+故障日志排障工作台与交卷瞬间 90 秒原生 <dialog> 本人 Diff 行级追问；验收端在 /studio/m6 内置真实调用子进程沙箱的 M6-DEMO-01..03，直观回放同构变异、AI 踩表面诱饵只得 20 分与 90 秒盲测穿帮全过程。
- **设计初衷 (`design_rationale`)**：一人一卷防泄题、表面报错诱饵专治不看日志盲粘 AI、模块 B 锁死个人容错参数供面试对质、交卷瞬间 90 秒问他自己刚改的那几行 Diff 让替考当场穿帮。
- **目标角色与场景**：应聘候选人 / 技术评审官 — 免摄像头免装插件，用多文件日志诱饵与交卷 90 秒本人 Diff 快问筛出真正懂代码的工程师。
- **交互入口面**：候选人 35 分钟三段式笔试台 (/exam/:token) 与红蓝诱饵攻防沙盘 (/studio/m6)
- **受保护公共入口标识**：`GET /exam/{token}`, `POST /api/m6/sessions/{token}/start`, `POST /api/m6/sessions/{token}/run-smoke`, `POST /api/m6/sessions/{token}/submit`, `POST /api/m6/sessions/{token}/submit-defense`, `POST /api/m6/demos/{scenario_id}`
- **明确非目标**：不要求候选人安装任何本地软件、录屏扩展或打开摄像头

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 候选人打开已激活的 /exam/:token 修改灰盒代码、点击“运行公开测试”并填写生产容错方案 | 加载一人一卷同构变异的多文件/故障日志编辑器与模块 B 作答区，净空子进程沙箱实时返回公开测试结果 | 进入 IN_PROGRESS 在线排障与容错重构态 |
| Step 2 | 候选人点击“提交答卷”主按钮 | 服务端即时冻结代码并使用原生 <dialog closedby='none'> 弹出高亮本人改动行号的 90 秒倒计时追问卡 | 进入 AWAITING_DEFENSE 90 秒本人 Diff 行级追问态 |
| Step 3 | 候选人在 90 秒内提交行级追问回答（或倒计时归零自动交卷） | 完成四级隐藏测试集判卷、抽取 locked_commitments[] 供词参数并标记替考风险（/studio/m6 可一键回放 M6-DEMO-01..03） | 封存 ExamAssessmentEnvelope |

### 验收标准 (Acceptance Criteria)

- [ ] 一人一卷同构变异 35 分钟多文件/日志页签灰盒排障（模块 A）+ 本人项目生产容错方案重构与供词参数锁定（模块 B）+ 点击交卷瞬间弹出原生 <dialog closedby='none'> 的 90 秒本人 Diff 行级追问（模块 C）
- [ ] IsolatedPythonSandbox 以白名单净空环境变量启动独立临时子进程并支持超时强杀进程树；公开冒烟测试放过“仅修表面报错诱饵”，正式四级判卷精准识破表面诱饵补丁与无脑大块粘贴替考
- [ ] 全程严格采用服务端时钟（零客户端时间戳信任）判定 35min / 90s 超时与 GATE_EXAM_EXPIRED，且候选人端零红方术语泄漏

## `PRD-007` M7 免摄像头混合面试间与左右分屏红蓝对抗工作台（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：免摄像头混合面试间与左右分屏五级漏斗/诱饵/25s反提词器对抗沙盘。
- **通俗详解 (`plain_detail`)**：候选人端为免摄像头语音/文字+微白板混合面试间；验收端在 /studio/m7 提供左右分屏上帝视角雷达，可逐轮步进回放 M7-DEMO-01..03（黑话剥洋葱锁死 EVADED、合理谬误诱饵+笔试 500ms 供词对质打脸、5.2s 提词器特征触发 25s 快问打断与越狱免疫）。
- **设计初衷 (`design_rationale`)**：不仅用三权分立+合理谬误诱饵+笔试供词对质+25秒打断在免摄像头下问穿包装客与 AI 提词器，更通过 /studio/m7 左右分屏上帝战术雷达让负责人把后台每一步攻防看个通透。
- **目标角色与场景**：应聘候选人 / 招聘终审负责人 — 不开摄像头也能彻底击穿注水简历与实时 AI 提词器，并在分屏雷达上把后台每一步攻防策略看得一清二楚。
- **交互入口面**：免摄像头混合面试间 (/interview/:token) 与左右分屏红蓝对抗沙盘 (/studio/m7)
- **受保护公共入口标识**：`GET /interview/{token}`, `POST /api/m7/sessions/{token}/start`, `POST /api/m7/sessions/{token}/turn`, `POST /api/m7/sessions/{token}/finish`, `POST /api/m7/demos/{scenario_id}`
- **明确非目标**：绝不要求开启摄像头或采集人脸画面，专注技术逻辑剥洋葱、跨材料供词锁与交互时间窗对抗

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 候选人在免摄像头面试间 (/interview/:token) 用语音或文字配合微白板作答 | TacticalPlanner 按 L1..L5 驱动 Actor 追问（空话不跳题、投喂合理谬误诱饵、比对笔试供词）；若检出提词器动力学特征立即点亮 25 秒快问红条倒计时 | 推进五级剥洋葱漏斗与诱饵/供词对质 |
| Step 2 | 面试完结或负责人在 /studio/m7 逐轮点击回放 M7-DEMO-01..03 | 左屏回放对话，右屏上帝雷达同步高亮当前 HYP-*、五级阶梯灯、BAIT_SWALLOWED/DEFEATED 裁决与单调核验分曲线 | 封存 InterviewAssessmentEnvelope 并驱动分屏雷达回放 |

### 验收标准 (Acceptance Criteria)

- [ ] 候选人端 (/interview/:token) 明确免摄像头，提供 Web Speech 语音/文字输入（含中文输入法 isComposing 保护）+ 同屏架构/代码草稿板，并在触发 RAPID_FIRE_25S 时亮起 25 秒快问红条倒计时自动提交
- [ ] 后端 AST 级强隔离三权分立：TacticalPlanner（L1->L2->L3 同题剥洋葱、2 轮闪避锁死 EVADED、L4 合理谬误诱饵、L5 笔试 locked_commitments 当面对质）、InterviewerActor（零数据库写引用）、IndependentEvaluator（坐实瑕疵只降不升 + 越狱 INJECTION_BLOCKED 零提分）
- [ ] /studio/m7 提供左右分屏红蓝对抗透视沙盘（左屏对话流，右屏实时显示当前攻坚 HYP-*、五级阶梯灯、动力学读数、诱饵识破/吞钩裁决与核验分单调曲线）

## `PRD-008` M8 三维验真终审卷宗驾驶舱与全局转化漏斗工作台（v1 · 待开发 · 🔒 已锁定基线）

- **白话一句话职责 (`plain_summary`)**：全局全链路转化漏斗与法庭级三维验真终审卷宗（含水分挤压对比）驾驶舱。
- **通俗详解 (`plain_detail`)**：汇聚全链路信封呈现全局转化漏斗与按核验真分排序的终审榜；点击原生 <dialog> 即可查阅含水分挤压差值、三维供词对质矩阵、三大决定性切片与终面追问弹药的法庭级终审卷宗，并内置真神、套皮降档初级与提词器傀儡三份完整对照演示卷宗。
- **设计初衷 (`design_rationale`)**：把前面七关攒下的全部硬核证据汇成老板一屏就能拍板的“挤水分前后对比 + 三维供词对质表 + 三大决定性切片 + 终面追问弹药”，区分真神、可培养降档初级与造假傀儡。
- **目标角色与场景**：项目老板 / 用人部门终审主管 — 一屏看透每位候选人挤掉包装水分后的真实能力与造假铁证，拿着现成的终面弹药高效拍板。
- **交互入口面**：三维验真终审卷宗驾驶舱与三类典型候选人对照沙盘 (/studio/m8)
- **受保护公共入口标识**：`POST /api/m8/synthesize/{candidate_id}`, `GET /api/m8/dossiers`, `GET /api/m8/dossiers/{candidate_id}`, `GET /api/m8/funnel-overview`, `POST /api/m8/demos/{scenario_id}`
- **明确非目标**：不替代真人老板做最终 Offer 薪酬谈判，而是交付零水分法庭级证据卷宗与精准终面弹药

### 产品使用逻辑契约（User-Observable Usage Logic）

| 步序 | 用户触发动作 (User Action) | 系统必有反馈 (System Response) | 出口状态 (Exit State) |
| --- | --- | --- | --- |
| Step 1 | 老板打开 /studio/m8 终审驾驶舱（或一键切换 M8-DEMO-01..03 三类典型候选人对照沙盘） | 顶部展示从简历入库到推荐终面的闭合转化漏斗及隔离/灰区/淘汰计数，下方按核验真分排列候选人并直观显示水分挤压差值 | 全局转化漏斗与核验真分榜展开 |
| Step 2 | 点击任一候选人“查看终审卷宗” | 弹出原生 <dialog> 卷宗，呈现五档定性结论、三维主张对质表、三大决定性攻防切片与 2~3 条可直接提问的终面弹药 | 完成法庭级三维证据审阅与终面决策 |

### 验收标准 (Acceptance Criteria)

- [ ] 顶部展示从简历入库、静态验真过线、笔试完成、面试完成到推荐终面的全局闭合转化漏斗条与各异常分支计数，下方榜单按挤水分后的核验真分排序
- [ ] 点击候选人弹出原生 <dialog> 法庭级《候选人三维验真终审卷宗》：一屏呈现五档定性结论、初筛分 vs 核验真分（水分挤压值 water_squeezed_delta）与 AI 协同画像、简历×代码/笔试×面试三维主张对质表、三大决定性攻防切片及 2~3 条真人终面追问弹药
- [ ] /studio/m8 内置 M8-DEMO-01..03 三份完整信封链驱动的对照卷宗（88->91 真核工程师、81->58 挤掉 23 分水分的套皮初级、86->34 造假+提词器穿帮傀儡）并支持对未考完阶段档案诚实降级展示

