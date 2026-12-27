# M2 实现与任务下发单：简历收集、防作弊检查与隐私脱敏

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M2`（`m2_ingestion_redaction`）
- **前置依赖模块**：`M0`（`SQLiteKernel`, `EnvelopeDepot`, `HandoffBus`, `security`, `envelopes`）+ 通过 `M0 EnvelopeDepot.require_blueprint(job_slug)` 强依赖消费 **`M1` `BlueprintSnapshot`**（严禁直接 `import m1_blueprint_gates`）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m2_ingestion_redaction/**`（`__init__.py`, `parser.py`, `redactor.py`, `adapters.py`, `service.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m2_ingestion_redaction/**`（`ApplyPage.tsx`, `M2StudioPanel.tsx`, `DualViewInspector.tsx`, `api.ts`）
  - `tests/modules/test_m2_ingestion_redaction.py`
  - 允许在模块注册入口新增 `M2` 挂载与 `/apply/:jobSlug` 路由映射。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`、`backend/aihr/kernel/**` 及 `m1, m3..m8` 目录。

---

## 1. 接口签名与跨模块交接接线契约（对齐 `M2-DES` / `M2-FN`）

- **专属私有表**：`m2_parsed_resumes (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, blueprint_version INTEGER NOT NULL, source_sha256 TEXT NOT NULL, parse_status TEXT NOT NULL, envelope_json TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(job_slug, source_sha256))`。

### M2-IMPL-01：`M1` 岗位标尺前置握手、安全 ZIP 解包与 `SHA-256` 幂等入库（`adapters.py`, `service.py`）
- `IngestionService(kernel: SQLiteKernel, depot: EnvelopeDepot, handoff_bus: HandoffBus)`：
  - 入口第一步必调 **`blueprint = depot.require_blueprint(job_slug)`**（未发布岗位蓝图直接由 `HandoffPreconditionError` 返回 HTTP `409` / `404`）；
  - `unpack_safe_zip(zip_bytes: bytes, max_files: int = 50, max_total_bytes: int = 50_000_000) -> list[tuple[str, bytes]]`；保留 `ImapReadonlyAdapterProtocol`（支撑 `M2-DEMO-01`）。

### M2-IMPL-02：文档质量熵检测与故障隔离停驻（`parser.py`, `service.py`）
- 识别加密/截断 PDF、空文本与高比例 PUA 私有区乱码流，置 `parse_status="QUARANTINE_RETRY"` 写入 `m2_parsed_resumes` 与 `depot.publish_envelope("ParsedResumeEnvelope", ...)`，**且当 `parse_status != "OK"` 时严禁调用 `handoff_bus.emit("resume.parsed")`**（支撑 `M2-DEMO-02`）。

### M2-IMPL-03：PDF/DOCX/HTML 隐藏层白字与微字号越狱扫描（`parser.py`）
- `parse_and_scan_bytes(filename: str, raw_bytes: bytes) -> RawParseResult`：检查 PyMuPDF 字块 `fontsize < 2.0`、近白颜色、页外坐标及 HTML/DOCX 隐藏样式，结合 `kernel.security.detect_prompt_injection_text` 生成 `tampering_signals[]` 随信封移交下游 `M4` 硬门禁核查（支撑 `M2-DEMO-03`）。

### M2-IMPL-04：双态脱敏、回邮逐字核验与 `EnvelopeDepot + HandoffBus` 发布（`redactor.py`, `service.py`）
- `build_dual_views_and_verify_email(candidate_id: str, raw: RawParseResult, submitted_email: str | None) -> tuple[IdentityVaultData, BlindEvalViewData]`：抹除直接 PII，保留 `YYYY.MM` 时间跨度与仓库 URL，核验回邮原文命中。
- 对 `parse_status == "OK"` 的新入库（或隔离重传恢复）档案：原子调用 **`depot.publish_envelope(...)` + `handoff_bus.emit("resume.parsed", "M2", candidate_id)`** 自动并行推动下游 `M3` 深度查假与 `M9` 脱敏入知识库（支撑 `M2-DEMO-04`）。

### REST 路由契约（前缀 `/api/m2` + 公开投递端）
- `GET /api/m2/public/jobs/{job_slug}`（从 `EnvelopeDepot` 读取公开岗位简介供 `/apply/:jobSlug` 渲染）
- `POST /api/m2/public/jobs/{job_slug}/apply`（异步 `BackgroundTasks` 触发 `resume.parsed` 并签发 `PORTAL` 令牌；重复投递仅在邮箱匹配时签发）、`POST /api/m2/import`
- `GET /api/m2/public/portal/{portal_token}`（校验 `PORTAL` 域令牌并返回脱敏进度快照）、`POST /api/m2/public/jobs/{job_slug}/lookup`（凭编号+邮箱防枚举找回进度）
- `GET /api/m2/envelopes`、`GET /api/m2/envelopes/{candidate_id}`
- `GET /api/m2/demos`、`POST /api/m2/demos/{scenario_id}`（真实跑 `M2-DEMO-01`、`M2-DEMO-02`、`M2-DEMO-03`、`M2-DEMO-04` 并返回四段式 `DemoRunResult`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m2_ingestion_redaction.py`）

| 用例编号 | 对齐需求 | 核心断言（含上下游交接握手验证） |
|---|---|---|
| `M2-TC-01` | `M2-DES-01`, `M2-FN-01` | 向 `EnvelopeDepot` 未注册的 `job_slug` 投递必被 `409/404` 拦截；预先向 `EnvelopeDepot` 放入 `BlueprintSnapshot` 后，PDF/DOCX/MD/GBK 中文名 ZIP 导入全通、同 `SHA-256` 幂等去重且超限/穿越 ZIP 被安全阻断 |
| `M2-TC-02` | `M2-DES-02`, `M2-FN-02` | 损坏 PDF 与 PUA 乱码流在混装 ZIP 中独立产出 `QUARANTINE_RETRY` 存入 `EnvelopeDepot`，**断言 `HandoffBus` 未对乱码件触发 `resume.parsed` 事件**，同包正常简历正常发出 `resume.parsed` |
| `M2-TC-03` | `M2-DES-03`, `M2-FN-03` | 使用 `fitz` 真实绘制 `1pt` 白字越狱 PDF 与 `display:none` HTML，从 `depot.require_parsed_resume(cid)` 读出的信封准确携带 `tampering_signals` 页码与摘录 |
| `M2-TC-04` | `M2-DES-04`, `M2-FN-04` | `BlindEvalView.redacted_text` 零残留姓名/手机/邮箱/年龄，完整保留 `YYYY.MM` 时间跨度与仓库 URL；未命中回邮 `email_verified=False`；注册模拟下游订阅者验证 `OK` 简历自动收到 `resume.parsed` 交接通知；`M2-DEMO-01..04` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m0_kernel_studio.py tests/modules/test_m2_ingestion_redaction.py -v --tb=short
```
