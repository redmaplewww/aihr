# AIHR 功能文档 ↔ 代码双向追溯索引（TRACEABILITY-INDEX）

本索引用于保证后续修改任何功能时，都能**秒级定位对应的功能文档、后端代码、前端组件、测试用例与回退标签**。

## 1. 追溯规范

1. **源码锚点规范**：
   - Python 文件头部与核心类/函数/路由处标注：`# TRACE: M{i}-FN-0k / M{i}-DES-0k / M{i}-IMPL-0k -> docs/modules/M{i}-<slug>/functional.md`
   - TypeScript/React 文件头部与核心组件处标注：`// TRACE: M{i}-FN-0k / M{i}-DEMO-0k -> docs/modules/M{i}-<slug>/functional.md`
   - 自动化测试通过正则扫描验证该模块全部 `M{i}-FN-*` 与 `M{i}-DEMO-*` 均在真实源码中有对应 `TRACE:` 锚点。
2. **随时一键回退标签（Git Tags）**：
   - `baseline-v2.0-docs`：纯文档与 `v2.0` 基线起点（零业务代码，随时可回到干净基线）。
   - `module-m0-verified`：`M0` 底座与流程总控台通过全部单测、构建、浏览器实测与 8 关门禁后的稳定锚点（待本轮落地）。
   - 常用回退命令：`git status` → `git switch -c rollback-work <tag>`（安全新建分支回看/修改，不丢失现有历史）。

---

## 2. 十一模块总览与实现进度

| 模块 | 中文名称 | 功能文档入口 | 代码状态 | 验收回退标签 |
|---|---|---|---|---|
| `M0` | 系统底座与流程总控台 | [functional.md](./modules/M0-kernel-studio/functional.md) | 编码中 | `module-m0-verified`（待打标） |
| `M1` | 岗位要求与淘汰红线 | [functional.md](./modules/M1-blueprint-gates/functional.md) | 待开发 | — |
| `M2` | 简历收集与隐私脱敏 | [functional.md](./modules/M2-ingestion-redaction/functional.md) | 待开发 | — |
| `M9` | 招聘全景知识库 | [functional.md](./modules/M9-knowledge-hub/functional.md) | 待开发 | — |
| `M3` | 简历深度查假与实测核验 | [functional.md](./modules/M3-static-forensics/functional.md) | 待开发 | — |
| `M4` | 六维均衡打分与初筛分流 | [functional.md](./modules/M4-scoring-router/functional.md) | 待开发 | — |
| `M5` | 人工复核与考试发信 | [functional.md](./modules/M5-outbox-gate/functional.md) | 待开发 | — |
| `M6` | 18 分钟轻量实战笔试 | [functional.md](./modules/M6-adversarial-exam/functional.md) | 待开发 | — |
| `M7` | 免摄像头七层 AI 追问面试 | [functional.md](./modules/M7-redblue-interview/functional.md) | 待开发 | — |
| `M8` | 终审报告与招聘漏斗 | [functional.md](./modules/M8-executive-dossier/functional.md) | 待开发 | — |
| `M10` | 筛查经验观察与自进化引擎 | [functional.md](./modules/M10-evolution-observer/functional.md) | 待开发 | — |

---

## 3. `M0` 系统底座与流程总控台（功能编号 ↔ 代码位置明细）

| 功能 / 演示编号 | 对应文档章节 | 后端文件与关键符号 | 前端文件与组件 | 自动化测试 |
|---|---|---|---|---|
| `M0-FN-01` / `M0-DEMO-01` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | （编码完成后回填精确路径与符号） | — | `M0-TC-01` |
| `M0-FN-02` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | （编码完成后回填精确路径与符号） | — | `M0-TC-02` |
| `M0-FN-03` / `M0-DEMO-02` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | （编码完成后回填精确路径与符号） | — | `M0-TC-03` |
| `M0-FN-04` / `M0-DEMO-03` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | （编码完成后回填精确路径与符号） | — | `M0-TC-04` |
| `M0-FN-05` / `M0-DEMO-04` | [M0 functional.md](./modules/M0-kernel-studio/functional.md) | （编码完成后回填精确路径与符号） | — | `M0-TC-05` |
