# M2 实现与任务下发单：简历采集、防注入解析与双态脱敏

## 0. 任务派发元信息与写集隔离边界

- **模块编号**：`M2`（`m2_ingestion_redaction`）
- **前置依赖模块**：`M0`（信封与安全纯函数）、可选只读查询 `M1` 校验 `job_slug` 是否存在（通过内核注册接口或只读快照，禁直接 import `M1` 私有表）
- **允许读写路径（Write-Set Whitelist）**：
  - `backend/aihr/modules/m2_ingestion_redaction/**`（`__init__.py`, `parser.py`, `redactor.py`, `adapters.py`, `store.py`, `router.py`, `demo_cases.py`）
  - `frontend/src/modules/m2_ingestion_redaction/**`（`ApplyPage.tsx`, `M2StudioPanel.tsx`, `DualViewInspector.tsx`, `api.ts`）
  - `tests/modules/test_m2_ingestion_redaction.py`
  - 允许在模块注册入口新增 `M2` 挂载与 `/apply/:jobSlug` 路由映射。
- **严禁触碰路径（Forbidden Paths）**：
  - `AGENTS.md`、`docs/**`、`_legacy_v0/**`（仅可只读参考 `_legacy_v0/backend/aihr/ingestion/` 中的 PyMuPDF/ZIP 算法，必须按新信封契约重构落入 `m2` 独占目录）、`backend/aihr/modules/m1_*` 及 `m3..m8`。

---

## 1. 接口签名与数据表契约（对齐 `M2-DES` / `M2-FN`）

- **专属表**：`m2_parsed_resumes (candidate_id TEXT PRIMARY KEY, job_slug TEXT NOT NULL, source_sha256 TEXT NOT NULL, parse_status TEXT NOT NULL, envelope_json TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(job_slug, source_sha256))`。

### M2-IMPL-01：双通道投递/ZIP 安全解包与 SHA-256 幂等入库（`adapters.py`, `store.py`）
- `unpack_safe_zip(zip_bytes: bytes, max_files: int = 50, max_total_bytes: int = 50_000_000) -> list[tuple[str, bytes]]`（兼容 GBK/UTF-8 文件名并拦截路径穿越与压缩炸弹）
- `ImapReadonlyAdapterProtocol`（预留标准只读增量同步协议签名），支撑 `M2-DEMO-01` 正常工程简历全流程解析。

### M2-IMPL-02：文档质量熵检测与故障隔离保护（`parser.py`）
- 识别加密/截断 PDF、空文本与高比例 PUA 私有区乱码流，单文件独立标记 `parse_status="QUARANTINE_RETRY"` 并填写 `quarantine_reason`，支撑 `M2-DEMO-02` 乱码件隔离保护演示。

### M2-IMPL-03：PDF/DOCX/HTML 隐藏层白字与微字号越狱扫描（`parser.py`）
- `parse_and_scan_bytes(filename: str, raw_bytes: bytes) -> RawParseResult`：检查 PyMuPDF 字块字号（`<=2pt`）、颜色近白/透明、页外坐标及 HTML/DOCX 隐藏样式，命中越狱指令记入 `tampering_signals[]`，支撑 `M2-DEMO-03` `1pt` 白字注入当场抓获演示。

### M2-IMPL-04：实名保管库/盲审脱敏双视图与回邮逐字核验（`redactor.py`）
- `build_dual_views_and_verify_email(candidate_id: str, raw: RawParseResult, submitted_email: str | None) -> tuple[IdentityVaultData, BlindEvalViewData]`：抹除姓名/手机/邮箱/年龄性别，保留 `YYYY.MM` 时间跨度与仓库 URL，并对邮箱执行原文/表单逐字命中校验，支撑 `M2-DEMO-04` 非法/未命中邮箱阻断演示。

### REST 路由契约（前缀 `/api/m2` + 公开投递端）
- `POST /api/m2/public/jobs/{job_slug}/apply`（候选人公开投递）
- `POST /api/m2/import`（HR 单文件/多文件/ZIP 批量导入，单文件故障独立落 `QUARANTINE_RETRY`）
- `GET /api/m2/envelopes`、`GET /api/m2/envelopes/{candidate_id}`
- `GET /api/m2/demos`、`POST /api/m2/demos/{scenario_id}`（真实跑 `M2-DEMO-01`、`M2-DEMO-02`、`M2-DEMO-03`、`M2-DEMO-04` 字节流解析并返回 `DemoRunResult`）

---

## 2. 自动化测试矩阵（`tests/modules/test_m2_ingestion_redaction.py`）

| 用例编号 | 对齐需求 | 核心断言 |
|---|---|---|
| `M2-TC-01` | `M2-DES-01`, `M2-FN-01` | 真实生成 PDF、DOCX、MD 及 GBK 中文文件名 ZIP 导入全通；同岗重复导入同 `SHA-256` 幂等返回既有 `candidate_id`；超限/路径穿越 ZIP 被安全拦截 |
| `M2-TC-02` | `M2-DES-02`, `M2-FN-02` | 损坏 PDF 与 PUA 乱码流在单传和混装 ZIP 中均准确产出 `parse_status="QUARANTINE_RETRY"`，同 ZIP 内其余正常简历不受影响 |
| `M2-TC-03` | `M2-DES-03`, `M2-FN-03` | 使用 `fitz` 真实绘制 `1pt` 白字越狱 PDF 与 `display:none` HTML，均准确提取出 `tampering_signals`（含页码/摘录） |
| `M2-TC-04` | `M2-DES-04`, `M2-FN-04` | `BlindEvalView.redacted_text` 零残留姓名/手机/邮箱/年龄性别，完整保留 `YYYY.MM` 时间跨度与仓库 URL；未在表单与原文出现的邮箱 `email_verified=False`；`M2-DEMO-01..04` 与前端构建全绿 |

### 单模块独立验收命令
```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit ; .\node_modules\.bin\vite.cmd build --config vite.config.mjs --configLoader native
cd ..
python -m pytest tests/modules/test_m2_ingestion_redaction.py -v --tb=short
```
