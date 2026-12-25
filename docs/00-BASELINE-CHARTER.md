# AIHR 十一模块工作逻辑解耦与跨模块显式交接总宪章（00-BASELINE-CHARTER）

- **版本**：`v2.0-11-module-baseline`（2026-12-26）
- **核心架构准则**：**解耦的是模块内部怎么算的工作逻辑，绝不抹杀模块之间客观存在的上下游依赖与交接耦合**。本系统将全链路升级为 **`M0` 交接底座 + `M1..M8` 业务主干 + `M9` 招聘全景知识库 + `M10` 筛查经验观察与自进化引擎** 共 **11 个模块**：各模块内部逻辑与私有工作表（`m{i}_*`）物理隔离禁互穿，跨模块数据读取、前置准入握手、只读内核端口调用与阶段流转全部通过 `M0` 的 **`EnvelopeDepot`（档案交接仓）** 与 **`HandoffBus`（阶段交接事件总线）** 显式强类型完成。

---

## 一、五条三档文档对齐与核心铁律（全模块强制执行）

所有模块 `M0..M10` 必须通过同目录下的 `design.md`、`functional.md`、`implementation.md` 三份正交文档定义：

1. **视角正交且必含上下游交接契约**：`design.md` 写机制与上下游耦合波及面；`functional.md` 写纯中文可见工作流、四格演示沙盘与 `DEMO-*` 剧本；`implementation.md` 写白名单写集、禁改路径、`EnvelopeDepot / HandoffBus / 内核端口` 接线签名与 `1:1` 自动化测试单。
2. **同源主干号 `1:1` 双向全射**：同一模块第 `k` 项能力统一编号：`Mx-DES-0k` ↔ `Mx-FN-0k`（绑定 `Mx-DEMO-*`）↔ `Mx-IMPL-0k` + `Mx-TC-0k`。
3. **统一领域词汇、10 大信封、9 类交接事件与 3 个内核端口一字不差**。
4. **两条 `M3` 最高铁律（`BND-005`）**：
   - **`M3` 研判全量 LLM 化**：所有语义核查、指标合理性、亲历感判断、雷同定性、原创/套壳评估与产品体验打分**必须 100% 由 LLM 深度审查完成**，严禁用正则/关键词规则冒充审查结论；LLM 不可用一律停驻 `QUARANTINE_RETRY`；
   - **`M3` 盲盒真实用户测试**：Docker 部署启动候选人软件后，测试 Agent **严禁读取该仓库的 README、功能文档、设计文档或源代码**，必须纯黑盒以首次使用的真实用户身份完整评测产品动线、使用逻辑、用户体验与异常容错。
5. **契约变更沿耦合链联动**：修改任一模块的交接信封字段、内核端口或前置握手规则前，必须先按耦合传导表核查所有下游消费模块，同步修订三档文档并经基线审批后再动源码。

---

## 二、跨模块唯一数据载荷：十大不可变交接信封（Canonical Envelopes）

业务模块之间**严禁互相 `import` 内部私有代码（`backend/aihr/modules/mX_*` 禁止 import `mY_*`）或直查对方 `m{i}_*` 私有表**；所有对外交接产物统一封装为 `backend/aihr/kernel/envelopes.py` 中的 `ConfigDict(frozen=True)` 不可变信封，存入 `M0` `EnvelopeDepot`（内核表 `m0_envelopes`）：

| 信封契约名称 | 唯一生产模块 | 下游强依赖消费模块 | 核心交接载荷字段（Canonical Fields） |
|---|---|---|---|
| `BlueprintSnapshot` | `M1` | `M2, M3, M4, M5, M6, M7, M8, M9, M10` | `slug`, `title`, `department`, `summary`, `rubric_dimensions[]`（6 维，单维权重 `<= 25%`）, `tech_release_catalog{}`, `template_skeletons[]`, `hard_requirements`, `thresholds{pass_cap, gray_auth, exam_pass, max_dim_weight}`, `outbound_mode`, `exam_cartridge_id`（默认 `ai-agent-lightweight-v1`）, `exam_duration_minutes`（默认 `18`）, `interview_playbook_id`, `interview_focus_policy{warn_limit, critical_limit}`, `version` |
| `ParsedResumeEnvelope` | `M2` | `M3, M4`(仅 `blind_eval_view`), `M9`(仅 `blind_eval_view`), `M5, M8`(受控读 `identity_vault`) | `candidate_id`, `job_slug`, `blueprint_version`, `source_sha256`, `source_filename`, `channel`, `parse_status` (`OK` \| `QUARANTINE_RETRY`), `quarantine_reason`, `tampering_signals[]`, `identity_vault{raw_name, raw_email, email_verified, verification_reason}`, `blind_eval_view{redacted_text, time_spans[], repo_urls[]}` |
| `KnowledgeSyncEnvelope` | `M9` | `M3, M7, M10, M8` | `doc_id`, `asset_type` (`CANDIDATE_RESUME` \| `PROJECT_SLICE` \| `GOLD_BENCHMARK_RESUME` \| `TECH_STACK_GRAPH` \| `TEMPLATE_AND_OSS_FINGERPRINT` \| `FREEFORM_INTEL`), `job_slug`, `source_ref`, `title`, `tags[]`, `tech_stack[]`, `content_digest`, `index_status` (`INDEXED` \| `UPDATED` \| `ARCHIVED`), `version` |
| `EvolutionRuleEnvelope` | `M10` | `M3, M4, M7, M9` | `rule_id`, `version`, `job_slug`, `target_stage` (`M3_REVIEW_APPENDIX` \| `M4_WEIGHT_HINT` \| `M7_PROBE_FOCUS`), `title`, `judgment_guide`, `positive_examples[]`, `negative_examples[]`, `shadow_backtest{caught_risk_count, gold_false_positive_rate, sample_size}`, `status` (`ACTIVE` \| `ROLLED_BACK` \| `DISABLED`), `approved_by` |
| `ForensicLedgerEnvelope` | `M3` | `M4`(六维算分), `M6`(短设计题源), `M7`(四源对质弹药), `M8`(终审证据列), `M10`(经验线索观察) | `candidate_id`, `job_slug`, `analysis_mode` (`LLM_FULL_REVIEW` \| `QUARANTINE_RETRY`), `mandatory_five_reviews{metrics_logic, engineering_scar, timeline_tech_fit, kb_similarity_benchmark, repo_and_product_check}`, `open_ended_insights[]`, `kb_similarity_and_benchmark{matches[], llm_verdict, benchmark_gap_summary}`, `repo_audits[]` (`repo_url`, `originality_tier` [`ORIGINAL_PERSONAL_TOY` \| `ORIGINAL_FULL_PROJECT` \| `OSS_COSMETIC_FORK` \| `OSS_SUBSTANTIVE_CONTRIBUTION` \| `NO_PUBLIC_REPO`], `oss_upstream_diff{upstream_repo, net_changed_files, diff_summary, llm_contribution_assessment}`, `agentops_tier_and_checks{tier, triggered_checks[], readme_vs_runtime_gaps[], score}`, `docker_blind_ux_report{boot_status, docs_blocked_verified, journey_score, logic_score, ux_score, error_recovery_score, completeness_score, user_trace[], screenshots[], found_bugs[]}`), `initial_hypotheses[]`, `observation_candidates[]`, `applied_evolution_rule_ids[]` |
| `ScoringRouteEnvelope` | `M4` | `M5`(灰区拍板与笔试待发函), `M8`(初筛六维基线分), `M10`(偏差观察) | `candidate_id`, `job_slug`, `blueprint_version`, `analysis_mode`, `dimension_scores[]`（6 维，`raw_level`, `effective_level`, `evidence_quote`, `downgraded`, `raw_weight`, `effective_weight`, `is_missing`）, `weight_cap_verified` (`max_effective_weight <= 0.25`), `coverage_ratio`（如 `4/6` 或 `6/6`）, `adjustments[]`（含衰减系数与单信号封顶记录）, `capability_score`, `authenticity_confidence`, `total_balanced_score`, `risk_tier`, `hard_gate_hits[]`, `route_decision` (`QUARANTINE_RETRY` \| `HARD_REJECTED` \| `ARCHIVED_LOW_FIT` \| `PAUSED_GRAY_REVIEW` \| `EXAM_ELIGIBLE`), `routing_reason` |
| `InvitationTokenEnvelope` | `M5` | `M6`(`EXAM` 准入), `M7`(`INTERVIEW` 准入), `M8`(触达时间线), `M10`(纠偏记录) | `outbox_id`, `candidate_id`, `job_slug`, `invite_type` (`EXAM` \| `INTERVIEW`), `outbox_status` (`PENDING_APPROVAL` \| `SENT` \| `BLOCKED_INVALID_EMAIL`), `signed_token`, `workbench_path`, `approved_by`, `sent_at` |
| `ExamAssessmentEnvelope` | `M6` | `M5`(过线回流面试函), `M7`(`design_notes[]` 延展追问), `M8`(笔试实测列), `M10`(偏差观察) | `exam_session_id`, `candidate_id`, `job_slug`, `cartridge_id`, `duration_minutes` (`18`), `exam_status` (`IN_PROGRESS` \| `GRADED` \| `EXPIRED`), `part1_code_score`, `part1_test_breakdown{}`, `part2_design_score`, `design_notes[]`, `exam_total_score`, `passed`, `basic_telemetry{blur_count, max_paste_chars, smoke_runs, note_only}`, `hard_gate_hit` |
| `InterviewAssessmentEnvelope` | `M7` | `M8`(终审卷宗合成), `M10`(偏差观察) | `interview_session_id`, `candidate_id`, `job_slug`, `playbook_id`, `interview_status` (`IN_PROGRESS` \| `COMPLETED`), `turns[]` (`depth_level` `D1..D7`, `tactic`, `source_ammo_ref`, `question`, `answer`, `whiteboard`, `verdict`), `resolved_hypotheses[]`, `anti_cheat_events[]` (`COPY_BLOCKED` \| `PASTE_BLOCKED` \| `IME_ANOMALY` \| `SPLIT_SCREEN_SUSPECTED` \| `FULLSCREEN_EXIT` \| `WINDOW_BLUR`), `focus_violation_level` (`CLEAN` \| `WARN` \| `CRITICAL`), `verified_capability_score`, `verified_authenticity_confidence`, `flags[]` |
| `ExecutiveDossierEnvelope` | `M8` | 终审负责人 / 老板端拍板、`M9`(标杆收藏)、`M10`(闭环复盘) | `dossier_id`, `candidate_id`, `job_slug`, `verdict_tier` (`STRONG_RECOMMEND` \| `RECOMMEND_DOWNGRADED` \| `GRAY_HUMAN_REVIEW` \| `REJECT_FABRICATION` \| `REJECT_CAPABILITY`), `claimed_balanced_score`, `verified_capability_score`, `water_squeezed_delta`, `authenticity_confidence`, `product_ux_summary`, `oss_originality_summary`, `focus_violation_level`, `ai_usage_profile`, `claim_reality_matrix[]`, `decisive_moments[]`, `final_round_ammo[]`, `summary` |

---

## 三、跨模块交接基础设施（`EnvelopeDepot` + `HandoffBus` + 3 大内核只读端口）

### 3.1 `M0` 内核三大交接原语
1. **`EnvelopeDepot`（`backend/aihr/kernel/depot.py`，内核表 `m0_envelopes`）**：
   - 原子封存并强类型读取 10 类冻结信封；前置信封缺失或状态不符（如 `M2 QUARANTINE_RETRY` 简历调 `M3`、或 `M5 PENDING_APPROVAL` 令牌调 `M6/M7`）统一抛出 `HandoffPreconditionError` -> **HTTP `409 Conflict`**。
2. **三大只读内核端口（消除跨模块直接 `import`）**：
   - **`HardGateEvaluatorPort`（由 `M1` 注册）**：供 `M4` 与 `M6` 调用确定性硬门禁；
   - **`KnowledgeBasePort`（由 `M9` 注册）**：供 `M3`（拉取 Top-K 历史相似项目、开源指纹与优质标杆）、`M7`（检索雷同片段作追问参考）与 `M10`（影子回测）调用 `depot.query_knowledge(...)`；
   - **`EvolutionRulePort`（由 `M10` 注册）**：供 `M3`（注入已批准最新审查经验附录）与 `M4/M7` 读取 `depot.get_active_evolution_rules(job_slug, target_stage)`。
3. **`HandoffBus`（`backend/aihr/kernel/handoff.py`，内核表 `m0_handoff_events`）**：
   - 支持 `cascade=True`（正式自动级联，遇人工闸门或 `QUARANTINE_RETRY` 确定性停驻，下游未挂载时标 `AWAITING_DOWNSTREAM_MODULE` 优雅停靠）与 `cascade=False`（单模块 `/studio/m{i}` 沙盘隔离回放）。

### 3.2 九类跨模块交接事件总表

| 交接事件名 (`event_type`) | 发布模块 | 携带信封 | 自动级联订阅模块与交接动作 | 停驻 / 阻断条件 |
|---|---|---|---|---|
| `blueprint.published` | `M1` | `BlueprintSnapshot(vN)` | 写入 `EnvelopeDepot` 最新激活版本并刷新 `HardGateEvaluatorPort` | 维度权重超 25% 或总和非法时 `422` 拒绝发布 |
| `resume.parsed` | `M2` | `ParsedResumeEnvelope` | `parse_status == "OK"` 时并行通知 **`M3`（LLM 深度查假与实测）** 与 **`M9`（脱敏切片入知识库）** | `QUARANTINE_RETRY` 原地停驻隔离区，不触发下游 |
| `knowledge.indexed` | `M9` | `KnowledgeSyncEnvelope` | 刷新知识库检索索引，通知 `M3/M10` 新标杆或新指纹就绪 | 严禁写入实名 PII |
| `forensics.completed` | `M3` | `ForensicLedgerEnvelope` | 触发 **`M4`（六维均衡打分分流）** 与 **`M10`（采集 `observation_candidates` 线索）** | LLM 不可用时停驻 `QUARANTINE_RETRY`，绝不正则假审查 |
| `scoring.routed` | `M4` | `ScoringRouteEnvelope` | 过线/灰区自动触发 **`M5`**；全量结果通知 **`M10`** 观察分布 | 硬淘汰/低匹配归档；故障停驻 `QUARANTINE_RETRY` |
| `invitation.updated` | `M5` | `InvitationTokenEnvelope` | `outbox_status == "SENT"` 时解锁 **`M6` 开考** 或 **`M7` 开面** 准入握手 | 未批复保持 `PENDING_APPROVAL`（下游 `409`）；无效邮箱 `BLOCKED_INVALID_EMAIL` |
| `exam.graded` | `M6` | `ExamAssessmentEnvelope` | 过线自动回流 **`M5`** 生成面试待发函；刷新 **`M8`** 阶段卷宗；通知 **`M10`** 偏差观察 | 未批复令牌开考 `409` 阻断；未过线/逾期不发面试函 |
| `interview.completed` | `M7` | `InterviewAssessmentEnvelope` | 自动触发 **`M8`** 合成终审报告；通知 **`M10`** 偏差观察 | 未批复令牌开面 `409` 阻断 |
| `dossier.synthesized` | `M8` | `ExecutiveDossierEnvelope` | 通知 **`M9`**（开放 HR 一键标星沉淀为优质标杆简历）与 **`M10`**（闭环复盘归因） | 纯只读下游通知 |
| `evolution.rule_published` | `M10` | `EvolutionRuleEnvelope` | 刷新 **`EvolutionRulePort`** 热注入 `M3` 审查附录，并归档进 **`M9`** 知识库 | 未经影子回测与人工批准禁止激活 |

*(注：`knowledge.indexed`、`dossier.synthesized`、`evolution.rule_published` 均由 `HandoffBus` 统一纳管；其中核心业务推进主干共 9 类主干事件 + `dossier.synthesized` 终审回执事件。)*

---

## 四、十一模块物理目录隔离规范

```text
aihr/
├── backend/aihr/
│   ├── kernel/                          # 归属 M0：envelopes.py, depot.py, handoff.py, db_core.py, security.py, llm_gateway.py, registry.py
│   ├── app.py                           # 归属 M0：薄挂载器，装配 EnvelopeDepot + HandoffBus + 3 大端口
│   └── modules/
│       ├── m0_studio/                   # M0 底座总控与拓扑事件 API (m0_envelopes, m0_handoff_events)
│       ├── m1_blueprint_gates/          # M1 岗位要求与淘汰红线 (m1_blueprints)
│       ├── m2_ingestion_redaction/      # M2 简历收集与隐私脱敏 (m2_parsed_resumes)
│       ├── m3_static_forensics/         # M3 全量 LLM 深度查假、AgentOPS、开源 Diff 与 Docker 盲盒实测 (m3_forensic_ledgers, m3_repo_audits, m3_docker_runs)
│       ├── m4_scoring_router/           # M4 六维均衡打分与初筛分流 (m4_scoring_routes)
│       ├── m5_outbox_gate/              # M5 人工复核与考试发信 (m5_outbox, m5_gray_reviews)
│       ├── m6_adversarial_exam/         # M6 18 分钟轻量实战笔试 (m6_exam_sessions)
│       ├── m7_redblue_interview/        # M7 免摄像头七层 AI 追问面试与防作弊护栏 (m7_interview_sessions)
│       ├── m8_executive_dossier/        # M8 终审报告与招聘漏斗 (m8_executive_dossiers)
│       ├── m9_knowledge_hub/            # M9 招聘全景知识库 (m9_kb_documents, m9_kb_chunks, m9_project_slices, m9_oss_fingerprints)
│       └── m10_evolution_observer/      # M10 筛查经验观察与自进化引擎 (m10_observations, m10_rule_proposals, m10_active_rules, m10_shadow_runs)
├── frontend/src/
│   ├── kernel/                          # 归属 M0：十一模块拓扑图 TopologyBar、四格演示框 StepPlayer、NativeDialog
│   └── modules/
│       └── m1_blueprint_gates .. m10_evolution_observer
└── tests/modules/
    └── test_m0_kernel_studio.py .. test_m10_evolution_observer.py
```

---

## 五、按有向依赖顺序的 11 步下发排期（每次仅下发一个模块）

1. **第 1 步 — `M0` 系统底座与流程总控台**
2. **第 2 步 — `M1` 岗位要求与淘汰红线**
3. **第 3 步 — `M2` 简历收集与隐私脱敏**
4. **第 4 步 — `M9` 招聘全景知识库**（前置给 `M3` 查雷同与优质标杆对比）
5. **第 5 步 — `M3` 简历深度查假、AgentOPS 与 Docker 盲盒实测（核心引擎）**
6. **第 6 步 — `M4` 六维均衡打分与初筛分流**
7. **第 7 步 — `M5` 人工复核与考试发信**
8. **第 8 步 — `M6` 18 分钟轻量实战笔试**
9. **第 9 步 — `M7` 免摄像头七层 AI 追问面试与前端防作弊护栏**
10. **第 10 步 — `M8` 终审报告与招聘漏斗**
11. **第 11 步 — `M10` 筛查经验观察与自进化引擎**（闭环观察与规则热注入）
