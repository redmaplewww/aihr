# M9 设计文档：招聘全景知识库

## 0. 三档双向对齐追溯表

| 主干能力项 | 本设计档 (`design.md`) | 功能与演示档 (`functional.md`) | 实现与任务单 (`implementation.md`) |
|---|---|---|---|
| 六类全量资产脱敏入库与结构化切片 | `M9-DES-01` | `M9-FN-01` / `M9-DEMO-01` | `M9-IMPL-01` / `M9-TC-01` |
| 三层混合检索与候选召回（仅召回供 LLM 裁定，严禁机械定罪） | `M9-DES-02` | `M9-FN-02` / `M9-DEMO-02` | `M9-IMPL-02` / `M9-TC-02` |
| 内核只读端口 `KnowledgeBasePort` 与 `M2/M8/M10` 自动沉淀闭环 | `M9-DES-03` | `M9-FN-03` / `M9-DEMO-03` | `M9-IMPL-03` / `M9-TC-03` |
| 知识库管理、雷同聚类与标杆参照透视台 | `M9-DES-04` | `M9-FN-04` / `M9-DEMO-02` | `M9-IMPL-04` / `M9-TC-04` |

---

## 1. 模块定位与上下游交接耦合契约

- **核心职责**：全系统的**招聘领域记忆与标杆底座**。把分散的历史简历、项目切片、**优质标杆简历（Gold Benchmark）**、技术栈演进图谱、培训班模板/热门开源库指纹以及团队自由情报文档统一管理起来，彻底取代原来只在 `M3` 内部狭隘查 LSH 的小桶。
- **强依赖上游交接输入与事件订阅**：
  1. 订阅 **`M2` `resume.parsed`**（仅索引 `parse_status == "OK"` 的 **`blind_eval_view` 脱敏内容**，严禁写入 `identity_vault` 姓名手机邮箱）；
  2. 订阅 **`M8` `dossier.synthesized`**（记录可晋升候选池；经 HR 一键标星后，将高核验真分优秀档案转存为 `GOLD_BENCHMARK_RESUME` 优质标杆）；
  3. 订阅 **`M10` `evolution.rule_published`**（将已批准上线的新审查经验规则归档为 `FREEFORM_INTEL` 供检索与追溯）。
- **向下游输出的交接契约与只读端口**：
  - 向 `M0 EnvelopeDepot` 注册只读端口 **`KnowledgeBasePort`**（`depot.query_knowledge(query_text, asset_types, job_slug, top_k)`）并发布 `KnowledgeSyncEnvelope` + `knowledge.indexed` 事件：
    1. **`M3`（核心查假与实测）**：召回 Top-K 历史相似项目切片、培训班模板、热门开源库骨架指纹与**优质标杆简历**，**全部交由 `M3` LLM 做语义对比裁定**；
    2. **`M7`（七层追问面试）**：拉取命中的雷同模板/开源原型参考摘要作为当面对质弹药；
    3. **`M10`（自进化观察引擎）**：在 `M9` 历史库与 `GOLD_BENCHMARK_RESUME` 标杆库上运行**影子回放防误杀回测**。
- **明确不做什么（Non-Goals）**：绝不直接输出“判定抄袭”或“淘汰候选人”的硬结论——知识库只负责“精准把参考证据捞出来递给 LLM”，最终性质由 `M3` LLM 研判。

---

## 2. 核心架构机制设计

### M9-DES-01：六类全量资产脱敏入库与项目级切片
- 统一管理 6 类资产枚举：`CANDIDATE_RESUME`（脱敏历史简历）、`PROJECT_SLICE`（按项目切分的独立切片）、`GOLD_BENCHMARK_RESUME`（优质标杆简历与高水平真实项目样本）、`TECH_STACK_GRAPH`（技术栈发布时间与替代演进知识）、`TEMPLATE_AND_OSS_FINGERPRINT`（培训班高频模板与热门开源库结构指纹，记录上游 repo URL 与关键目录/函数骨架）、`FREEFORM_INTEL`（团队沉淀的招聘经验、踩坑笔记、岗位资料等任意 Markdown/JSON 自由文档）。
- 入库前统一经过 PII 脱敏校验，严禁包含未脱敏手机号、邮箱或身份证号；项目段落自动切为独立 `PROJECT_SLICE` 方便跨简历精准召回。

### M9-DES-02：三层混合检索与候选召回（离线可用）
- **第一层（语义向量）**：配置 Embedding API 时启用向量余弦检索；未配置或离线时自动平滑降级到本地 SQLite FTS/BM25 词法检索（明确标注 `retrieval_mode`）；
- **第二层（去标题结构骨架召回）**：剥离包装项目名，提取技术栈组合与架构词元，精准捕获“换壳改名”的培训班项目或热门开源库；
- **第三层（元数据与资产类型过滤）**：支持按 `job_slug`、`asset_type`、`tech_stack`、`tags` 组合过滤，按融合分（RRF）返回 Top-K 片段与来源引用。

### M9-DES-03：`KnowledgeBasePort` 注册与 `M2/M8/M10` 闭环沉淀
- 模块挂载时调用 `depot.register_knowledge_port(service.query_knowledge)`。
- 每次新增、更新、晋升标杆或归档文档均写入 `KnowledgeSyncEnvelope` 并发射 `knowledge.indexed` 事件。

### M9-DES-04：标杆晋升、开源指纹维护与聚类可视化
- 支持管理员手动上传任意自由文档/标杆简历/开源指纹；支持对 `M8` 高核验真分档案一键「收录为优质标杆简历」；实时聚合并展示相似项目簇与开源库命中分布。

```mermaid
flowchart LR
    In1["M2 resume.parsed\n(仅 BlindEvalView 脱敏正文)"] --> KB["M9 招聘全景知识库\n6 类资产 + 切片 + 三层混合索引"]
    In2["M8 dossier.synthesized\n(HR 一键收藏优质标杆)"] --> KB
    In3["M10 evolution.rule_published\n+ 人工上传自由情报/开源指纹"] --> KB
    KB -->|"register_knowledge_port\n+ emit(knowledge.indexed)"| Depot["M0 内核只读端口"]
    Depot -->|"Top-K 候选片段与标杆"| M3["M3 LLM 雷同与标杆裁定"]
    Depot -->|"历史+标杆影子回测集"| M10["M10 防误杀影子回放"]
    Depot -->|"雷同参考摘要"| M7["M7 四源交叉对质"]
```
