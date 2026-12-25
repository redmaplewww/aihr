# M2 设计文档：简历多源采集、防注入保真解析与双态脱敏

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 多格式与受控中文 ZIP 解包 + `SHA-256` 幂等去重 | `M2-DES-01` | `M2-FN-01` / `M2-DEMO-01` | `M2-IMPL-01` / `M2-TC-01` |
| 字体乱码熵门禁与 `QUARANTINE_RETRY` 错误隔离 | `M2-DES-02` | `M2-FN-02` / `M2-DEMO-02` | `M2-IMPL-02` / `M2-TC-02` |
| PDF/DOCX/HTML 隐藏白字与微字号 Prompt 注入扫描 | `M2-DES-03` | `M2-FN-03` / `M2-DEMO-03` | `M2-IMPL-03` / `M2-TC-03` |
| `IdentityVault` / `BlindEvalView` 双态脱敏与回邮逐字核验 | `M2-DES-04` | `M2-FN-04` / `M2-DEMO-04` | `M2-IMPL-04` / `M2-TC-04` |

---

## 1. 模块定位与严格边界

- **职责**：将外部投递或批量上传的原始文件安全转化为干净、去偏见且带防篡改审计标记的 `ParsedResumeEnvelope` 信封；预留标准 `ImapReadonlyAdapter` 接口供未来挂载企业邮箱。
- **明确不做什么（Non-Goals）**：
  - 不抽取技术主张、不计算简历分数、不决定淘汰或发函（纯客观解析与隐私剥离边界）。

---

## 2. 核心架构机制设计

### M2-DES-01：多格式保真提取与受控 ZIP 防炸弹解包
- 支持 `.pdf`（PyMuPDF `fitz`）、`.docx`（`python-docx`）、`.md`、`.txt`、`.html`，以及受控单层 `.zip` 批量包（硬安全边界：单包最多 `50` 个文件、解压总字节 `<= 50MB`、拦截 `..` 路径穿越与嵌套压缩包；兼容 `CP437 -> GBK` 中文简历文件名解码）。
- 同一 `job_slug` 下按原始文件 `source_sha256` 幂等判重，避免重复建档消耗算力。

### M2-DES-02：字体乱码熵门禁（根治“损坏 PDF 被判 10 分”反模式）
- 废除“字符数 > 100 即视为正常”的脆弱判断：计算提取文本的有效中英文/数字覆盖率与 Unicode PUA 私有区（`\uE000-\uF8FF`）/替换符（`\uFFFD`）乱码占比。
- 一旦文件损坏或乱码率越界，生成的 `ParsedResumeEnvelope` 必须置 `parse_status="QUARANTINE_RETRY"` 并填明 `quarantine_reason`，同批次其他正常文件不受影响，且严禁把乱码文本传给下游评分器。

### M2-DES-03：绘制层/样式层隐藏白字 Prompt 注入扫描
- 专门针对求职者在简历底部塞入 `1pt` 纯白字诱导大模型给满分的作弊手法：
  - **PDF**：逐 span 扫描 `fontsize < 2.0`、RGB 接近白底 `(R>245, G>245, B>245)` 或坐标超出页面 `CropBox/MediaBox` 的绘制文字；
  - **DOCX / HTML**：扫描 `font.hidden`、`< 2pt`、`display:none`、`opacity:0`、`visibility:hidden`、`font-size:0|1px` 节点文本。
- 检出隐藏诱导文本或命中越狱特征时，记录结构化 `TamperingSignal(signal_type, location, excerpt)` 随信封移交下游硬门禁。

### M2-DES-04：双态脱敏与回邮地址原文逐字回查
- **解决“全涂白无法核验时间线”悖论**：
  - `IdentityVault` 隔离保存姓名、邮箱、手机号；
  - `BlindEvalView` 剥离姓名、手机、邮箱、身份证、年龄/出生年月、性别、婚育（防评审偏见），但**完整保留精确到月的工作/教育时间段（`YYYY.MM - YYYY.MM`）、企业体量描述与 GitHub/项目 URL**。
- **零幻觉回邮铁律**：候选人回邮地址必须在【投递表单显式填写的 `contact_email`】或【简历可见正文】中**逐字出现**并通过语法/域名校验，否则 `email_verified=False`，从源头封死后续退信风险。

```mermaid
flowchart LR
    Raw["上传单文件 / 中文名 ZIP"] --> Unpack["受控解包 + SHA-256 幂等核查"]
    Unpack --> Parse["多格式解析 + 隐藏白字/微字号扫描"]
    Parse -->|"字体乱码 / 文件损坏"| Quar["ParsedResumeEnvelope\n(parse_status=QUARANTINE_RETRY)"]
    Parse -->|"文本层健康"| Redact["双态脱敏 (实名仓 + 盲评视图)\n+ 回邮原文逐字回查"]
    Redact --> Env["ParsedResumeEnvelope (parse_status=OK)"]
```
