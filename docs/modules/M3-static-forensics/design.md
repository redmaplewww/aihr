# M3 设计文档：简历深度查假、代码原创核验与盲盒产品实测（核心引擎）

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 全量 LLM 必查五项深度语义审查（绑定 `PRM-003`，严禁正则替代研判） | `M3-DES-01` | `M3-FN-01` / `M3-DEMO-01` | `M3-IMPL-01` / `M3-TC-01` |
| AI 自由深度洞察区 + 消费 `M10` 演进经验 + 上报新经验线索 | `M3-DES-02` | `M3-FN-02` / `M3-DEMO-01` | `M3-IMPL-02` / `M3-TC-02` |
| 联动 `M9` 招聘全景知识库的雷同性质与优质标杆含金量对比 | `M3-DES-03` | `M3-FN-03` / `M3-DEMO-02` | `M3-IMPL-03` / `M3-TC-03` |
| 代码仓原创性鉴权：个人真实项目提权 vs 开源套壳降权与上游真实 `git diff` | `M3-DES-04` | `M3-FN-04` / `M3-DEMO-03` | `M3-IMPL-04` / `M3-TC-04` |
| 轻量化 `AgentOPS` 分级架构体检并入打分（不滥扣小项目企业级项） | `M3-DES-05` | `M3-FN-05` / `M3-DEMO-03` | `M3-IMPL-05` / `M3-TC-05` |
| 安全隔离 Docker 部署启动 + 严禁读文档的黑盒真实用户测试 Agent（绑定 `PRM-004`） | `M3-DES-06` | `M3-FN-06` / `M3-DEMO-04` | `M3-IMPL-06` / `M3-TC-06` |

---

## 1. 模块定位与最高铁律（`BND-005`）

- **核心职责**：全系统含金量最高的**深度语义审查与真实软件实测核验引擎**。不再是过去那种死板的五条正则脚本，而是以 **LLM 深度思考为主脑、工具只做客观采样与真实执行** 的立体核验中枢。
- **两条绝不妥协的最高铁律（写入 `BND-005`）**：
  1. **研判全量 LLM 化，严禁代码正则替代 AI 思考**：简历指标合理性、工程亲历感、时间线逻辑、雷同性质裁定、原创 vs 开源套壳贡献评价、产品体验打分，**必须 100% 由 LLM 深度语义审查完成**。代码工具仅负责客观采集原始材料（文本、Git 提交、上游开源库 `git diff`、`M9` 候选召回、Docker 运行轨迹）；**LLM 超时/5xx/未配置时一律诚实停驻 `QUARANTINE_RETRY`，严禁静默降级为正则打分冒充审查完成！**
  2. **Docker 黑盒用户测试严禁读取文档与源码**：仓库启动后，独立运行的真实用户测试 Agent **上下文物理隔离一切 `README`、功能文档、设计文档及源代码**，只能像第一次接触产品的真实普通用户一样点击、操作、输入边界值、完成主流程，给出真实产品体验评估。
- **强依赖上游交接输入与事件订阅**：
  1. 订阅 `M0 HandoffBus` 的 **`resume.parsed`** 事件（由 `M2` 正常简历触发）；
  2. `depot.require_parsed_resume(candidate_id, require_ok=True)`（仅读 `blind_eval_view`，隔离区坏件直接抛 `409` 拒审）；
  3. `depot.require_blueprint(job_slug, version=...)`（读岗位关注重点与技术栈参考）；
  4. `depot.query_knowledge(...)`（通过 `M0 KnowledgeBasePort` 从 **`M9`** 拉取相似历史项目、培训班模板、热门开源指纹与**优质标杆简历**）；
  5. `depot.get_active_evolution_rules(job_slug, "M3_REVIEW_APPENDIX")`（通过 `M0 EvolutionRulePort` 从 **`M10`** 拉取已批准最新审查经验附录）。
- **向下游输出的交接契约（一处深度核验、五路下游复用）**：
  - 将 `ForensicLedgerEnvelope` 写入 `M0 EnvelopeDepot` 并发射 **`forensics.completed`**：
    1. **`M4`（六维均衡打分）**：消费全部五项必查、自由洞察、原创/Diff、AgentOPS 与 Docker 盲盒用户评测结果；
    2. **`M6`（18 分钟轻量笔试）**：读取待深化验证的经历摘要，生成第 2 题「结合本人经历的轻量工程短设计」；
    3. **`M7`（七层四维追问面试）**：读取 `initial_hypotheses[]`、**开源库 `git diff` 净改动行**与 **Docker 盲盒用户实测发现的 Bug/动线槽点** 作为 `D1..D7` 立体对质弹药；
    4. **`M8`（终审报告）**：填充终审卷宗中的【简历原话主张】、【原创与开源 Diff 结论】与【真实产品体验报告】；
    5. **`M10`（自进化观察引擎）**：自动消费 `observation_candidates[]` 持续总结新规律。

---

## 2. 核心架构机制设计

### M3-DES-01：全量 LLM 必查五项深度语义审查（绑定 `PRM-003`）
- **必查五项只是最低覆盖底线，绝不束缚 AI 的推理路径**：
  1. **业绩指标与因果逻辑合理性 (`metrics_logic`)**：辨别“带前后基线/业务上下文/量级合理”的真实成果 vs 拍脑袋编造/单位诡异/悬浮百分比；
  2. **工程亲历感与技术取舍伤疤 (`engineering_scar`)**：判断写得像“真正半夜查过线上问题并权衡过方案的人”，还是“AI 润色出的完美教科书腔调”；
  3. **时间线与技术演进自洽性 (`timeline_tech_fit`)**：核对多段全职并发冲突、技术发布时间先后与成长斜率（如刚毕业半年号称主导千万级架构从零重构）；
  4. **知识库雷同性质与标杆含金量 (`kb_similarity_benchmark`)**：结合 `M9` 召回材料做深层语义对照；
  5. **公开代码仓与真实运行产品核验 (`repo_and_product_check`)**：融合原创性/Diff、轻量化 AgentOPS 与 Docker 盲盒真实用户体验报告。
- 每条结论必须附带原文引号、置信度与清晰中文理由；**严禁用 regex 规则直接生成结论或分数**。

### M3-DES-02：AI 自由深度洞察区 + 消费 `M10` 演进经验 + 上报新线索
- Prompt 内置开放式槽位 **`open_ended_insights[]`**（不设死板枚举限制）：让 LLM 自由捕捉必查五项之外的非常规破绽（如角色职责与公司规模错配、前后段落文风突变、疑似多份经历拼凑）或隐性闪光点（如极强的问题抽象能力、小众硬核折腾、罕见的工程洁癖）。
- 自动将 `M10` 已批准的 `EvolutionRuleEnvelope` 作为「团队最新沉淀的补充观察清单」附注于审查 Prompt（标注规则 ID 方便溯源）。
- 若 LLM 发现“值得沉淀为共性经验的新型模式”，结构化输出 **`observation_candidates[]`** 随信封交接给 `M10`。

### M3-DES-03：联动 `M9` 招聘全景知识库的雷同度与优质标杆对比
- 由采样器调用 `depot.query_knowledge(...)` 拉取 Top-K 历史相似项目切片、培训班模板、开源库指纹与同岗位 **`GOLD_BENCHMARK_RESUME` 优质标杆简历**。
- 交由 LLM 逐段裁定 3 类语义定性（附具体比对段落）：
  - `TEMPLATE_COPY`（明显换名套壳/照搬培训班或开源 README）；
  - `COMMON_STACK_ORIGINAL`（虽然用了同样热门技术栈，但解决了不同真实问题且有独特工程细节）；
  - `EXCEEDS_BENCHMARK`（工程深度、指标可信度或设计思考达到乃至超越标杆库样本）。

### M3-DES-04：GitHub/代码仓原创性鉴权 — 个人 Toy 提权 vs 开源库套壳降权 + 上游真实 `git diff` + 零 PII `git log` 演进与背景五维对齐
- **多仓库精选与安全浅克隆**：从盲评链接精选 Top 2~3 代表仓，支持隔离镜像仓（`AIHR_REPO_MIRROR_ROOT`）与公网受控浅克隆（`--depth 50`、防 SSRF）；未能拉取核实的死链客观标 `NO_PUBLIC_REPO` 与 AgentOPS `UNVERIFIED`，严禁伪造原创加分。
- **零 PII `git log` 演进取证**：提取提交次数、活跃天数、时间跨度、作者哈希主占比（彻底剥离姓名邮箱）、单次突击上传标记（`bulk_dump_suspected`）与多人上游历史痕迹（`multi_author_upstream_trace`）。
- **个人真实自研项目提权**：哪怕仓库不大、形态是个简易小工具或个人 toy 项目，只要经 Git 提交演进与 LLM 研判确认是本人亲手编写、解决真实小痛点、有修 Bug/迭代痕迹，明确标为 **`ORIGINAL_PERSONAL_TOY`** 或 **`ORIGINAL_FULL_PROJECT`** 并给予正向原创提权。
- **开源库衍生/非 Fork 洗白搬运识别与上游真实 `git diff`**：
  - 同时结合 GitHub fork 元信息与 `M9` 热门开源库目录树 `key_paths` / 骨架词指纹识别疑似开源衍生仓库（即便候选人删掉 `.git` 重新单次提交改名上传，也会按命中目录指纹自动拉取上游基准仓）；
  - **强制执行真实 `git diff --no-index --stat` 与净增量代码 diff 提取，彻底剥离上游原始代码，将净 Diff 与 Git 演化统计交由 LLM 输出 `repo_verdicts[]` 回写 `originality_tier` 与 `llm_contribution_assessment`（彻底废除硬编码改动文件数拍板）**；
- **项目 × 脱敏背景五维交叉对齐（`background_project_alignment`）**：
  - 由 `PRM-003` 结合脱敏资历线索核对：① 资历阶段 vs 架构拍板权；② 业务土壤/行业合规 vs 技术选型与指标量级；③ 简历周期 vs 技术发布年月 vs Git 活跃日历；④ 技能演进连续性；输出定向 `m6_custom_probe_question` 与 `M7` 追问锚点（启发式错位绝不直接触发硬淘汰）。

### M3-DES-05：轻量化 `AgentOPS` 分级架构体检并入打分
- 吸收用户本地 `agentops-awesome-list` Skill 核心原则：**先定项目档位，只查实际触发项，绝不拿企业标准羞辱个人小项目！**
  - 自动判定档位：`T0 简单对话 / T1 个人助手或小工具 / T2 互动体验 / T3 生产级项目 / T4 企业级平台`。
  - **轻量档（T0/T1）只核查 5 项触发检查**：① 模型/路由真实连通与超时处理；② 工具入参类型校验与真实写入证据；③ 会话/状态/记忆连贯性与注入边界；④ 实际运行入口健康度与可读报错；⑤ 核心测试覆盖与零明文密钥泄露。**绝不因小项目缺少多租户、RBAC、A2A 或集群治理而扣分！**
  - **文档吹牛 vs 代码实效对照**：专门列出 **`readme_vs_runtime_gaps[]`**（标出 README 宣称支持但代码里是 TODO/空壳/假桩的功能）。
  - *注：T3/T4 高风险项目再按需追加状态机/审计日志/幂等回滚检查。*

### M3-DES-06：安全隔离 Docker 真实部署启动 + 严禁读文档的黑盒真实用户测试 Agent（绑定 `PRM-004`）
- **安全加固 Docker 沙箱**：
  - 临时独立容器强制参数：`--cap-drop=ALL`、`--security-opt=no-new-privileges`、限定 CPU/内存、`180s` 硬超时强杀并清理卷、禁止访问宿主机内网与云元数据地址（防 SSRF）；
  - 自动识别技术栈（Node/Python/Dockerfile/Compose）构建并启动 Web/API/CLI 服务；若仅因缺少付费外部 LLM Key 无法对话，通过隔离代理注入**限额测试网关 Key** 确保主流程真实跑起来；若因依赖彻底缺失或代码损坏启动失败，诚实记录 `BOOT_FAILED_BROKEN_REPO` 与构建报错摘要。
- **黑盒真实用户测试 Agent（物理隔离一切文档与源码）**：
  - 启动独立的测试 Agent，**严禁挂载仓库源码目录、严禁读取 `README`、功能文档、设计文档或代码注释**（记录 `docs_blocked_verified=True` 防护审计标）；
  - 仅传入运行中的 `http://容器地址:端口`（或隔离 CLI 入口命令），测试 Agent 以**首次使用的普通终端用户身份**探索软件（Web 用容器化无头浏览器 Playwright 真实点击/填表/走通核心路径/输入空值与边界值；CLI/API 用真实命令行交互），留下完整操作轨迹 `user_trace[]` 与关键页面截图；
  - 从五个真实用户视角输出结构化评分（`0..100`）与发现的具体 Bug 列表 `found_bugs[]`：
    1. **产品动线 (`journey_score`)**：首次打开能不能明白干嘛、主流程顺不顺；
    2. **使用逻辑 (`logic_score`)**：功能跳转与状态变化合不合常理、有没有死胡同；
    3. **用户体验 (`ux_score`)**：界面清爽度、响应速度、中文提示是否友好；
    4. **异常容错 (`error_recovery_score`)**：乱点/空输入/错误操作时会不会白屏崩掉；
    5. **真实可用闭环 (`completeness_score`)**：核心功能是不是真的能从头跑通到结果交付。

```mermaid
flowchart LR
    Up["上游材料采样:\nM1 蓝图 + M2 盲评简历\n+ M9 相似项目/开源指纹/优质标杆\n+ M10 已批准审查经验"] --> LLM["M3 全量 LLM 深度审查主脑 (PRM-003)\n必查五项 + 自由洞察 + 新经验线索"]
    Repo["公开代码仓客观采样:\n元数据 + 上游真实 git diff\n+ 轻量化 AgentOPS 体检"] --> LLM
    Repo --> Docker["安全隔离 Docker 容器真实启动"]
    Docker --> Blind["盲盒真实用户测试 Agent (PRM-004)\n严禁读 README/文档/源码!\n输出动线/逻辑/UX/容错/闭环评分"]
    Blind --> LLM
    LLM -->|"publish(ForensicLedgerEnvelope)\n+ emit(forensics.completed)"| Depot["M0 EnvelopeDepot & HandoffBus"]
    Depot --> Down["M4 六维打分 | M6 短设计题源\nM7 四源对质 | M8 终审报告 | M10 经验观察"]
```
