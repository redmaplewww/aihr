<!-- anchorline-source-sha256: 9ba089caac8521a41db29e270174f6b6520cf61452d3cbd865da7edabada66d8 -->
<!-- anchorline-doc-sha256: 3c73642076cb89310a22a621fd23651dd34559c0257d5f0233e6b9813a18a2c1 -->
# 00 · 最高基线宪章与开发路线 (Supreme Baseline)

> **所属项目**：AIHR 模块化智能招聘攻防系统 ｜ **基线状态**：已锁定 (v2.10) ｜ **Revision**：`r55` ｜ **同源渲染**：由 `.anchorline/baseline.json` 自动生成，严禁手改本文档


## 1. 北极星定位与开发主线

- **一句话定义**：十一模块内部独立、前后统一经 M0 交接：含 M3 全量 LLM 深度查假与 Docker 盲盒用户测试、M9 招聘全景知识库、M10 经验自进化、M4 六维防失衡评分、M6 18 分钟轻量笔试与 M7 七层追问防作弊面试。
- **最高愿景与主线原则**：构建内部工作逻辑高度独立、跨模块通过 M0 交接仓与三大只读端口显式耦合、越筛越准的全链路 AI 招聘核验系统：M3 全量 LLM 深度审查与盲盒真实用户实测为核心，M9 知识库沉淀标杆与开源指纹，M10 观察经验受控自进化，M4 六维防失衡，M6 18 分钟轻量友好笔试，M7 七层深挖与三位一体防作弊护栏。
- **综合完成度**：**85.9%**（其中三线证据齐备已验真：**74.3%**；已实现含待验：**74.3%**）
  - 产品维度 (`PRD-*`)：52.9%（已验真 14.3%）
  - 功能维度 (`FN-*`)：100.0%（已验真 100.0%）
  - 代码维度 (`CD-*`)：100.0%（已验真 100.0%）

## 2. 当前修改焦点与下一步航向

- **当前认领节点**：`PRD-002, PRD-003, PRD-004, PRD-005, PRD-006, PRD-007, FN-002, FN-003, FN-004, FN-006, FN-007, FN-008, FN-009, CD-000, CD-002, CD-003, CD-004, CD-006, CD-007, CD-008, CD-009`
- **当前修改内容说明**：补齐项目评分与取证系统：M9 开源目录树指纹扩容、M3 自动浅克隆+零PII git log 演进取证+非Fork强行上游Diff+LLM原创度回写+项目×背景五维对齐审查、M4 实测分硬锚定、M6/M7/M8 背景与代码跨关对质及隔离无上下文真LLM攻防验收
- **允许触碰的代码范围**：`.gitignore, .mcp.json, AGENTS.md, README.md, backend/aihr/__init__.py, backend/aihr/app.py, backend/aihr/config.py, backend/aihr/kernel/**, backend/aihr/modules/__init__.py, backend/aihr/modules/m0_studio/**, backend/aihr/modules/m10_evolution_observer/**, backend/aihr/modules/m1_blueprint_gates/**, backend/aihr/modules/m2_ingestion_redaction/**, backend/aihr/modules/m3_static_forensics/**, backend/aihr/modules/m4_scoring_router/**, backend/aihr/modules/m5_outbox_gate/**, backend/aihr/modules/m6_adversarial_exam/**, backend/aihr/modules/m7_redblue_interview/**, backend/aihr/modules/m8_executive_dossier/**, backend/aihr/modules/m9_knowledge_hub/**, docs/0*.md, docs/modules/M0-kernel-studio/**, docs/modules/M1-blueprint-gates/**, docs/modules/M10-evolution-observer/**, docs/modules/M2-ingestion-redaction/**, docs/modules/M3-static-forensics/**, docs/modules/M4-scoring-router/**, docs/modules/M5-outbox-gate/**, docs/modules/M6-adversarial-exam/**, docs/modules/M7-redblue-interview/**, docs/modules/M8-executive-dossier/**, docs/modules/M9-knowledge-hub/**, frontend/index.html, frontend/package.json, frontend/src/App.tsx, frontend/src/kernel/**, frontend/src/main.tsx, frontend/src/modules/m10_evolution_observer/**, frontend/src/modules/m1_blueprint_gates/**, frontend/src/modules/m2_ingestion_redaction/**, frontend/src/modules/m3_static_forensics/**, frontend/src/modules/m4_scoring_router/**, frontend/src/modules/m5_outbox_gate/**, frontend/src/modules/m6_adversarial_exam/**, frontend/src/modules/m7_redblue_interview/**, frontend/src/modules/m8_executive_dossier/**, frontend/src/modules/m9_knowledge_hub/**, frontend/tsconfig.json, frontend/vite.config.mjs, pyproject.toml, run_server.py, scripts/setup_anchorline.py, tests/conftest.py, tests/modules/test_m0_kernel_studio.py, tests/modules/test_m10_evolution_observer.py, tests/modules/test_m1_blueprint_gates.py, tests/modules/test_m2_ingestion_redaction.py, tests/modules/test_m3_static_forensics.py, tests/modules/test_m4_scoring_router.py, tests/modules/test_m5_outbox_gate.py, tests/modules/test_m6_adversarial_exam.py, tests/modules/test_m7_redblue_interview.py, tests/modules/test_m8_executive_dossier.py, tests/modules/test_m9_knowledge_hub.py`
- **受牵连耦合面**：产品 `PRD-001, PRD-002, PRD-003, PRD-004, PRD-005, PRD-006, PRD-007` ｜ 功能 `FN-000, FN-001, FN-002, FN-003, FN-004, FN-005, FN-006, FN-007, FN-008, FN-009, FN-010` ｜ 工作流 `WF-001, WF-002, WF-003, WF-004` ｜ 提示词 `PRM-001, PRM-002, PRM-003, PRM-004`
- **下一步推进方向**：
  1. 修订并定锁 PRM-003 提示词契约
  1. 实现 M9/M3/M4/M6/M7/M8 补齐与前端 M3 展示同步
  1. 补齐确定性单元测试并跑通全量回归
  1. 搭建 scratch 隔离沙场启动子代理真 LLM 攻防与独立子代理审计
- **拓扑就绪推荐节点**：`PRD-002` 配置岗位要求、收集简历并隐去个人隐私

## 3. 严禁漂移红线与非目标边界 (`BND-*`)

| ID | 类别 | 红线规则（违反即判定路线漂移） | 自动拦截特征 | 设立依据 |
| --- | --- | --- | --- | --- |
| `BND-001` | architecture_handoff_coupling | 禁止全局单体文件与跨业务模块直接横向 import；跨模块交接与只读端口必须通过 M0 完成。 | `backend/aihr/schemas.py`, `backend/aihr/db.py`, `跨业务模块直接横向 import m1..m10 私有实现` | 兼顾单模块独立开发演示与全链路强类型交接不断链。 |
| `BND-002` | security_sandbox_and_pii | 零明文密钥；IdentityVault 禁入 M3/M4/M9；M6 子进程净空与 M3 Docker 加固隔离必选。 | `硬编码 API Key / SMTP 密码`, `将 IdentityVault 实名信息写入 M3/M4/M9 链路` | 保护盲评公平性、个人隐私与宿主机安全。 |
| `BND-003` | handoff_guards_and_fairness | 前置未就绪必返回 409；仅确定性事实硬淘汰；M4 防偏科与无仓重归一化强制生效；异常停驻 QUARANTINE_RETRY。 | `跳过 M5 SENT 令牌直接开启 M6/M7`, `无公开仓库直接计 0 分或将 LLM 503 判低分淘汰` | 杜绝越权开考、算法误杀真才实学与单项分数拉爆总评。 |
| `BND-004` | ui_hygiene_and_opsec | 界面零英文装饰眉标与假统计卡；弹窗用原生 <dialog>；候选人端零泄漏后台防作弊字段。 | `装饰性英文眉标与假 KPI 卡`, `向候选人端泄露后台取证/防作弊战术标签` | 保障良好使用体验与评测有效性。 |
| `BND-005` | m3_llm_and_blind_ux_mandate | M3 语义研判必须 100% 由 LLM 完成且禁降级正则；必查五项不得限制自由洞察；Docker 盲盒测试 Agent 严禁读任何文档与源码。 | `在 M3 中用硬编码正则或关键词计数替代 LLM 审查结论与打分`, `在 Docker 盲盒用户测试中挂载源码目录或把 README/功能文档/设计文档传入测试 Agent` | 确保核心审查环节真正具备深度理解与真实用户视角，杜绝正则假审查与看答案式假测试。 |

## 4. 阶段里程碑路线图 (`MS-*`)

| 里程碑 | 名称 | 状态 | 进度 | 核心目标 | 目标日期 |
| --- | --- | --- | --- | --- | --- |
| `MS-01` | 第 1 步（M0）：系统底座、交接仓与流程总控台 | planned | 100.0% (3/3 已验) | 搭好全系统 11 模块共用底座与总控台。 | - |
| `MS-02` | 第 2 步（M1）：岗位要求与淘汰红线 | planned | 100.0% (2/2 已验) | 建立全流程统一岗位标准与硬淘汰红线。 | - |
| `MS-03` | 第 3 步（M2）：简历收集与隐私脱敏 | planned | 81.7% (2/3 已验) | 打通安全简历入口并并行通知 M3 与 M9。 | - |
| `MS-04` | 第 4 步（M9）：招聘全景知识库 | planned | 100.0% (2/2 已验) | 为 M3 备齐雷同与优质标杆召回底座。 | - |
| `MS-05` | 第 5 步（M3）：深度查假、AgentOPS 与 Docker 盲盒实测 | planned | 100.0% (2/2 已验) | 落成全系统核心深度核验与真实产品实测引擎。 | - |
| `MS-06` | 第 6 步（M4）：六维均衡打分与初筛分流 | planned | 100.0% (2/2 已验) | 公平均衡融合 M3 全部维度并五态分流。 | - |
| `MS-07` | 第 7 步（M5）：人工复核与考试发信 | planned | 81.7% (2/3 已验) | 守住人类拍板与对外发信安全闸门。 | - |
| `MS-08` | 第 8 步（M6）：18 分钟轻量实战笔试 | planned | 81.7% (2/3 已验) | 交付友好高效的 18 分钟基本功笔试。 | - |
| `MS-09` | 第 9 步（M7）：免摄像头七层 AI 追问面试 | planned | 81.7% (2/3 已验) | 打通免摄像头深度追问与三位一体前端防作弊。 | - |
| `MS-10` | 第 10 步（M8）：终审报告与招聘漏斗 | planned | 81.7% (2/3 已验) | 汇聚全流程实测证据供老板两分钟拍板。 | - |
| `MS-11` | 第 11 步（M10）：筛查经验观察与自进化引擎 | planned | 81.7% (2/3 已验) | 闭合经验观察与受控自进化飞轮。 | - |

## 5. 实验沙盒豁免白名单 (`meta.sandbox_whitelist`)

以下目录内的临时实验文件不计入业务改动、不参与孤儿文件阻断，可放心用于技术验证：

| 通配路径 | 审计语义 |
| --- | --- |
| `scratch/**` | 归入 `sandbox_files[]` 温和展示，不触发 `PATH-03` |
| `playground/**` | 归入 `sandbox_files[]` 温和展示，不触发 `PATH-03` |
| `tmp/**` | 归入 `sandbox_files[]` 温和展示，不触发 `PATH-03` |
| `scripts/tmp/**` | 归入 `sandbox_files[]` 温和展示，不触发 `PATH-03` |
| `_legacy_v0/**` | 归入 `sandbox_files[]` 温和展示，不触发 `PATH-03` |
| `tools/anchorline/**` | 归入 `sandbox_files[]` 温和展示，不触发 `PATH-03` |

## 6. 全局最高优先级人工批注 (`GLOBAL · must_obey`)

_暂无全局 must_obey 人工批注。_

## 7. 产品设计思路与受控演进 (`product_design_philosophy`)

### 十一模块 v2.0 最高基线：全量 LLM 审查 × 盲盒真实用户测试 × 知识库自进化闭环

以 M0 底座衔接 M1..M10：严守内部各自独立、前后统一交接；把 M3 打造成全量 LLM 思考 + Docker 盲盒实测的核心引擎，配齐 M9 全景知识库与 M10 受控自进化闭环。

| 原则 ID | 原则名称 | 解决的真实痛点 | 设计做法 |
| --- | --- | --- | --- |
| `DP-01` | 内部各自独立，前后统一交接 | 防止单文件大泥球，也防止模块拆开后上下游断联悬空。 | M0 统一保管 10 类交接档案、路由 9 类主干事件并暴露 3 个只读内核端口（硬门禁、知识库、演进经验）；M1..M10 各自封装内部逻辑与私有表，严禁互相直接 import。 |
| `DP-02` | M3 全量 LLM 深度审查，严禁正则替代研判 | 死板代码正则会误杀真实工程表达，也看不穿高度润色的新型包装简历。 | M3 的指标合理性、亲历感、时空逻辑、雷同裁定、原创 vs 开源套壳判断与产品体验评价 100% 交给 LLM 语义思考，必查五项只是最低底线不限制自由洞察；工具只负责客观采样与真实执行。 |
| `DP-03` | 原创个人项目提权，开源套壳 Diff 降权 | 既不让搬运知名开源库的包装客蒙混过关，也不埋没认真写小工具的真实开发者。 | 个人真实自研项目（含简易 toy）经确认即提权；开源 fork 降权且必须与上游开源库做真实 git diff 只看净改动；AgentOPS 按 T0..T4 轻量分级体检，绝不拿企业标准扣小项目分。 |
| `DP-04` | 盲盒真实用户测试，禁止读文档走过场 | 看静态代码发现不了“一启动就报错、点按钮没反应、动线反人类”的空壳项目。 | 在加固 Docker 隔离容器内启动候选人产品，交由严禁读取 README/文档/源码的盲盒用户测试 Agent 完整体验，输出产品动线、使用逻辑、UX、容错与闭环评分。 |
| `DP-05` | 均衡不偏科，轻量笔试，重兵深度面试 | 消除初筛偏科与笔试过度攻击劝退真高手，把核心对抗火力集中在深度面试环节。 | M4 采用六维融合且单项有效权重<=25%、单信号扣分封顶递减、无仓平滑重归一；M6 改为 18 分钟轻量友好笔试（取消 90s 弹窗）；M7 升为七层四维追问并配备禁复制/输入法焦点检测/全屏防切屏护栏。 |
| `DP-06` | 全景知识库底座 + 经验观察受控自进化 | 避免筛查系统静态僵化、越筛越跟不上新型包装与 AI 造假手法。 | M9 沉淀历史简历、项目切片、优质标杆简历、技术栈与开源指纹；M10 持续观察偏差与 M3 自由洞察，归纳新规则并在 M9 标杆库做影子回测，经人工批准热注入 M3 越筛越准。 |

**十一模块独立封装、显式交接与受控自进化原则**（内部各自独立 · 全量 LLM 审查 · 人工审批自进化）

既保持各模块内部好维护不搅成大泥球，又通过 M0 档案交接仓、三大只读端口与 M10 自进化闭环打造越筛越准的 AI 招聘核验系统。

1. **按依赖顺序逐模块开发**：按 M0 -> M1 -> M2 -> M9 -> M3 -> M4 -> M5 -> M6 -> M7 -> M8 -> M10 有向依赖顺序每次仅开发一个模块，通过 M0 交接仓与 3 大只读端口耦合。
2. **全量 LLM 与盲盒实测硬红线**：M3 查假与产品体验打分必须 100% 由 LLM 完成（严禁正则替代），Docker 盲盒测试 Agent 严禁读任何文档与源码。
3. **交接契约与三档文档联动**：修改任何交接信封字段或内核端口前，必须联动评估下游波及模块并同步更新三档文档。
4. **影子回测与人工审批自进化**：M10 归纳的新经验规则必须先过 M9 标杆库影子回测防误杀，并经管理员人工批准后才热注入 M3。

| 层级 | 全系统功能总结 |
| --- | --- |
| 第 0 层：系统底座与流程总控台 (M0) | 统一保管 10 类冻结交接档案、9 类主干事件总线与 3 个只读内核端口，提供十一模块拓扑与四格分步演示台。 |
| 第 1 层：标尺、入口脱敏与知识库记忆 (M1, M2, M9) | M1 配置六维权重与硬红线；M2 收集简历拦坏件与白字作弊并隐去隐私；M9 沉淀历史简历、项目切片、优质标杆、开源指纹与自由情报供全局检索。 |
| 第 2 层：核心查假实测与六维均衡分流 (M3, M4, M5) | M3 执行全量 LLM 审查、原创/开源 Diff、轻量化 AgentOPS 与 Docker 盲盒用户测试；M4 六维防失衡打分分流；M5 人工复核并审批激活考试链接。 |
| 第 3 层：轻量实战笔试与七层防作弊面试 (M6, M7) | M6 提供 18 分钟代码修复+简历短设计友好笔试（取消 90s Diff 追问）；M7 提供七层四维立体深挖、四源证据对质与禁复制/输入法检测/全屏防切屏护栏。 |
| 第 4 层：终审合龙与经验自进化闭环 (M8, M10) | M8 只读汇总全流程记录出三关对比终审报告与招聘漏斗；M10 观察偏差与新线索，归纳规则经 M9 标杆影子回测与人工批准后热注入 M3。 |

