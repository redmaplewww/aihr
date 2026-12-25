# M9 实现与任务下发单：招聘全景知识库

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M9`（`m9_knowledge_hub`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `envelopes`）+ 通过 `M0` 订阅 `M2 resume.parsed`、`M8 dossier.synthesized` 与 `M10 evolution.rule_published`（严禁直接 `import m1..m8, m10`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m9_knowledge_hub/**`（`__init__.py`, `indexer.py`, `retriever.py`, `builtin_seeds.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m9_knowledge_hub/**`（`M9StudioPanel.tsx`, `KbEntryDialog.tsx`, `api.ts`）
  - `tests/modules/test_m9_knowledge_hub.py`
  - 模块注册入口新增 `M9` 挂载。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1..m8, m10` 目录。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M9-DES` / `M9-FN`）

- **专属私有表**：
  - `m9_kb_documents (doc_id TEXT PRIMARY KEY, asset_type TEXT NOT NULL, job_slug TEXT, title TEXT NOT NULL, content_text TEXT NOT NULL, tags_json TEXT NOT NULL, tech_stack_json TEXT NOT NULL, source_ref TEXT, version INTEGER NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL)`
  - `m9_kb_chunks (chunk_id TEXT PRIMARY KEY, doc_id TEXT NOT NULL, chunk_text TEXT NOT NULL, skeleton_tokens_json TEXT NOT NULL, embedding_json TEXT)`
  - `m9_project_slices (slice_id TEXT PRIMARY KEY, doc_id TEXT NOT NULL, project_summary TEXT NOT NULL, tech_stack_json TEXT NOT NULL, skeleton_signature TEXT NOT NULL)`
  - `m9_oss_fingerprints (fp_id TEXT PRIMARY KEY, upstream_repo_url TEXT NOT NULL, repo_name TEXT NOT NULL, signature_tokens_json TEXT NOT NULL, key_paths_json TEXT NOT NULL, updated_at TEXT NOT NULL)`
- **端口注册与事件订阅（`KnowledgeHubService(kernel, depot, handoff_bus, embedder=None)`）**：
  - `mount(...)` 时调用：
    - `depot.register_knowledge_port(service.query_knowledge)`
    - `handoff_bus.subscribe("resume.parsed", "M9", service.on_resume_parsed)`
    - `handoff_bus.subscribe("dossier.synthesized", "M9", service.on_dossier_synthesized)`
    - `handoff_bus.subscribe("evolution.rule_published", "M9", service.on_rule_published)`
- **四项实现契约**：
  - **`M9-IMPL-01`（六类资产入库、脱敏校验与项目切片，`indexer.py`, `store.py`）**：`ingest_document(req)` 强制拦截明显明文手机号/邮箱（HTTP `422`），切分 `m9_kb_chunks` 与 `m9_project_slices`；支持预置默认种子（`builtin_seeds.py`：技术栈演进节点、常见培训班骨架、热门 Agent 开源库指纹与示例标杆项目）（支撑 `M9-DEMO-01`）。
  - **`M9-IMPL-02`（三层混合检索与候选召回，`retriever.py`）**：`query_knowledge(query_text: str, *, asset_types: list[str] | None = None, job_slug: str | None = None, top_k: int = 5) -> KnowledgeQueryResult`，融合语义向量（若配置 `embedder`）/ 本地 BM25 与去标题骨架召回，明确返回 `retrieval_mode` 与 `upstream_repo_url` 线索（支撑 `M9-DEMO-02`）。
  - **`M9-IMPL-03`（`KnowledgeBasePort` 桥接与 `M8` 标杆晋升闭环，`service.py`）**：`promote_dossier_to_gold(candidate_id: str, note: str = "") -> KnowledgeSyncEnvelope` 读取 `M0 EnvelopeDepot` 中的 `BlindEvalView` 与 `ExecutiveDossierEnvelope`，绝不复制实名 PII；每次变更原子写入 `KnowledgeSyncEnvelope` 并发出 `knowledge.indexed`（支撑 `M9-DEMO-03`）。
  - **`M9-IMPL-04`（开源指纹管理、相似簇聚合与 `/studio/m9` 界面，`router.py`, `M9StudioPanel.tsx`）**：提供按资产类型浏览、自由录入、开源指纹 CRUD 与聚类视图。

### REST 路由契约（前缀 `/api/m9`）
- `GET /api/m9/documents`、`POST /api/m9/documents`、`DELETE /api/m9/documents/{doc_id}`
- `POST /api/m9/query`
- `POST /api/m9/benchmarks/promote/{candidate_id}`
- `GET /api/m9/oss-fingerprints`、`POST /api/m9/oss-fingerprints`
- `GET /api/m9/clusters`
- `GET /api/m9/demos`、`POST /api/m9/demos/{scenario_id}`（运行 `M9-DEMO-01`、`M9-DEMO-02`、`M9-DEMO-03`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m9_knowledge_hub.py`）

| 用例编号 | 对齐需求 | 核心断言（含通过 `M0 KnowledgeBasePort` 跨模块调用验证） |
|---|---|---|
| `M9-TC-01` | `M9-DES-01`, `M9-FN-01` | 六类资产均能正确落库切片；含明文手机号/邮箱的未脱敏入库请求必被 HTTP `422` 拒收；`M9-DEMO-01` 全绿 |
| `M9-TC-02` | `M9-DES-02`, `M9-FN-02` | 仅通过 **`M0` `depot.query_knowledge(...)`** 即可准确召回换壳相似模板、对应热门开源库 `upstream_repo_url` 指纹与同方向优质标杆样本；无 Embedding API 时本地混合召回稳定可用 |
| `M9-TC-03` | `M9-DES-03`, `M9-FN-03` | 模拟 `M2` 发出 `resume.parsed` 自动只索引脱敏正文；模拟 `M8` 发出 `dossier.synthesized` 并调用晋升接口后，新标杆立即进入 `GOLD_BENCHMARK_RESUME` 且并发出 `knowledge.indexed`；`M9-DEMO-03` 全绿 |
| `M9-TC-04` | `M9-DES-04`, `M9-FN-04` | 聚类接口准确返回相似项目簇与开源指纹匹配计数；`M9-DEMO-02` 与前端构建/`clean-ui-copy` 全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m9_knowledge_hub.py -v --tb=short
```
