# AIHR 九模块工作逻辑解耦与跨模块显式交接总宪章（00-BASELINE-CHARTER）

- **版本**：`v1.0-coupled-baseline`（2026-12-25）
- **核心架构准则**：**解耦的是模块内部怎么算的工作逻辑，绝不抹杀模块之间客观存在的上下游依赖与交接耦合**。本系统将全链路拆分为 **`M0` 交接微内核 + `M1..M8` 八大业务模块**：各模块内部算法与私有工作表（`m{i}_*`）物理隔离禁互穿，而跨模块数据读取、前置准入握手与阶段流转全部通过 `M0` 的 **`EnvelopeDepot`（信封交接仓）** 与 **`HandoffBus`（双模阶段交接事件总线）** 显式强类型完成。

---

## 一、五条三档文档对齐与交接闭合准则（全模块强制执行）

所有模块 `M0..M8` 必须通过同目录下的 `design.md`、`functional.md`、`implementation.md` 三份正交文档定义，满足以下五条实质对齐标准：

1. **视角正交且必含上下游交接契约（严禁车轱辘话复读、严禁写成断头孤岛）**：
   - `design.md`（**设计档 · 内部机制与上下游耦合边界**）：回答“为什么这么设计、内部核心算法与守卫是什么、**强依赖上游哪几个交接信封与前置状态、产出的信封与事件交接给哪几个下游模块（改了本模块会波及谁）**”。
   - `functional.md`（**功能档 · 可见工作流、交接反馈与现场演示**）：回答“用户在界面看到什么工作流节点、**四段式沙盘如何同屏呈现『上游交接输入 → 内部步进 → 下游交接输出与触发事件』**、内置哪几组正/反攻防样本回放（`DEMO-*`）、前置交接未就绪（HTTP `409`）或异常如何提示”。
   - `implementation.md`（**实现档 · 独立写集、`Depot/HandoffBus` 接线签名与任务单**）：回答“只准读写哪几个目录文件、**如何向 `EnvelopeDepot` 读写信封并向 `HandoffBus` 订阅/发布交接事件**、精确类/API/表签名是什么、哪几条测试 `TC-*` 验证内部逻辑与跨模块交接握手”。
2. **同源主干号 `1:1` 双向全射（正向零黑盒、反向零私货）**：
   - 同一模块第 `k` 项能力统一编号：`Mx-DES-0k` ↔ `Mx-FN-0k`（绑定 `Mx-DEMO-*`）↔ `Mx-IMPL-0k` + `Mx-TC-0k`。
3. **统一领域词汇、八大信封与七类交接事件一字不差**：所有信封类名、字段名、状态枚举、交接事件名与阻断错误码均以本文档第二节和第三节为唯一权威词典。
4. **异常、前置阻断与对抗分支三档同步闭环**：前置交接未就绪（`HandoffPreconditionError` -> HTTP `409`）、乱码隔离（`QUARANTINE_RETRY`）、白字越狱、无效邮箱阻断、表面诱饵补丁、沙箱超时、提词器 `25s` 打断与对话越狱等分支在三档同步闭合。
5. **契约变更沿耦合链联动**：修改任一模块的交接信封字段或前置握手规则前，必须先按第三节耦合传导表核查所有下游消费模块，同步修订关联三档文档并经基线审批后再动源码。

---

## 二、跨模块唯一数据载荷：八大不可变交接信封（Canonical Envelopes）

业务模块之间**严禁互相 `import` 内部私有代码（`backend/aihr/modules/mX_*` 禁止 import `mY_*`）或直查对方 `m{i}_*` 私有工作表**；所有对外交接产物必须封装为 `backend/aihr/kernel/envelopes.py` 中的 `frozen=True` 不可变信封，并统一存入 `M0` `EnvelopeDepot`（内核表 `m0_envelopes`）：

| 信封契约名称 | 唯一生产模块 | 下游强依赖消费模块（耦合波及面） | 核心交接载荷字段（Canonical Fields） |
|---|---|---|---|
| `BlueprintSnapshot` | `M1` | `M2, M3, M4, M5, M6, M7, M8` | `slug`, `title`, `department`, `summary`, `rubric_dimensions[]`, `tech_release_catalog{}`, `template_skeletons[]`, `hard_requirements`, `thresholds{pass_cap, gray_auth, exam_pass}`, `outbound_mode`, `exam_cartridge_id`, `interview_playbook_id`, `version` |
| `ParsedResumeEnvelope` | `M2` | `M3, M4`(仅 `blind_eval_view`), `M5, M8`(受控读 `identity_vault`) | `candidate_id`, `job_slug`, `blueprint_version`, `source_sha256`, `source_filename`, `channel`, `parse_status` (`OK` \| `QUARANTINE_RETRY`), `quarantine_reason`, `tampering_signals[]`, `identity_vault{raw_name, raw_email, email_verified, verification_reason}`, `blind_eval_view{redacted_text, time_spans[], repo_urls[]}` |
| `ForensicLedgerEnvelope` | `M3` | `M4`(置信度账单), `M6`(模块 B 题源), `M7`(`HYP-*` 追问靶单), `M8`(静态证据列) | `candidate_id`, `job_slug`, `claims[]` (`metric_category`, `scar_anchors[]`, `ownership_level`), `external_proofs[]` (`probe_status`, `flags[]`, `evidence_locations[]`), `timeline_overlaps[]`, `anachronisms[]`, `homogeneity_matches[]`, `buzzword_count`, `initial_hypotheses[]` |
| `ScoringRouteEnvelope` | `M4` | `M5`(灰区拍板与笔试待发函), `M8`(初筛表观能力基线分) | `candidate_id`, `job_slug`, `blueprint_version`, `analysis_mode`, `dimension_scores[]` (`raw_level`, `effective_level`, `evidence_quote`, `downgraded`), `capability_score`, `authenticity_confidence`, `confidence_adjustments[]`, `risk_tier`, `hard_gate_hits[]`, `route_decision` (`QUARANTINE_RETRY` \| `HARD_REJECTED` \| `ARCHIVED_LOW_FIT` \| `PAUSED_GRAY_REVIEW` \| `EXAM_ELIGIBLE`), `routing_reason` |
| `InvitationTokenEnvelope` | `M5` | `M6`(`EXAM` 开考准入握手), `M7`(`INTERVIEW` 开面准入握手), `M8`(触达时间线) | `outbox_id`, `candidate_id`, `job_slug`, `invite_type` (`EXAM` \| `INTERVIEW`), `outbox_status` (`PENDING_APPROVAL` \| `SENT` \| `BLOCKED_INVALID_EMAIL`), `signed_token`, `workbench_path`, `approved_by`, `sent_at` |
| `ExamAssessmentEnvelope` | `M6` | `M5`(过线回流签发面试函), `M7`(`locked_commitments` 供词对质), `M8`(笔试实测列) | `exam_session_id`, `candidate_id`, `job_slug`, `cartridge_id`, `exam_status` (`IN_PROGRESS` \| `AWAITING_DEFENSE` \| `GRADED` \| `EXPIRED`), `module_a_score`, `module_a_breakdown{}`, `module_b_score`, `locked_commitments[]`, `module_c_score`, `blind_qa_records[]`, `exam_total_score`, `passed`, `flags[]` (`SUSPECTED_AI_PROXY_EXAM`, `PROMPT_INJECTION_ATTEMPT`), `hard_gate_hit` |
| `InterviewAssessmentEnvelope` | `M7` | `M8`(终审卷宗合成与水分挤压定级) | `interview_session_id`, `candidate_id`, `job_slug`, `playbook_id`, `interview_status` (`IN_PROGRESS` \| `COMPLETED`), `turns[]` (`tactic`, `funnel_level`, `turn_mode`, `question`, `answer`, `whiteboard`, `telemetry`, `verdict`), `resolved_hypotheses[]`, `verified_capability_score`, `verified_authenticity_confidence`, `flags[]` (`BAIT_SWALLOWED`, `BAIT_DEFEATED`, `TELEPROMPTER_SUSPECTED`, `PROMPT_INJECTION_ATTEMPT`) |
| `ExecutiveDossierEnvelope` | `M8` | 招聘终审负责人 / 老板端拍板消费 | `dossier_id`, `candidate_id`, `job_slug`, `verdict_tier` (`STRONG_RECOMMEND` \| `RECOMMEND_DOWNGRADED` \| `GRAY_HUMAN_REVIEW` \| `REJECT_FABRICATION` \| `REJECT_CAPABILITY`), `claimed_capability_score`, `verified_capability_score`, `water_squeezed_delta`, `authenticity_confidence`, `ai_usage_profile`, `claim_reality_matrix[]`, `decisive_moments[]`, `final_round_ammo[]`, `summary` |

---

## 三、跨模块交接基础设施与全链路有向交接矩阵（`EnvelopeDepot` + `HandoffBus`）

### 3.1 `M0` 内核三大交接原语（解决“不准直接 import 对方时怎么合法拿数据、怎么自动往下推”）
1. **`EnvelopeDepot`（`backend/aihr/kernel/depot.py`，内核表 `m0_envelopes`）**：
   - 上游模块完成本阶段计算后，调用 `depot.publish(envelope)` 原子封存只读交接信封；
   - 下游模块通过强类型契约方法读取前置交接物：`require_blueprint(job_slug)`、`require_parsed_resume(candidate_id, require_ok=True)`、`get_forensic_ledger(candidate_id)`、`require_scoring_route(candidate_id)`、`require_active_invitation(signed_token, expected_type)`、`get_exam_assessment(candidate_id)`、`get_interview_assessment(candidate_id)`；
   - **前置握手硬守卫**：凡前置信封缺失或状态不满足准入条件（如简历处于 `QUARANTINE_RETRY` 却调 `M3` 取证，或发函处于 `PENDING_APPROVAL` 未批复却调 `M6/M7` 开考/开面），`EnvelopeDepot` 统一抛出 `HandoffPreconditionError(missing_stage, expected_status, detail)`，由内核异常处理器统一映射为 **HTTP `409 Conflict`**。
2. **`HardGateEvaluatorPort`（`M1` 向 `M0` 注册的只读硬门禁求值端口）**：
   - `M1` 启动时向内核注册确定性硬门禁求值器句柄；`M4` 初筛与 `M6` 逾期扫描通过 `depot.evaluate_hard_gates(blueprint, gate_input) -> list[HardGateHit]` 调用，既无需 `from aihr.modules.m1... import ...`，又确保全系统硬淘汰规则唯一真源归属 `M1`。
3. **`HandoffBus`（`backend/aihr/kernel/handoff.py`，内核表 `m0_handoff_events`）**：
   - **正式运行自动级联（`cascade=True`）**：上游发布交接事件后，总线按订阅表同步推进已挂载的下游模块；遇到人工闸门（`PAUSED_GRAY_REVIEW`、`PENDING_APPROVAL`）或异常隔离（`QUARANTINE_RETRY`）确定性停驻；若下游模块尚未开发挂载，记录 `status="AWAITING_DOWNSTREAM_MODULE"` 安全停靠，零崩溃、零丢单。
   - **单模块沙盘隔离喂入（`cascade=False`）**：在 `/studio/m{i}` 运行单模块 `DEMO-*` 时，向临时隔离 `EnvelopeDepot` 预置上游标准信封夹具，完整呈现「接收了什么上游交接信封 → 内部每步守卫 → 产出了什么下游交接信封与事件」。

### 3.2 七类跨模块交接事件与级联停驻总表

| 交接事件名 (`event_type`) | 发布模块 | 携带信封 | 自动级联订阅模块与交接动作 | 确定性停驻 / 阻断条件 |
|---|---|---|---|---|
| `blueprint.published` | `M1` | `BlueprintSnapshot(vN)` | 写入 `EnvelopeDepot` 最新激活版本并刷新 `HardGateEvaluatorPort` | 维度权重非法时 `422` 拒绝发布，保留旧版快照 |
| `resume.parsed` | `M2` | `ParsedResumeEnvelope` | 当 `parse_status == "OK"` 时自动触发 **`M3.inspect(candidate_id)`** | 若 `parse_status == "QUARANTINE_RETRY"` 原地停驻隔离区，不触发 `M3` |
| `forensics.completed` | `M3` | `ForensicLedgerEnvelope` | 自动触发 **`M4.evaluate(candidate_id)`**（同时留存 `HYP-*` 供 `M6/M7/M8` 消费） | 前置简历非 `OK` 时 `409` 阻断 |
| `scoring.routed` | `M4` | `ScoringRouteEnvelope` | 当 `route_decision in ("EXAM_ELIGIBLE", "PAUSED_GRAY_REVIEW")` 时自动触发 **`M5.ingest_scoring_route`** | `HARD_REJECTED` / `ARCHIVED_LOW_FIT` 终态归档；`QUARANTINE_RETRY` 停驻待重评 |
| `invitation.updated` | `M5` | `InvitationTokenEnvelope` | 当 `outbox_status == "SENT"` 时正式解锁 **`M6` 开考** 或 **`M7` 开面** 准入握手 | `PAUSED_GRAY_REVIEW` 与 `APPROVAL_GATE` 下 `PENDING_APPROVAL` 停驻等人批复；`email_verified=False` 阻断为 `BLOCKED_INVALID_EMAIL` |
| `exam.graded` | `M6` | `ExamAssessmentEnvelope` | ① 当 `passed == True` 时自动回流触发 **`M5.enqueue_interview_after_exam`** 入列面试函；② 触发 **`M8`** 刷新阶段性卷宗；③ 留存 `locked_commitments[]` 供 **`M7`** 对质 | 未批复令牌开考 `409` 阻断；未达线或 `GATE_EXAM_EXPIRED` 终态归档不发面试函 |
| `interview.completed` | `M7` | `InterviewAssessmentEnvelope` | 自动触发 **`M8.synthesize(candidate_id)`** 汇聚 `M1..M7` 全套信封生成终审 `ExecutiveDossierEnvelope` | 未批复面试令牌开面 `409` 阻断 |

---

## 四、物理目录隔离规范与有向依赖 DAG

```text
aihr/
├── backend/aihr/
│   ├── kernel/                         # 归属 M0：envelopes.py, depot.py, handoff.py, db_core.py, security.py, llm_gateway.py, registry.py
│   ├── app.py                          # 归属 M0：薄挂载器，装配 EnvelopeDepot + HandoffBus 并挂载已开发模块路由与订阅处理器
│   └── modules/
│       ├── m0_studio/                  # M0 交接拓扑、交接事件追踪与全局健康 API (/api/m0/*, 表 m0_envelopes, m0_handoff_events)
│       ├── m1_blueprint_gates/         # M1 独占内部逻辑 (/api/m1/*, 私有表 m1_blueprints -> 发布至 m0_envelopes)
│       ├── m2_ingestion_redaction/     # M2 独占内部逻辑 (/api/m2/*, 私有表 m2_parsed_resumes -> 交接 M3/M4/M5/M8)
│       ├── m3_static_forensics/        # M3 独占内部逻辑 (/api/m3/*, 私有表 m3_forensic_ledgers, m3_lsh_buckets -> 交接 M4/M6/M7/M8)
│       ├── m4_scoring_router/          # M4 独占内部逻辑 (/api/m4/*, 私有表 m4_scoring_routes -> 交接 M5/M8)
│       ├── m5_outbox_gate/             # M5 独占内部逻辑 (/api/m5/*, 私有表 m5_outbox, m5_gray_reviews <-> 双向握手 M6/M7)
│       ├── m6_adversarial_exam/        # M6 独占内部逻辑 (/api/m6/*, 私有表 m6_exam_sessions -> 回流 M5 + 供词锁交接 M7/M8)
│       ├── m7_redblue_interview/       # M7 独占内部逻辑 (/api/m7/*, 私有表 m7_interview_sessions -> 交接 M8)
│       └── m8_executive_dossier/       # M8 独占内部逻辑 (/api/m8/*, 私有表 m8_executive_dossiers <- 纯只读汇聚 M1..M7)
├── frontend/src/
│   ├── kernel/                         # 归属 M0：有向交接拓扑画布 TopologyBar、四段式交接步进播放器 StepPlayer、NativeDialog
│   └── modules/
│       └── m1_blueprint_gates .. m8_executive_dossier  # 各模块业务操作面 + 四段式交接演示沙盘
└── tests/modules/
    └── test_m0_kernel_studio.py .. test_m8_executive_dossier.py  # 既测模块内部逻辑，也用真实 EnvelopeDepot+HandoffBus 测上下游交接握手！
```

---

## 五、按有向依赖拓扑逐模块下发排期（每次仅下发一个模块）

1. **Batch 1 — `M0` 微内核、信封交接仓与事件级联底座**：搭好八大冻结信封、`EnvelopeDepot`、`HandoffBus` 与 `/studio` 四段式交接沙盘外壳。
2. **Batch 2 — `M1` 岗位蓝图标尺源与硬门禁求值端口**：向交接仓发布 `ai-agent-engineer` 与可替换岗位快照，注册确定性硬门禁端口。
3. **Batch 3 — `M2` 防注入简历采集、双态脱敏与 `resume.parsed` 交接**：校验 `M1` 岗位标尺，完成乱码隔离、白字越狱捕获、双态脱敏并写入交接仓。
4. **Batch 4 — `M3` 五探针静态取证接单与多路疑点交接**：自动接单 `M2` 盲审简历并结合 `M1` 防伪字典产出五探针账本，打通 `M2 → M3` 自动级联。
5. **Batch 5 — `M4` 原文引证双轴算分与 `scoring.routed` 交接**：自动接单 `M3` 账本，结合 `M1` 硬门禁与 `M2` 原文引号输出四象限五态分流，打通 `M2 → M3 → M4` 级联。
6. **Batch 6 — `M5` 灰区拍板、发函安全闸门与激活令牌双向握手**：承接 `M4` 过线/灰区流转，核验 `M2` 真回邮并经 `APPROVAL_GATE` 激活 `SENT` 态通行令牌。
7. **Batch 7 — `M6` 三段式灰盒笔试、`LockedCommitment` 供词锁定与面试发函回流**：握手 `M5` 激活令牌与 `M3` 疑点完成净空沙箱考评与 `90s` 本人 Diff 追问，过线自动回流 `M5` 入列面试待发函。
8. **Batch 8 — `M7` 三权分立红蓝对抗面试与跨阶段供词对质**：握手 `M5` 面试令牌，合围 `M3` 静态疑点与 `M6` 笔试锁定供词执行五级剥洋葱与 `25s` 反提词器对抗。
9. **Batch 9 — `M8` 全链路信封汇聚、法庭级三维终审卷宗与九模块合龙**：自动接单完赛事件，只读汇聚 `M1..M7` 全套交接信封交付终审卷宗与全局转化漏斗。
