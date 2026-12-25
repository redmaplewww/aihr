# M3 实现与任务下发单：简历深度查假、代码原创核验与盲盒产品实测

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M3`（`m3_static_forensics`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `llm_gateway`, `envelopes`）+ 通过 `M0` 消费 **`M1` `BlueprintSnapshot`**、**`M2` `ParsedResumeEnvelope(OK)`**、**`M9` `KnowledgeBasePort`**、**`M10` `EvolutionRulePort`**，并订阅 `M2` 发布的 **`resume.parsed`** 事件（严禁直接 `import m1, m2, m4..m10`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m3_static_forensics/**`（`__init__.py`, `llm_reviewer.py`, `prompts.py`, `kb_context.py`, `repo_collector.py`, `oss_diff_audit.py`, `agentops_probe.py`, `docker_sandbox.py`, `blind_ux_agent.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m3_static_forensics/**`（`M3StudioPanel.tsx`, `LlmReviewTab.tsx`, `RepoAgentOpsTab.tsx`, `BlindUxReportTab.tsx`, `api.ts`）
  - `tests/modules/test_m3_static_forensics.py`
  - 模块注册入口新增 `M3` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1, m2, m4..m10` 目录。
- **硬性编码禁令（对齐 `BND-005`）**：
  - **严禁**在 `llm_reviewer.py` / `service.py` 中编写任何用正则或关键词计分替代 LLM 语义审查的 fallback 分支；
  - **严禁**在 `blind_ux_agent.py` 中挂载仓库源码路径或把 README/文档/代码文本拼入测试 Agent 上下文。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M3-DES` / `M3-FN`）

- **专属私有表**：
  - `m3_forensic_ledgers (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, analysis_mode TEXT NOT NULL, envelope_json TEXT NOT NULL, created_at TEXT NOT NULL)`
  - `m3_repo_audits (audit_id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, repo_url TEXT NOT NULL, originality_tier TEXT NOT NULL, diff_summary_json TEXT, agentops_json TEXT, created_at TEXT NOT NULL)`
  - `m3_docker_runs (run_id TEXT PRIMARY KEY, audit_id TEXT NOT NULL, boot_status TEXT NOT NULL, docs_blocked_verified INTEGER NOT NULL, ux_report_json TEXT, created_at TEXT NOT NULL)`
- **事件订阅与主干服务（`ForensicsService(kernel, depot, handoff_bus, gateway, docker_runner=None, ux_agent=None)`）**：
  - `mount(...)` 时调用 `handoff_bus.subscribe("resume.parsed", "M3", service.on_resume_parsed)`。
  - **六项主干实现契约**：
    - **`M3-IMPL-01`（全量 LLM 必查五项深度语义审查，`llm_reviewer.py`, `prompts.py`）**：绑定锁定提示词 `PRM-003`，调 `gateway` 完成必查五项结构化输出；网关抛 `LLMTransientError` 或未配置模型时诚实返回 `analysis_mode="QUARANTINE_RETRY"` 停驻，**绝不走正则假审查**。
    - **`M3-IMPL-02`（自由洞察、`M10` 经验注入与线索上报，`llm_reviewer.py`, `service.py`）**：调用 `depot.get_active_evolution_rules(job_slug, "M3_REVIEW_APPENDIX")` 动态拼入补充经验附录；产出 `open_ended_insights[]` 与 `observation_candidates[]`（随 `forensics.completed` 供 `M10` 收集）（与 `01` 共同支撑 `M3-DEMO-01`）。
    - **`M3-IMPL-03`（联动 `M9` 知识库候选召回与语义裁定，`kb_context.py`）**：调用 `depot.query_knowledge(...)` 拉取相似项目、模板、开源指纹与 `GOLD_BENCHMARK_RESUME`，交由 LLM 输出 `TEMPLATE_COPY | COMMON_STACK_ORIGINAL | EXCEEDS_BENCHMARK`（支撑 `M3-DEMO-02`）。
    - **`M3-IMPL-04`（多仓精选、个人 Toy 提权与上游开源库真实 `git diff`，`repo_collector.py`, `oss_diff_audit.py`）**：精选 Top 2~3 代表仓；无仓标 `NO_PUBLIC_REPO`；识别上游开源库后执行真实 `git diff --stat` 与净增量 diff 提取交由 LLM 判 `OSS_COSMETIC_FORK` vs `OSS_SUBSTANTIVE_CONTRIBUTION` vs `ORIGINAL_PERSONAL_TOY` / `ORIGINAL_FULL_PROJECT`。
    - **`M3-IMPL-05`（轻量化 `AgentOPS` 分级体检，`agentops_probe.py`）**：判定 `T0..T4` 档位；`T0/T1` 仅运行 5 项轻量检查并强制断言不输出企业级缺失扣分项；提取 `readme_vs_runtime_gaps[]`（与 `04` 共同支撑 `M3-DEMO-03`）。
    - **`M3-IMPL-06`（加固 Docker 沙箱启动与禁读文档盲盒真实用户测试 Agent，`docker_sandbox.py`, `blind_ux_agent.py`）**：容器参数强制包含 `--cap-drop=ALL`、`--security-opt=no-new-privileges`、资源上限与 `180s` 超时且屏蔽内网地址；独立测试 Agent（绑定 `PRM-004`）物理禁止读取 README/文档/源码（记录 `docs_blocked_verified=True`），产出五维产品评分（`journey/logic/ux/error_recovery/completeness`）、`user_trace[]` 与 `found_bugs[]`；完结原子发布 `ForensicLedgerEnvelope` 与 `forensics.completed`（支撑 `M3-DEMO-04`）。

### REST 路由契约（前缀 `/api/m3`）
- `POST /api/m3/inspect/{candidate_id}`、`GET /api/m3/ledgers`、`GET /api/m3/ledgers/{candidate_id}`
- `GET /api/m3/repo-audits/{candidate_id}`、`GET /api/m3/docker-runs/{run_id}`
- `GET /api/m3/demos`、`POST /api/m3/demos/{scenario_id}`（运行 `M3-DEMO-01`、`M3-DEMO-02`、`M3-DEMO-03`、`M3-DEMO-04`，返回四段式 `DemoRunResult`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m3_static_forensics.py`）

| 用例编号 | 对齐需求 | 核心断言（含全量 LLM 禁正则与盲盒禁读文档硬验证） |
|---|---|---|
| `M3-TC-01` | `M3-DES-01`, `M3-FN-01` | `QUARANTINE_RETRY` 简历调 `/inspect` 返回 HTTP `409`；注入抛 `LLMTransientError(503)` 网关时断言输出 `QUARANTINE_RETRY` **绝不返回正则打分结论**；正常 LLM 响应完整填充必查五项 |
| `M3-TC-02` | `M3-DES-02`, `M3-FN-02` | 预置 `M10` 生效规则后断言审查 Prompt 确实携带该规则 ID；返回结构含自由 `open_ended_insights[]` 与 `observation_candidates[]` 随 `forensics.completed` 发布；`M3-DEMO-01` 全绿 |
| `M3-TC-03` | `M3-DES-03`, `M3-FN-03` | 通过 **`M0` `depot.query_knowledge`** 召回 `M9` 模板与标杆简历后，正确输出 LLM 裁定 `TEMPLATE_COPY` 与 `COMMON_STACK_ORIGINAL`；`M3-DEMO-02` 全绿 |
| `M3-TC-04` | `M3-DES-04`, `M3-FN-04` | 在 `tmp_path` 构造真实上游开源库与换皮 Fork 库，验证 `oss_diff_audit` 执行真实 `git diff` 剥离上游代码并判 `OSS_COSMETIC_FORK`；个人简易 Toy 仓判 `ORIGINAL_PERSONAL_TOY`；无仓标 `NO_PUBLIC_REPO` |
| `M3-TC-05` | `M3-DES-05`, `M3-FN-05` | `T1` 个人助手仓仅触发 5 项轻量 AgentOPS 检查，断言绝不因缺少多租户/RBAC/A2A 扣分；精准产出 `readme_vs_runtime_gaps[]`；`M3-DEMO-03` 全绿 |
| `M3-TC-06` | `M3-DES-06`, `M3-FN-06` | 检查 Docker 启动命令 builder 强制含 `--cap-drop=ALL`、`--security-opt=no-new-privileges` 与资源超时；检查 `blind_ux_agent` 传入消息**零包含任何 README/文档/源码文本**且 `docs_blocked_verified is True`；产出五维体验分并触发 `forensics.completed`；`M3-DEMO-04` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m3_static_forensics.py -v --tb=short
```
