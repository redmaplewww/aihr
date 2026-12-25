# 02. 采集解析、五重静态验真与双轴算分引擎

本文档定义阶段一（简历采集、防注入解析、双态脱敏）与阶段二（五重静态真实性取证、正交双轴算分与邮件外发安全门）的完整工程设计。

---

## 1. 多渠道幂等采集与保真解析

### 1.1 采集通道与 `SHA-256` 幂等去重
- **公开投递通道**（`POST /api/public/jobs/{slug}/apply`）：候选人上传单份简历文件（支持 `.pdf`、`.docx`、`.md`、`.txt`、`.html`），附带联系邮箱、GitHub/项目链接与备注。
- **HR 批量导入通道**（`POST /api/candidates/import`）：支持多文件并发上传或受控单层 `.zip` 批量导入。
  - **压缩包安全边界**：限制单包最多 `50` 个文件、解压后总体积 `<= 50 MB`、严禁路径穿越（`..`）与嵌套压缩包炸弹；自动兼容 UTF-8 与 `CP437 -> GBK` 中文文件名解码，杜绝 Windows 中文简历文件名乱码。
  - **单文件故障隔离**：批量导入中若某份文件损坏或编码异常，单独建档置为 `QUARANTINE_RETRY` 并记录 `quarantine_reason`，绝不导致整批请求 `500` 失败。
- **内容级幂等**：按 `(job_slug, source_sha256)` 判重；同一岗位重复导入相同字节内容直接返回既有档案并标记 `deduplicated=True`，跨岗位投递则允许独立建档评估。

### 1.2 字体乱码熵门禁（Garbled-Font Entropy Gate）
针对 PDF 字体 CMap 损坏导致的“有字符但全是乱码”问题，解析器对提取文本计算质量指标：
- 统计 Unicode 私有区字符（`PUA: \uE000-\uF8FF`）、替换符（`\uFFFD`）与控制字符占比，以及有效中英文/数字/常用标点覆盖率。
- 一旦判定文本层乱码率超标且当前无可用 OCR 后备，立即抛出结构化 `ParseQualityError`，流水线将其捕获并路由至 `CandidateStatus.QUARANTINE_RETRY`，**严禁将乱码文本送入评分引擎判成低分淘汰**。

### 1.3 隐藏白字与微字号 Prompt 注入扫描
解析器在提取可见文本的同时，专门审计底层绘制流与样式树中的隐藏层文本：
- **PDF（PyMuPDF `fitz`）**：遍历页面 `spans`，捕获字号 `< 2.0pt`、白底近纯白颜色（`R > 245, G > 245, B > 245`）或位于页面裁剪框（`CropBox / MediaBox`）外部坐标的绘制文本。
- **DOCX（`python-docx`）**：检查 `run.font.hidden`、`font.size < 2pt` 及近纯白字体颜色。
- **HTML**：扫描 `display:none`、`visibility:hidden`、`opacity:0`、`font-size:0` / `1px` 等隐藏节点中的文本。
- **拦截准则**：检出隐藏诱导文本（长度越界或命中 `ignore previous`、`忽略上述`、`system prompt`、`score 100`、`直接通过`、`满分` 等越狱特征）时，生成 `TamperingSignal`，由 `GATE_PROMPT_INJECTION` 硬门禁确定性置为 `HARD_REJECTED`。

---

## 2. 双态脱敏与回邮地址防幻觉铁律

### 2.1 双态脱敏（解决“脱敏与履历验真”的冲突）
1. **`IdentityVault`（实名隔离仓）**：仅存放候选人原始姓名、原始邮箱、原始手机号及邮箱核验状态，仅供外发服务与终审揭盲面板读取。
2. **`BlindEvalView`（盲评验真视图）**：
   - **剥离项**：抹除姓名、手机号、邮箱、身份证号、性别、年龄/出生年月、婚育与籍贯等易诱发偏见的 PII 字段（替换为 `[CANDIDATE]`、`[PHONE]`、`[EMAIL]` 等语义占位符）。
   - **保留项**：**完整保留精确到月的工作/项目起止时间（`YYYY.MM - YYYY.MM`）、企业业态规模描述、全部技术实现细节以及 GitHub/项目代码仓链接**，供下游执行时间线碰撞与代码仓深潜验真。

### 2.2 联系方式逐字回查（Zero Hallucinated Outbound Emails）
外发候选人邮箱必须同时满足两项硬校验，否则标记 `email_verified = False` 并阻断一切邮件外发（`OutboxStatus.BLOCKED_INVALID_EMAIL`）：
1. **原文逐字存在**：该邮箱字符串必须在【投递表单显式提交的 `contact_email`】或【简历可见原文 `visible_text`】中**逐字回查命中**，彻底杜绝大模型凭姓名拼音猜测补全邮箱。
2. **语法与域名有效性**：符合标准邮箱语法、非保留测试无效域，并支持挂载 DNS `MX/A` 记录解析校验钩子。

---

## 3. 五重静态真实性取证（Static Authenticity Forensics）

系统在静态初筛阶段先将简历拆解为绑定原文引号的原子主张 `Claim`（`PROJECT` / `EXPERIENCE` / `METRIC` / `TECH_STACK` / `OWNERSHIP`），再运行五路确定性取证探针：

```mermaid
flowchart TD
    BV["BlindEvalView 盲评文本 + 外链"] --> C0["原子主张抽取 Claim Extractor"]
    C0 --> F1["探针 ①：指标含水量三分类"]
    C0 --> F2["探针 ②：五锚点工程伤疤指纹"]
    C0 --> F3["探针 ③：全职时间重叠与技术年代穿越"]
    C0 --> F4["探针 ④：MinHash LSH 去标题反套皮聚类"]
    BV --> F5["探针 ⑤：本地 Git / GitHub AST 静默深潜"]

    F1 --> LED["ClaimEvidenceLedger 证据与疑点台账"]
    F2 --> LED
    F3 --> LED
    F4 --> LED
    F5 --> LED
```

### 探针 ①：指标含水量三分类（兼容工程箭头量纲）
对每条量化指标主张进行上下文联合分类：
- **`VANITY_COUNT`（凑数型数字）**：如“编写了 3 个模块”“参与 5 个接口开发”，记 0 硬核证据分。
- **`UNANCHORED_RATIO`（无基线悬浮比例）**：如“检索准确率提升 45%”“推理效率提升 3 倍”，但上下文既无基线值、无测试集/流量口径，也无具体机制与代价 → 下调真实性置信度，自动向台账写入 `HYP_UNANCHORED_METRIC` 面试算账假设。
- **`ANCHORED_ENGINEERING_METRIC`（带约束工程硬指标）**：完整兼容真实工程师常用的前后对比与量纲格式（如 `8TPS->16TPS`、`8 TPS → 16 TPS`、`耗时从 10min 缩至 84s`、`内存由 110GB 降至 30GB`、`P99 820ms→140ms`、`Top-5 Recall 61%->84%（12万文档集）`）且伴随具体技术机制 → 记入正向硬核证据，并提取数值锚点供后续一致性核验。

### 探针 ②：五锚点工程伤疤指纹（Engineering Scar Fingerprint）
正向检测项目叙述中是否具备亲历者特征，同时对比空洞黑话密度（`赋能 / 闭环 / 抓手 / 生态 / 行业领先`）：
1. **明确约束与规模量级**（QPS、显存/内存上限、延迟 SLA、数据集规模）
2. **方案取舍理由**（明确说明为何选方案 A 而放弃方案 B）
3. **故障/脏数据/长尾坏例处理**（死锁、超时降级、OOM、幻觉兜底）
4. **清晰的个人职责边界**（区分 `独立负责 / 亲手实现` 与 `参与 / 协助 / 协同`）
5. **机制到结果的因果链**

### 探针 ③：全职时间线碰撞与技术发布年代穿越
- **全职经历重叠检测**：归一化解析 `YYYY.MM - YYYY.MM`、`YYYY-MM`、`YYYY年M月` 等时间区间，检测两段不同主体的全职工作经历是否存在 `>= 2` 个月重叠（`TIMELINE_OVERLAP`）。
- **技术年代穿越检测（`TECH_ANACHRONISM`）**：对照岗位蓝图维护的 `tech_release_catalog`（例如 `ai-agent-engineer` 内置：`MCP: 2024-11`、`DeepSeek-R1: 2025-01`、`LangGraph: 2024-01`、`AutoGen: 2023-09`、`vLLM: 2023-06`、`ChatGPT: 2022-11`）。若某项目结束时间（留 1 个月宽限期后）仍早于其声称使用的核心技术首次公开发布时间（如声称在 `2023.01 - 2023.06` 的已结项项目中使用 `MCP` 与 `DeepSeek-R1`），立即生成 `CRITICAL` 级 `HYP_TIMELINE_ANACHRONISM` 对质假设。

### 探针 ④：`O(n)` MinHash LSH 去标题反套皮聚类
- **去标题语义骨架提取**：剥离项目花哨命名（如“灵犀企业智脑” vs “星海知识助手”），仅抽取业务领域词、归一化技术栈词元与核心数据流骨架生成 `3-gram shingles`。
- **LSH 桶索引**：采用确定性 64 置换哈希（`16 bands × 4 rows`），同时在**当前候选人池**与**岗位蓝图内置高频教程套皮母版库**（如标准 LangChain PDF 问答、标准电商售后 RAG、秒杀外卖复刻模板）中做近似匹配。
- **防误杀策略**：命中 `HOMOGENEOUS_CLUSTER` **绝不直接清零总分**，而是自动生成“剥离公共教程骨架、仅追问自研增量边界”的专项假设。

### 探针 ⑤：本地 Git / GitHub 代码仓静默深潜
对简历附带或上传的代码仓执行三层源码级验真：
1. **归属与 Fork 核查**：识别纯 `fork` 仓库（`PURE_FORK`）或无实质业务提交的挂名仓库。
2. **提交时间熵分析**：计算 commit 时间跨度，识别所有核心代码在 `<= 24h` 内通过单次 `initial commit` 打包突击上传的伪造痕迹（`ONE_SHOT_DUMP`）。
3. **依赖清单与 AST 真伪核对**：结合 `pyproject.toml / requirements.txt / package.json` 与 Python `ast` 语法树扫描——若简历声称“自研多智能体状态机编排 / 生产级 RAG”，但仓库既无任何 LLM/Agent/HTTP 调用依赖，核心函数体又仅为静态字典字面量返回或 `pass` 空桩，立即打标 `FAKE_AGENT_STUB`，并将真实文件名与行号写入 `ExternalProof.evidence_locations` 供面试官当场点名对质。

---

## 4. 正交双轴确定性算分与外发安全闸门

### 4.1 双轴计算公式
- **岗位能力分 `CapabilityScore (0.0 – 100.0)`**：
  - 按 `JobBlueprint.rubric_dimensions` 定义的维度权重加权求和，每个维度采用 `0 / 1 / 2 / 3` 四档行为锚定等级。
  - **无引证自动降级铁律**：任何维度若给出 `>= 2` 级评价，必须附带在简历原文中真实存在的非空引证 `evidence_quote`；若引证缺失，运行时强制将其有效等级 `effective_level` 降级为 `1` 并标记 `downgraded_for_missing_quote=True`。
- **真实性置信度 `AuthenticityConfidence (0.0 – 100.0)` 与 `RiskTier`**：
  - 以基准置信度为起点，根据五重静态验真的正向实证（带量纲工程指标、多锚点工程伤疤、多日迭代真实代码仓）与负向疑点（无基线比例、年代穿越、套皮聚类、一次性空壳仓、高密度黑话）确定性加减合成，并映射为 `LOW / MEDIUM / HIGH / CRITICAL` 风险等级。

### 4.2 四路分流矩阵

| 判定优先级 | 触发条件 | 目标状态 | 后续动作 |
|---|---|---|---|
| **1. 硬门禁拦截** | `hard_gate_hits` 非空（如白字注入或硬底线不符） | `HARD_REJECTED` | 记录审计事件，不进入笔试 |
| **2. 能力未过线** | `CapabilityScore < blueprint.pass_threshold` | `ARCHIVED_LOW_FIT` | 结构化归档留存 |
| **3. 高分存疑灰区** | `CapabilityScore >= pass_threshold` 且 `AuthenticityConfidence < authenticity_gray_threshold` | `PAUSED_GRAY_REVIEW` | 不自动发函、不静默淘汰；呈交 HR/负责人一键拍板 `approve_exam` 或 `reject` |
| **4. 双轴达标过线** | `CapabilityScore >= pass_threshold` 且 `AuthenticityConfidence >= authenticity_gray_threshold` | 进入 `OutboxService` | 签发 HMAC-SHA256 笔试专属令牌 `/exam/<token>` |

### 4.3 `APPROVAL_GATE` 外发安全闸门与 HMAC 签名令牌
- **防篡改令牌**：笔试与面试链接均采用 `HMAC-SHA256(payload_b64, AIHR_SIGNING_SECRET)` 签名，载荷包含 `cid`（候选人 ID）、`job`（岗位 slug）、`type`（`EXAM` / `INTERVIEW`）、`iat`、`exp`（默认 72 小时有效期）与随机 `nonce`；篡改任意单字符即验签失败。
- **双模式切换**：
  - `APPROVAL_GATE`（默认推荐）：待发信件进入 `Outbox`（`PENDING_APPROVAL`），候选人状态为 `EXAM_PENDING_APPROVAL`；人工调用 `POST /api/outbox/{id}/approve` 确认后才执行实际投递并推进至 `WAITING_EXAM`。
  - `FULL_AUTO`：双轴过线且邮箱回查通过后立即自动投递并进入 `WAITING_EXAM`。
