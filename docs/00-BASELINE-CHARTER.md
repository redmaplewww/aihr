# AIHR 九模块正交解耦总宪章与跨模块信封契约基线（00-BASELINE-CHARTER）

- **版本**：`v1.0-baseline`（2026-12-25）
- **核心目标**：彻底根除全局大杂烩文件与黑盒无演示问题，确立 **`M0` 微内核 + `M1..M8` 八大解耦业务模块** 的单向契约边界、统一词汇表、跨模块只读信封（Immutable Envelopes）及「设计 ↔ 功能 ↔ 实现」三档对齐标准。

---

## 一、五条三档文档对齐准则（全模块强制执行）

所有模块 `M0..M8` 必须且只能通过同目录下的 `design.md`、`functional.md`、`implementation.md` 三份正交文档定义，满足以下五条实质对齐标准：

1. **视角正交、各司其职（严禁换标题复读同一段话）**：
   - `design.md`（**设计档 · 机制与边界**）：回答“为什么这么设计、解决什么作弊威胁、不做什么、核心算法/状态机守卫是什么、消费和产出什么标准信封”。
   - `functional.md`（**功能档 · 可见工作流与现场演示**）：回答“用户在页面上看到什么工作流节点、每步输入触发什么界面变化、**内置哪几组正/反攻防样本一键回放演示（`DEMO-*`）**、异常如何自救”。
   - `implementation.md`（**实现档 · 独立写集与可下发任务单**）：回答“只准读写哪几个独立目录文件、精确的类/API/表结构签名是什么、每条需求对应哪条自动化测试 `TC-*` 与验收命令”。
2. **同源主干号 `1:1` 双向全射（防后台黑盒、防代码私货）**：
   - 同一模块的第 `k` 项能力统一编号：`Mx-DES-0k` ↔ `Mx-FN-0k`（含 `Mx-DEMO-*`）↔ `Mx-IMPL-0k` + `Mx-TC-0k`。
   - **正向无黑盒**：`design.md` 中的任何判定机制，在 `functional.md` 中必须有对应的可视化工作流节点或演示剧本。
   - **反向无私货**：`implementation.md` 中的任何接口、硬门禁或数据表，必须在 `design.md` 与 `functional.md` 中有明确定义。
3. **统一领域词汇与信封契约一字不差**：所有状态枚举、错误码、信封类名与字段名均以本文档第二节为唯一词典，三档严禁各自造词。
4. **异常与对抗分支三档同步闭环**：乱码文件、白字注入、伪造邮箱、表面诱饵补丁、沙箱死循环、提词器延迟、越狱对话等负向路径，在三档中必须同步定义“设计隔离机制 ↔ 界面工作流高亮展示 ↔ 反例自动化测试”。
5. **变更三档联动**：任何规则修改必须先同步更新该模块三档文档并获批，再下发执行器修改对应模块代码。

---

## 二、跨模块唯一通信协议：八大只读信封契约（Canonical Envelopes）

模块间**严禁互相导入内部代码（`backend/aihr/modules/mX_*` 禁止 import `backend/aihr/modules/mY_*`）**，仅允许读写 `backend/aihr/kernel/envelopes.py` 中定义的以下 8 类不可变信封（Pydantic `frozen=True`）：

| 信封契约名称 | 唯一生产模块 | 允许消费模块 | 核心载荷字段（Canonical Fields） |
|---|---|---|---|
| `BlueprintSnapshot` | `M1` | `M3, M4, M6, M7, M8` | `slug`, `title`, `department`, `summary`, `rubric_dimensions[]`, `tech_release_catalog{}`, `template_skeletons[]`, `hard_requirements`, `thresholds{pass_cap, gray_auth, exam_pass}`, `outbound_mode`, `exam_cartridge_id`, `interview_playbook_id`, `version` |
| `ParsedResumeEnvelope` | `M2` | `M3, M4, M5, M8` | `candidate_id`, `job_slug`, `source_sha256`, `source_filename`, `channel`, `parse_status` (`OK` \| `QUARANTINE_RETRY`), `quarantine_reason`, `tampering_signals[]`, `identity_vault{raw_name, raw_email, email_verified, verification_reason}`, `blind_eval_view{redacted_text, time_spans[], repo_urls[]}` |
| `ForensicLedgerEnvelope` | `M3` | `M4, M6, M7, M8` | `candidate_id`, `job_slug`, `claims[]` (`metric_category`, `scar_anchors[]`, `ownership_level`), `external_proofs[]` (`probe_status`, `flags[]`, `evidence_locations[]`), `timeline_overlaps[]`, `anachronisms[]`, `homogeneity_matches[]`, `buzzword_count`, `initial_hypotheses[]` |
| `ScoringRouteEnvelope` | `M4` | `M5, M8` | `candidate_id`, `job_slug`, `analysis_mode`, `dimension_scores[]` (`raw_level`, `effective_level`, `evidence_quote`, `downgraded`), `capability_score`, `authenticity_confidence`, `risk_tier`, `hard_gate_hits[]`, `route_decision` (`QUARANTINE_RETRY` \| `HARD_REJECTED` \| `ARCHIVED_LOW_FIT` \| `PAUSED_GRAY_REVIEW` \| `EXAM_ELIGIBLE`), `routing_reason` |
| `InvitationTokenEnvelope` | `M5` | `M6, M7, M8` | `outbox_id`, `candidate_id`, `job_slug`, `invite_type` (`EXAM` \| `INTERVIEW`), `outbox_status` (`PENDING_APPROVAL` \| `SENT` \| `BLOCKED_INVALID_EMAIL`), `signed_token`, `workbench_path`, `approved_by`, `sent_at` |
| `ExamAssessmentEnvelope` | `M6` | `M5, M7, M8` | `exam_session_id`, `candidate_id`, `job_slug`, `cartridge_id`, `exam_status` (`IN_PROGRESS` \| `AWAITING_DEFENSE` \| `GRADED` \| `EXPIRED`), `module_a_score`, `module_a_breakdown{}`, `module_b_score`, `locked_commitments[]`, `module_c_score`, `blind_qa_records[]`, `exam_total_score`, `passed`, `flags[]` (`SUSPECTED_AI_PROXY_EXAM`, `PROMPT_INJECTION_ATTEMPT`), `hard_gate_hit` |
| `InterviewAssessmentEnvelope` | `M7` | `M8` | `interview_session_id`, `candidate_id`, `job_slug`, `playbook_id`, `interview_status` (`IN_PROGRESS` \| `COMPLETED`), `turns[]` (`tactic`, `funnel_level`, `turn_mode`, `question`, `answer`, `whiteboard`, `telemetry`, `verdict`), `resolved_hypotheses[]`, `verified_capability_score`, `verified_authenticity_confidence`, `flags[]` (`BAIT_SWALLOWED`, `BAIT_DEFEATED`, `TELEPROMPTER_SUSPECTED`, `PROMPT_INJECTION_ATTEMPT`) |
| `ExecutiveDossierEnvelope` | `M8` | 老板端终审消费 | `dossier_id`, `candidate_id`, `job_slug`, `verdict_tier` (`STRONG_RECOMMEND` \| `RECOMMEND_DOWNGRADED` \| `GRAY_HUMAN_REVIEW` \| `REJECT_FABRICATION` \| `REJECT_CAPABILITY`), `claimed_capability_score`, `verified_capability_score`, `water_squeezed_delta`, `authenticity_confidence`, `ai_usage_profile`, `claim_reality_matrix[]`, `decisive_moments[]`, `final_round_ammo[]`, `summary` |

---

## 三、物理目录隔离规范与依赖有向无环图（DAG）

每个模块落盘时严格限定在自身垂直切片目录内，零交叉污染：

```text
aihr/
├── backend/aihr/
│   ├── kernel\                         # 归属 M0：envelopes.py, db_core.py, security.py, llm_gateway.py, registry.py
│   ├── app.py                          # 归属 M0：薄挂载器，仅遍历已启用模块注册 APIRouter 与静态工作室资源
│   └── modules\
│       ├── m0_studio\                  # M0 拓扑状态与全局模块健康自检 API (/api/m0/*)
│       ├── m1_blueprint_gates\         # M1 独占目录 (/api/m1/*, 表 m1_blueprints)
│       ├── m2_ingestion_redaction\     # M2 独占目录 (/api/m2/*, 表 m2_parsed_resumes)
│       ├── m3_static_forensics\        # M3 独占目录 (/api/m3/*, 表 m3_forensic_ledgers, m3_lsh_buckets)
│       ├── m4_scoring_router\          # M4 独占目录 (/api/m4/*, 表 m4_scoring_routes)
│       ├── m5_outbox_gate\             # M5 独占目录 (/api/m5/*, 表 m5_outbox, m5_gray_reviews)
│       ├── m6_adversarial_exam\        # M6 独占目录 (/api/m6/*, 表 m6_exam_sessions)
│       ├── m7_redblue_interview\       # M7 独占目录 (/api/m7/*, 表 m7_interview_sessions)
│       └── m8_executive_dossier\       # M8 独占目录 (/api/m8/*, 表 m8_executive_dossiers)
├── frontend\src\
│   ├── kernel\                         # 归属 M0：工作流全景壳层、步进回放器组件、统一高对比无 AI 味样式
│   └── modules\
│       ├── m1_blueprint_gates\         # M1 配置视图 + M1 工作流演示沙盘
│       ├── ... (m2 ~ m7 各自独立目录)
│       └── m8_executive_dossier\       # M8 终审卷宗弹窗与全局漏斗看板 + M8 对照演示沙盘
└── tests\modules\
    ├── test_m0_kernel_studio.py
    ├── test_m1_blueprint_gates.py
    └── ... (test_m2 ~ test_m8 单模块可独立 pytest 零依赖其他未开发模块！)
```

> **单模块独立可运行铁律**：即使 `M4..M8` 尚未开发，`M0 + M1 + M2 + M3` 也必须能完整启动服务、跑通 `pytest tests/modules/test_m3_static_forensics.py`，并在浏览器打开 `/studio/m3` 使用内置样本完整演示五重静态取证工作流！

---

## 四、推荐逐模块下发排期（每次仅下发一个模块）

1. **Batch 1 — `M0` 微内核与全流程工作流演示底座**：搭好信封契约、分表微内核与浏览器 9 模块可视化流水线工作台外壳。
2. **Batch 2 — `M1` 岗位蓝图与硬门禁规则中心**：上线 `ai-agent-engineer` 默认蓝图、动态新岗位替换与硬门禁开关演示台。
3. **Batch 3 — `M2` 简历采集、防注入解析与双态脱敏**：上线公开投递/ZIP 批量解包，并在演示台直观呈现“白字越狱 PDF 捕获、乱码隔离、双态脱敏前后对照、回邮原文核验”。
4. **Batch 4 — `M3` 五重静态真实性取证引擎**：上线五探针流水线与三组真/假/套皮简历对比取证演示台。
5. **Batch 5 — `M4` 正交双轴评分与四路分流决策**：上线有引证锚定算分与 `Capability × Authenticity` 四象限交互分流沙盘。
6. **Batch 6 — `M5` 灰区人工复核与发函安全闸门**：上线灰区一键拍板、待发审批箱与 HMAC 防篡改链接签发演示。
7. **Batch 7 — `M6` 反 AI 三段式灰盒笔试与隔离沙箱**：上线候选人 35min 笔试台（含 90s `<dialog>` 行级追问）+ 红方“表面诱饵 vs 盲测穿帮”对比回放沙盘。
8. **Batch 8 — `M7` 三权分立红蓝对抗面试引擎**：上线免摄像头语音/文字+微白板面试间 + 左右分屏实时透视后台五级漏斗、合理谬误诱饵与 25s 反提词器打断的对抗演示台。
9. **Batch 9 — `M8` 法庭级三维终审卷宗与全局漏斗看板**：汇聚全链路信封，上线最终老板汇报看板与三份对照终审卷宗演示。
