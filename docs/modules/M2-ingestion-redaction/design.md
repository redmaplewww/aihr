# M2 设计文档：简历收集、防作弊检查与隐私脱敏

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 岗位标尺前置握手、多格式/中文 ZIP 解包与 `SHA-256` 幂等去重 | `M2-DES-01` | `M2-FN-01` / `M2-DEMO-01` | `M2-IMPL-01` / `M2-TC-01` |
| 字体乱码熵门禁与 `QUARANTINE_RETRY` 停驻保护（阻断错误交接） | `M2-DES-02` | `M2-FN-02` / `M2-DEMO-02` | `M2-IMPL-02` / `M2-TC-02` |
| PDF/DOCX/HTML 隐藏白字与微字号 Prompt 注入取证传递 | `M2-DES-03` | `M2-FN-03` / `M2-DEMO-03` | `M2-IMPL-03` / `M2-TC-03` |
| 双态分流脱敏、回邮逐字核验与向 `M0` 发布 `resume.parsed` 交接 | `M2-DES-04` | `M2-FN-04` / `M2-DEMO-04` | `M2-IMPL-04` / `M2-TC-04` |

---

## 1. 模块定位与上下游交接耦合契约

- **核心职责**：全系统的简历入口防线与身份盲审分流器。将公开投递或批量上传的原始文件转化为结构化、防篡改标记齐备的 `ParsedResumeEnvelope` 并启动初筛自动级联。
- **强依赖上游交接输入（Upstream Preconditions）**：
  - 依赖 `M0` `EnvelopeDepot` 与 **`M1` `BlueprintSnapshot`**：任何投递或导入请求进入 `M2` 时，**必须先调用 `depot.require_blueprint(job_slug)` 核验目标岗位已配置有效标尺**（若岗位不存在则抛 `HandoffPreconditionError` / HTTP `404` 拒绝接收孤儿简历），并将当时的 `blueprint.version` 写入 `ParsedResumeEnvelope.blueprint_version`。
- **向下游输出的交接契约与耦合波及面**：
  1. **将 `ParsedResumeEnvelope` 写入 `M0 EnvelopeDepot`**：
     - **`BlindEvalView`（盲评脱敏视图）交接给 `M3` 与 `M4`**：抹除姓名/手机/邮箱/年龄性别，**强制保留精确到月的 `YYYY.MM - YYYY.MM` 时间跨度与代码仓 URL**（若误删将直接导致下游 `M3` 年代穿越与 Git/AST 探针失灵！）；
     - **`tampering_signals[]`（隐藏层白字/微字越狱铁证）交接给 `M4`**：供 `M4` 调用 `M1` 硬门禁端口触发 `GATE_PROMPT_INJECTION` 硬淘汰；
     - **`IdentityVault`（实名与 `email_verified` 核验结论）受控交接给 `M5` 与 `M8`**：仅供 `M5` 外发通知防退信校验与 `M8` 终审卷宗归档，严禁流入 `M3/M4` 盲审评估。
  2. **按状态门控发布 `HandoffBus` 事件**：
     - 当 `parse_status == "OK"` 时，立即发布 **`resume.parsed`** 事件，自动并行通知 **`M3`（执行全量 LLM 深度查假与实测）** 与 **`M9`（将脱敏 `blind_eval_view` 索引入招聘全景知识库）**；
     - 当 `parse_status == "QUARANTINE_RETRY"`（文件损坏或高熵乱码）时，**仅存入交接仓隔离停驻，绝不发布向 `M3/M4` 流转的算分触发事件**，从根源阻断坏件塌缩为候选人低分。
- **明确不做什么（Non-Goals）**：不在本模块提取工程伤疤或计算能力分，不直接对外发信。

---

## 2. 核心架构机制设计

### M2-DES-01：岗位标尺前置握手、多格式解析与受控 ZIP 防炸弹解包
- 先调 `depot.require_blueprint(job_slug)` 完成岗位握手；支持 `.pdf`（PyMuPDF）、`.docx`、`.md`、`.txt`、`.html` 及单层 `.zip`（上限 `50` 文件 / `50MB`、防 `..` 穿越、兼容 `CP437 -> GBK` 中文名）；同 `job_slug + source_sha256` 幂等返回既有档案。

### M2-DES-02：字体乱码熵门禁与隔离停驻重传
- 统计有效中英文字符覆盖率与 Unicode PUA 私有区（`\uE000-\uF8FF`）/替换符（`\uFFFD`）占比；损坏或乱码件独立置为 `QUARANTINE_RETRY`（混装 ZIP 中不牵连同包正常文件），支持重传同候选人新文件恢复后重新触发 `resume.parsed` 交接。

### M2-DES-03：绘制层/样式层隐藏白字 Prompt 注入扫描
- 扫描 PDF `fontsize < 2.0`、近白底色 `(R>245,G>245,B>245)`、页外坐标文字及 DOCX/HTML `hidden / display:none / opacity:0 / 1px` 节点，结合 `M0` `detect_prompt_injection_text` 输出带页码与原文片段的 `TamperingSignal`。

### M2-DES-04：双态分流脱敏、回邮逐字核验与交接发布
- 回邮必须在【表单 `contact_email`】或【简历可见正文】逐字出现且语法域名合法方置 `email_verified=True`；封存信封入 `M0 EnvelopeDepot` 并对 `OK` 档案发射 `resume.parsed`（公开端 `/apply/:slug` 通过 `BackgroundTasks` 异步发射以秒级返回回执，并签发 `PORTAL` 域令牌供无后台权限的脱敏进度查询）。

```mermaid
flowchart LR
    BP["上游 M1 BlueprintSnapshot\n(经 M0 depot.require_blueprint 握手)"] --> Unpack["M2 解包 + SHA-256 幂等"]
    Raw["公开投递 / 中文名 ZIP"] --> Unpack
    Unpack --> Scan["多格式解析 + 乱码熵检测\n+ 1pt 白字越狱扫描"]
    Scan -->|"乱码 / 损坏"| Quar["写入 M0 EnvelopeDepot\nparse_status=QUARANTINE_RETRY\n(停驻隔离 · 不触发下游算分)"]
    Scan -->|"文本健康"| Dual["双态脱敏 + 回邮原文逐字核验\n写入 M0 EnvelopeDepot (OK)"]
    Dual -->|"emit(resume.parsed)"| Down["下游自动交接:\nBlindEvalView -> M3/M4\nIdentityVault -> M5/M8"]
```
