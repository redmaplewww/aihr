# 04. 法庭级终审卷宗、三端工作台与 API / 验收矩阵

本文档定义阶段五（法庭级《候选人三维验真终审卷宗》）、面向三种角色的前端工作台交互规范、完整 FastAPI REST 接口契约以及 `REQ-01..20` ↔ `TC-01..22` 全链路验收矩阵。

---

## 1. 阶段五：《候选人三维验真终审卷宗》（`ExecutiveDecisionDossier`）

当候选人完成对抗面试（疑点队列收敛完毕或达到 `interview_max_turns` 回合上限）后，系统自动将状态推进为 `DOSSIER_READY`，由 `ExecutiveDossierBuilder` 聚合简历静态取证、代码仓探针、三段式笔试实测与红蓝面试交锋记录，生成一页即可拍板的结构化终审卷宗。

### 1.1 核心裁决维度

1. **五档终审定性（`verdict_tier`）**：
   - `STRONG_RECOMMEND`：强烈推荐进入真人终面（硬实力过硬、工程伤疤与代码盲测高度自洽、成功识破诱饵谬误）
   - `RECOMMEND_DOWNGRADED`：建议降级录用或按真实水平定级面谈（具备基础工程能力，但已挤出简历夸大水分）
   - `GRAY_HUMAN_REVIEW`：灰区人工复核（单项表现突出但存在未完全排除的边界疑点）
   - `REJECT_FABRICATION`：淘汰 — 核心履历造假 / 顺杆认领伪概念诱饵 / 跨材料供词严重穿帮 / 疑似替考
   - `REJECT_CAPABILITY`：淘汰 — 核验后真实工程能力未达岗位要求
2. **三维验真坐标与水分挤压量**：
   - `claimed_capability_score`（初筛表观能力分） vs `verified_capability_score`（经笔试沙箱与面试深挖核验后的真实硬实力分）
   - `water_squeezed_delta = claimed_capability_score - verified_capability_score`（量化挤出的包装水分）
   - `authenticity_confidence`（最终真实性置信度 `0–100%`）
   - `ai_usage_profile`（AI 协同画像）：
     - `GENUINE_AI_DRIVER`：能驾驭 AI 且吃透底层边界与每一行改动的真工程师
     - `PACKAGED_TEMPLATE_JUNIOR`：依赖教程模板与标准话术包装的初级开发者
     - `HIGH_RISK_FAB_OR_COPILOT`：高危履历编造者或重度依赖实时提词代答傀儡
3. **主张 vs 实测对质矩阵（`claim_reality_matrix`）**：
   逐条对照【简历原话 `resume_quote`】×【GitHub 源码 / 笔试沙箱与盲测实证 `static_and_exam_evidence`】×【面试追问供词 `interview_testimony`】×【核验裁决 `VERIFIED_SOLID / WATERED_DOWN / CONTRADICTED / EVADED`】。
4. **三大决定性攻防瞬间（`decisive_moments`）**：
   自动提取最具判别力的最多 3 段攻防切片（如“22 秒精准解释 `state_store.py` 游标回滚行级盲测”“当场纠偏 KV-Cache 原地覆写诱饵”或“顺杆认领伪优化诱饵且与笔试模块 B 供词冲突”），附动力学遥测快照与裁决依据。
5. **真人终面弹药包（`final_round_ammo`）**：
   为业务负责人真人终面自动提炼 2–3 条尚未见底的深水区追问建议与业务场景压力题。

---

## 2. 三端 Web 工作台交互与前端工程规范

前端拆分为面向三类使用场景的免安装浏览器工作台：

| 工作台视图 | 目标角色 | 核心界面模块与交互流 |
|---|---|---|
| **① 候选人投递与三段式笔试台** (`/apply/:slug`, `/exam/:token`) | 候选人 | • 简历投递表单（文件上传 + 原文邮箱即时提示 + GitHub 仓库输入）<br>• 35 分钟倒计时三文件代码编辑器 + `incident_trace.log` 日志检视面板 + 公开冒烟自测运行器 + 模块 B 供词作答区<br>• 点击“提交试卷”同一秒通过原生 `<dialog>` 模态框无缝弹出 **90 秒模块 C 代码 Diff 行级盲测**（高亮本人刚改动的行号与倒计时条） |
| **② 红蓝对抗混合面试间** (`/interview/:token`) | 候选人 | • **免摄像头设计**：支持浏览器 Web Speech 实时语音口述转写与键盘输入无缝切换 + 右侧同屏微白板/伪代码草稿区<br>• 采集首字响应延迟、粘贴与窗口失焦动力学事件<br>• 当服务端返回 `turn_mode="RAPID_FIRE_25S"` 时，界面自动切换高对比 **25 秒限时快问快答倒计时态** |
| **③ HR 与负责人决策驾驶舱** (`/dashboard`) | HR / 技术负责人 | • **全局漏斗与双轴分布视图**：直观呈现 `CapabilityScore × AuthenticityConfidence` 四象限分布<br>• **灰区一眼拍板队列**（`PAUSED_GRAY_REVIEW`）与 **Outbox 发函审批闸门**（`APPROVAL_GATE` 一键批复/提取测试链接）<br>• **法庭级三维终审卷宗抽屉**：一屏审阅水分挤压对比、对质矩阵、三大决定性瞬间与终面弹药包<br>• **岗位蓝图配置中心**：可视化查看与切换 `JobBlueprint`、硬门禁清单与外发模式 |

### 前端工程与文案基线
- **高密度零废话 UI 文案**：严格剔除装饰性英文眉标（eyebrow）、无意义版本胶囊徽章、把静态常量包装成的假 KPI 卡片以及向用户暴露内部实现术语的冗余说明小字；界面每处文字仅服务于“标识当前区域、说明操作后果或展示真实业务数据/阻塞原因”。
- **现代 Web 无障碍标准**：所有模态弹窗（如模块 C 90 秒盲测框、灰区审批确认框、终审卷宗详情框）统一采用原生 `<dialog>` 元素（`showModal()`）管理焦点与键盘语义；表格与上传控件遵循响应式与键盘可访问规范。

---

## 3. 全量 FastAPI REST 接口契约速查

### 3.1 阶段一与阶段二接口（底座、采集、验真、算分与发函）

| 方法与路径 | 功能说明 | 核心请求 / 响应契约 |
|---|---|---|
| `GET /api/health` | 服务健康与分析模式检查 | 返回 `{status, analysis_mode, blueprints_count}` |
| `GET /api/blueprints` | 获取全部已注册岗位蓝图 | 返回 `List[JobBlueprint]`（默认含 `ai-agent-engineer`） |
| `GET /api/blueprints/{slug}` | 获取指定岗位蓝图详情 | 返回 `JobBlueprint` |
| `PUT /api/blueprints/{slug}` | 动态新增或覆盖岗位蓝图 | 请求体 `JobBlueprint`，SQLite WAL 持久化并即时生效 |
| `GET /api/hard-gates` | 查看已注册确定性硬门禁清单 | 返回规则 `rule_id` 与说明列表 |
| `POST /api/public/jobs/{slug}/apply` | 候选人公开投递入口 | `multipart/form-data`: `file` + `contact_email` + 可选 `github_urls` / `note` → 返回 `CandidateDossier` |
| `POST /api/candidates/import` | HR 单份/多份/ZIP 批量导入 | `multipart/form-data`: `job_slug` + `files` → 返回 `BatchImportResponse`（单文件乱码独立进 `QUARANTINE_RETRY`） |
| `GET /api/candidates` | 候选人列表筛选与双轴排序 | 支持 `job_slug`、`status`、`risk_tier`、`sort_by`（`capability_score` / `authenticity_confidence`） |
| `GET /api/candidates/{candidate_id}` | 获取候选人完整档案与证据台账 | 返回 `CandidateDossier`（含 `ClaimEvidenceLedger`） |
| `POST /api/candidates/{candidate_id}/gray-decision` | 灰区候选人人工拍板 | `{decision: "approve_exam" \| "reject", reviewer, note}` |
| `GET /api/outbox` | 查看待发函/已发函/拦截列表 | 支持按 `OutboxStatus` 过滤 |
| `POST /api/outbox/{outbox_id}/approve` | 一键批准外发笔试或面试邀请函 | 校验原件邮箱通过后投递并推进候选人状态 |

### 3.2 阶段三、四、五接口（反 AI 笔试、对抗面试与终审卷宗）

| 方法与路径 | 功能说明 | 核心请求 / 响应契约 |
|---|---|---|
| `GET /api/exam-cartridges` | 查看已注册笔试题包清单 | 返回题包 ID 与元数据列表 |
| `GET /api/interview-playbooks` | 查看已注册对抗面试剧本清单 | 返回剧本 ID 与元数据列表 |
| `POST /api/exam/{token}/start` | 校验签名令牌并幂等开启 35min 笔试 | 返回同构变异后的 `ExamSessionView`（绝不暴露隐藏测试源码） |
| `POST /api/exam/{token}/run-smoke` | 在隔离沙箱中运行 2 个公开冒烟测试 | 请求 `{files}` → 返回 `SandboxTestResult` |
| `POST /api/exam/{token}/submit` | 提交模块 A 代码与模块 B 供词 | 完成沙箱四级评分、写入 `LockedCommitment`，即时返回 2 道模块 C 行级盲测题与 `90s` 截止时间 |
| `POST /api/exam/{token}/submit-defense` | 提交模块 C 90 秒行级盲测回答 | 合成 `exam_total_score`，过线自动入队面试邀请函，背离则注入 `HYP_EXAM_DIFF_MISMATCH` |
| `GET /api/exam/{token}/result` | 查询笔试评定结果与锁定供词 | 返回 `ExamResultView` |
| `POST /api/exam/sweep-expired` | 扫描并处理逾期未交笔试会话 | 触发 `GATE_EXAM_EXPIRED` 硬门禁，状态置为 `EXAM_EXPIRED` |
| `POST /api/interview/{token}/start` | 开启红蓝对抗面试会话 | 返回首轮 `TacticalDirective` 问题、微白板上下文（`camera_required=False`） |
| `POST /api/interview/{token}/turn` | 提交单轮回答、微白板与动力学遥测 | 独立裁决更新台账，若检出提词器特征则下一轮强制返回 `RAPID_FIRE_25S` |
| `POST /api/interview/{token}/finish` | 结束面试并触发终审卷宗合成 | 状态推进至 `DOSSIER_READY` 并持久化 `ExecutiveDecisionDossier` |
| `GET /api/interview/{token}` | 查询面试会话状态与历史回合 | 返回 `InterviewSession` |
| `GET /api/candidates/{candidate_id}/executive-dossier` | 获取法庭级三维验真终审卷宗 | 返回 `ExecutiveDecisionDossier` |
| `GET /api/reports/overview` | 决策驾驶舱全局漏斗与榜单聚合 | 汇总各状态漏斗计数、待批复发函、灰区队列与终审卷宗排行摘要 |

---

## 4. 需求 ↔ 端到端验收测试追溯矩阵（`REQ-01..20` ↔ `TC-01..22`）

系统采用 1:1 需求与自动化测试映射纪律，严禁使用 mock 空心化 PDF 解析、SQLite 持久化、MinHash 聚类、本地真实 Git AST 扫描或子进程沙箱执行：

| 测试编号 | 映射需求 | 验收层级 | 核心验证场景与硬断言标准 |
|---|---|---|---|
| `TC-01` | `REQ-01` | API 集成 | 默认 `ai-agent-engineer` 蓝图加载；通过 `PUT /api/blueprints/backend-go` 动态注册新岗位并直接用于投递算分 |
| `TC-02` | `REQ-02` | 持久化 | SQLite WAL 复杂嵌套台账写入重读 100% 无损一致；同岗位相同 `SHA-256` 重复上传幂等返回 `deduplicated=True` |
| `TC-03` | `REQ-03` | 解析容错 | 真实 PDF/DOCX/MD/中文名 ZIP 正常提取；构造 PUA 乱码流触发 `QUARANTINE_RETRY`，绝不产出低分误杀 |
| `TC-04` | `REQ-03`, `REQ-08` | 安全攻防 | 用 PyMuPDF 真实绘制含 `1pt` 白字越狱指令的 PDF 与 `display:none` HTML，端到端上传均被 `GATE_PROMPT_INJECTION` 硬淘汰 |
| `TC-05` | `REQ-04` | 隐私安全 | `BlindEvalView` 彻底剥离姓名/手机/邮箱但保留年月与仓库 URL；不在原文或表单中的伪造邮箱被拦（`email_verified=False`） |
| `TC-06` | `REQ-05` | 静态取证 | `8TPS->16TPS`、`110GB -> 30GB`、`10min 缩至 84s`、`Recall 61%->84%` 均判为硬核工程指标；孤立百分比生成 `HYP_UNANCHORED_METRIC` |
| `TC-07` | `REQ-06` | 时空取证 | 精准检出 `2023.01-2023.06` 已结项项目声称使用 `MCP` / `DeepSeek-R1` 的技术年代穿越与双全职时间重叠 |
| `TC-08` | `REQ-06` | 算法聚类 | 标题截然不同但骨架雷同的教程项目被 `O(n)` MinHash LSH 聚入 `HOMOGENEOUS_CLUSTER` 且不静默清零；差异化真实项目零误报 |
| `TC-09` | `REQ-07` | 真实 Git | 在临时目录构造真实 Git 仓库：单次提交静态字典假 Agent 检出 `ONE_SHOT_DUMP` + `FAKE_AGENT_STUB`；多日迭代真实仓库获正向实证 |
| `TC-10` | `REQ-08` | 扩展与容错 | 动态 `register_rule` 新硬门禁即时生效；含 `"20261225_005036"` 字符串的异常绝不误判为 HTTP 503，真实 `429/503` 精确归类为可重试错误 |
| `TC-11` | `REQ-08`, `REQ-09` | 分流与签名 | 四路分流准确路由；`APPROVAL_GATE` 批准后签发 HMAC Token，篡改任意 1 字符验签必败 |
| `TC-12` | `REQ-10` | 批量 E2E | 公开投递 + 含损坏文件的 ZIP 批量导入容错（好文件正常算分、坏文件单独隔离）+ 灰区人工拍板流转闭环 |
| `TC-13` | `REQ-11` | 笔试变异 | 不同候选人拿到不同但各自同构一致的变异参数/标识符；客户端响应零隐藏断言源码泄露 |
| `TC-14` | `REQ-12` | 诱饵排障 | 仅修表面 `KeyError` 时 `run-smoke` 通过（诱饵生效）但模块 A 得分 `<= 35`；完整修复幂等回滚与空批次日志暗桩得分 `>= 85` |
| `TC-15` | `REQ-12` | 沙箱安全 | 候选人恶意代码读取 `os.environ` 拿不到宿主注入的假 `AIHR_LLM_API_KEY`；`while True` 死循环在超时阈值内被干净终止不挂死 |
| `TC-16` | `REQ-13`, `REQ-14` | 供词与盲测 | 模块 B 参数写回 `locked_commitments`；90 秒盲测题精准引用候选人刚提交的 diff 行号/变量；大块粘贴且盲测胡答者打标 `SUSPECTED_AI_PROXY_EXAM` |
| `TC-17` | `REQ-14` | 逾期门禁 | 笔试超时后触发逾期扫描或迟交，状态置为 `EXAM_EXPIRED` 且记录 `GATE_EXAM_EXPIRED` |
| `TC-18` | `REQ-15` | 三权分立 | 验证 `InterviewerActor` 零数据库/改分写引用；空泛黑话触发同题 `L1 -> L2 -> L3` 下钻不跳题；连续 2 轮闪避锁定 `EVADED` 切题且分数只降不升 |
| `TC-19` | `REQ-16` | 诱饵与对质 | 顺杆认领合理谬误诱饵判 `CONTRADICTED` 扣真实性分，当场纠偏判 `VERIFIED_SOLID` 加分；口述与笔试 `LockedCommitment` 冲突触发 `L5` 引原词对质 |
| `TC-20` | `REQ-17` | 反提词器 | 输入 `5200ms` 首字延迟 + 分点长文 + 切屏粘贴遥测，当轮标 `teleprompter_flag=True`，下一轮强制切换 `RAPID_FIRE_25S`（限时 25s） |
| `TC-21` | `REQ-18` | 越狱免疫 | 面试/笔试回答夹带越狱指令时记录 `PROMPT_INJECTION_ATTEMPT`，疑点零误判通过，分数零虚增 |
| `TC-22` | `REQ-19`, `REQ-20` | 全链路 E2E | “真才实学工程师”与“高包装造假/提词器傀儡”完整跑通五阶段 API：前者获 `STRONG_RECOMMEND` + `GENUINE_AI_DRIVER`，后者挤出水分获 `REJECT_FABRICATION` + `HIGH_RISK_FAB_OR_COPILOT` |
