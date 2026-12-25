<!-- anchorline-source-sha256: 4c9ddbb9374b51245774881689e61d393367ec52ae819af15259be610265a2c3 -->
<!-- anchorline-doc-sha256: 115ee2bb8cd932e7482d0c581012c529afd4668712c35cebdaeaa0450d954552 -->
# 03 · 代码维度规范与模块解耦边界 (`CD-*`)

> **所属项目**：AIHR 模块化智能招聘攻防系统 ｜ **基线状态**：已锁定 (v1.1) ｜ **Revision**：`r9` ｜ **同源渲染**：由 `.anchorline/baseline.json` 自动生成，严禁手改本文档


本文档对应架构流程图 [`../diagrams/project-flowchart.svg`](../diagrams/project-flowchart.svg) 底层 **L3 代码架构泳道**。静态依赖审计器会自动扫描源码 `import`，凡命中 `forbidden_dependencies` 跨层逆向引用的改动直接判为路径违规。

## `CD-000` M0 系统底座与流程总控台 (m0_kernel_studio)（分层：`infra` · 进行中）

- **白话一句话职责 (`plain_summary`)**：M0 系统底座：统一保管各环节交接数据、自动流转下一关，并提供流程演示总控台。
- **通俗详解 (`plain_detail`)**：系统的地基与总调度室：负责统一存管 8 类标准交接档案（m0_envelopes）、记录并自动推送各环节交接事件（m0_handoff_events）、管理分模块数据库表与公共安全校验，同时提供前端 /studio 流程总控台，让每个模块都能清晰展示“收到什么输入、内部怎么处理、交给下一关什么结果”。
- **设计初衷 (`design_rationale`)**：作为 9 个模块共用的底层总枢纽，统一保管各关交接给下一关的档案数据包、负责上一关做完自动通知下一关，并提供全流程可视化演示总控台。
- **归属路径 (`owned_paths`)**：`AGENTS.md`, `README.md`, `.gitignore`, `.mcp.json`, `scripts/setup_anchorline.py`, `docs/0*.md`, `docs/modules/M0-kernel-studio/**`, `pyproject.toml`, `run_server.py`, `backend/aihr/__init__.py`, `backend/aihr/config.py`, `backend/aihr/app.py`, `backend/aihr/kernel/**`, `backend/aihr/modules/__init__.py`, `backend/aihr/modules/m0_studio/**`, `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.mjs`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/kernel/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/app.py:create_app`, `backend/aihr/kernel/depot.py:EnvelopeDepot`, `backend/aihr/kernel/handoff.py:HandoffBus`, `frontend/src/App.tsx`
- **承接功能节点 (`function_ids`)**：`FN-000`, `FN-001`, `FN-002`, `FN-003`, `FN-004`, `FN-005`, `FN-006`, `FN-007`, `FN-008`
- **允许依赖模块**：仅标准库/基础层
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/conftest.py`, `tests/modules/test_m0_kernel_studio.py`

## `CD-001` M1 岗位要求与淘汰红线配置 (m1_blueprint_gates)（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M1 岗位与红线：配置招什么人、怎么打分、哪些硬伤直接淘汰，供后续各关统一调用。
- **通俗详解 (`plain_detail`)**：默认内置“AI Agent 研发工程师”岗位标准，也支持随时新增或切换其他岗位：在这里配置五项评分权重、技术发布时间表、常见培训班模板特征、及格分数线与发信方式，以及明确直接淘汰的硬性红线，保存后立即同步给后续所有模块使用。
- **设计初衷 (`design_rationale`)**：把“招什么岗位、看重哪几项能力、多少分及格、哪些硬伤直接淘汰”集中配好并存进 M0 交接仓，让后面收简历、查假、打分、笔试、面试全都照同一把尺子执行。
- **归属路径 (`owned_paths`)**：`docs/modules/M1-blueprint-gates/**`, `backend/aihr/modules/m1_blueprint_gates/**`, `frontend/src/modules/m1_blueprint_gates/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m1_blueprint_gates/router.py`, `frontend/src/modules/m1_blueprint_gates/M1StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-001`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m1_blueprint_gates.py`

## `CD-002` M2 简历收集与隐私脱敏 (m2_ingestion_redaction)（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M2 收简历与脱敏：接纳投递与批量导入，拦截坏件与白字作弊，隐去姓名联系方式送去查假。
- **通俗详解 (`plain_detail`)**：提供候选人网页投递入口和 HR 单份/ZIP 压缩包批量上传：先检查岗位在 M1 中是否已配置，再自动排查乱码损坏文件（单独停在隔离区等重传）和 1 号白字隐藏作弊指令，最后把“真实姓名邮箱”和“隐去个人信息的盲评简历”拆成两份存入 M0，自动通知 M3 开始查假。
- **设计初衷 (`design_rationale`)**：先把好简历入口第一关：核对投递的岗位是否存在，拦住打不开的乱码文件和塞了隐藏白字骗 AI 给高分的简历，并把姓名联系方式单独锁起来，只把隐去身份的干净简历交给后面查假打分。
- **归属路径 (`owned_paths`)**：`docs/modules/M2-ingestion-redaction/**`, `backend/aihr/modules/m2_ingestion_redaction/**`, `frontend/src/modules/m2_ingestion_redaction/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m2_ingestion_redaction/router.py`, `frontend/src/modules/m2_ingestion_redaction/ApplyPage.tsx`, `frontend/src/modules/m2_ingestion_redaction/M2StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-002`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m2_ingestion_redaction.py`

## `CD-003` M3 简历查假与代码核验 (m3_static_forensics)（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M3 简历与代码查假：排查夸大数字、时间造假、培训班套模板与空壳代码仓，生成疑点清单。
- **通俗详解 (`plain_detail`)**：自动接收 M2 脱敏后的简历，对照 M1 的岗位防伪词库做五项体检：① 业绩数字有没有前后对比基线 ② 有没有真实踩坑和取舍细节 ③ 写的技术年份是不是还没发布就“提前用上了” ④ 是不是和培训班烂大街简历高度撞车 ⑤ 附带的 GitHub 代码仓是不是空壳假项目。查完把所有疑点存入 M0 交给后续环节。
- **设计初衷 (`design_rationale`)**：专门给简历挤水分、找破绽，本身不急着下淘汰结论，而是把查出来的所有疑点和假代码证据整理成清单，同时送给 M4 算可信度、M6 出针对性笔试题、M7 面试重点追问和 M8 终审报告。
- **归属路径 (`owned_paths`)**：`docs/modules/M3-static-forensics/**`, `backend/aihr/modules/m3_static_forensics/**`, `frontend/src/modules/m3_static_forensics/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m3_static_forensics/router.py`, `frontend/src/modules/m3_static_forensics/M3StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-003`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-004`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m3_static_forensics.py`

## `CD-004` M4 简历打分与初筛分流 (m4_scoring_router)（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M4 简历打分分流：有原文依据才给分，按“能力分 × 可信度”分出进笔试、待复核或淘汰。
- **通俗详解 (`plain_detail`)**：自动接过 M3 的查假结果，严格核对每一项能力得分在简历里有没有原话依据（找不出原话一律降回基础分），同时分开计算“技术能力分”和“真实可信度”，把候选人清晰分流为五类：直接进笔试、分高但可疑待人工复核、匹配度低归档、触犯硬红线淘汰、或接口故障暂停重试，并把待处理名单自动转给 M5。
- **设计初衷 (`design_rationale`)**：综合岗位标准（M1）、简历原文（M2）和查假报告（M3）客观算分：没有简历原文佐证绝不虚给高分，“能力强但有可疑水分”的人不直接一棒子打死，而是分流给 HR 人工看一眼。
- **归属路径 (`owned_paths`)**：`docs/modules/M4-scoring-router/**`, `backend/aihr/modules/m4_scoring_router/**`, `frontend/src/modules/m4_scoring_router/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m4_scoring_router/router.py`, `frontend/src/modules/m4_scoring_router/M4StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-004`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-005`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m4_scoring_router.py`

## `CD-005` M5 人工复核与考试发信 (m5_outbox_gate)（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M5 复核与发通知：人工拍板可疑高分简历，审核发送笔试/面试邮件并激活专属考试链接。
- **通俗详解 (`plain_detail`)**：一边承接 M4 送来的初筛过线与待复核名单，一边承接 M6 笔试及格后回流的名单：HR 在这里对可疑简历一键拍板“放行或淘汰”，系统自动核对 M2 里的候选人邮箱是否真实有效，经 HR 预览确认发送（或设为全自动发送）后，正式激活专属笔试/面试链接供 M6、M7 验证放行。
- **设计初衷 (`design_rationale`)**：全流程的人工把关与对外发信总闸门：既负责给初筛可疑高分简历拍板、发出笔试邀请，也负责在笔试通过后发出面试邀请；只要这里没点批准发出，后面的笔试和面试链接就打不开。
- **归属路径 (`owned_paths`)**：`docs/modules/M5-outbox-gate/**`, `backend/aihr/modules/m5_outbox_gate/**`, `frontend/src/modules/m5_outbox_gate/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m5_outbox_gate/router.py`, `frontend/src/modules/m5_outbox_gate/M5StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-005`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-006`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m5_outbox_gate.py`

## `CD-006` M6 防代写在线实战笔试 (m6_adversarial_exam)（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M6 防代写实战笔试：35 分钟在线代码排障 + 项目改写 + 交卷即问 90 秒本人改动点。
- **通俗详解 (`plain_detail`)**：候选人点开 M5 已激活的笔试链接后，系统结合他在 M3 暴露的简历核心疑点生成 35 分钟专属考卷：① 修真实多文件代码 Bug（只用 AI 糊弄表面报错会踩中隐藏陷阱）② 结合本人简历项目写容错改写方案（自动提取他承诺的技术参数存档）③ 交卷瞬间弹窗限时 90 秒追问刚才改动的具体代码行。判卷及格后自动通知 M5 发面试邀请。
- **设计初衷 (`design_rationale`)**：专门对付“把题目复制给 ChatGPT 代写”：每人题目变量不同、表面报错背后藏着日志暗桩，刚点交卷立刻弹窗限时 90 秒追问他刚改的那几行代码；考过自动通知 M5 准备发面试信，并把笔试写下的方案留给 M7 面试核对。
- **归属路径 (`owned_paths`)**：`docs/modules/M6-adversarial-exam/**`, `backend/aihr/modules/m6_adversarial_exam/**`, `frontend/src/modules/m6_adversarial_exam/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m6_adversarial_exam/router.py`, `frontend/src/modules/m6_adversarial_exam/ExamPage.tsx`, `frontend/src/modules/m6_adversarial_exam/M6StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-006`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-007`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m6_adversarial_exam.py`

## `CD-007` M7 免摄像头 AI 追问面试 (m7_redblue_interview)（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M7 AI 追问面试：免开摄像头，紧盯简历疑点与笔试回答层层深挖，25 秒快问防 AI 提词器。
- **通俗详解 (`plain_detail`)**：验证 M5 面试链接有效后开启语音/打字+小画板面试间（全程免开摄像头）：后台把“策划追问方向”、“只提问不打分的面试官”和“独立核对证据扣分的评审员”彻底分开——答空话就顺着同一题往深里追，抛似是而非的技术说法测他懂不懂，拿他笔试写过的参数当面核对前后矛盾，发现疑似看 AI 提词器立刻切 25 秒短问题快问；面完自动通知 M8 出终审报告。
- **设计初衷 (`design_rationale`)**：不用开摄像头也能问穿水分和 AI 提词器：左手拿着 M3 查出的简历疑点、右手拿着 M6 笔试刚写下的技术方案，一旦面试吹牛与前面写的自相矛盾当场点破，发现长停顿念稿特征就切 25 秒快问打断。
- **归属路径 (`owned_paths`)**：`docs/modules/M7-redblue-interview/**`, `backend/aihr/modules/m7_redblue_interview/**`, `frontend/src/modules/m7_redblue_interview/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m7_redblue_interview/router.py`, `frontend/src/modules/m7_redblue_interview/InterviewPage.tsx`, `frontend/src/modules/m7_redblue_interview/M7StudioPanel.tsx`
- **承接功能节点 (`function_ids`)**：`FN-007`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-008`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m7_redblue_interview.py`

## `CD-008` M8 终审报告与招聘漏斗 (m8_executive_dossier)（分层：`domain` · 待开发）

- **白话一句话职责 (`plain_summary`)**：M8 终审报告与漏斗：并排对比简历、笔试、面试三关真实表现，给出录用建议与全流程人数漏斗。
- **通俗详解 (`plain_detail`)**：在笔试或面试结束后，自动从 M0 交接仓只读汇总 M1..M7 全部记录：顶部展示从收简历、初筛、发信、笔试、面试到推荐录用的全流程人数转化漏斗；下方按挤干水分后的真实能力分排列候选人，点开报告即可查看“简历说法 × 笔试实测 × 面试回答”三方对比表、最关键的 3 处攻防记录，以及给真人终面官准备的追问清单。
- **设计初衷 (`design_rationale`)**：把前面所有环节攒下来的真实证据一次性摆到老板面前：简历怎么吹的、笔试代码怎么写的、面试追问怎么答的三栏并排对照，一眼看清挤掉了多少水分，连真人终面该追问哪三句话都准备好。
- **归属路径 (`owned_paths`)**：`docs/modules/M8-executive-dossier/**`, `backend/aihr/modules/m8_executive_dossier/**`, `frontend/src/modules/m8_executive_dossier/**`
- **核心入口符号 (`entrypoints`)**：`backend/aihr/modules/m8_executive_dossier/router.py`, `frontend/src/modules/m8_executive_dossier/M8StudioPanel.tsx`, `frontend/src/modules/m8_executive_dossier/ExecutiveDossierDialog.tsx`
- **承接功能节点 (`function_ids`)**：`FN-008`
- **允许依赖模块**：`CD-000`
- **严禁依赖模块 (`forbidden_dependencies`)**：`CD-001`, `CD-002`, `CD-003`, `CD-004`, `CD-005`, `CD-006`, `CD-007`
- **配套测试路径 (`test_paths`)**：`tests/modules/test_m8_executive_dossier.py`

