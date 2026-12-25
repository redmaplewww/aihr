# AIHR — 十一模块逻辑解耦、显式交接与全链路 AI 招聘核验系统

当前仓库已完成 **三维多对多耦合最高基线定锁（`LOCKED v2.0`）与十一模块 33 份三档文档 `1:1` 对齐（含 `M6` 18 分钟实战笔试完整试卷方案）**，确立 **「内部工作逻辑物理隔离 × 跨模块经 `M0` 档案交接仓与事件总线显式交接耦合」** 架构，并随仓内置零第三方依赖的 **AnchorLine 治理引擎**。

---

## 1. 核心基线与耦合拓扑入口

- **最高开发纪律与 `v2.0` 红线**：[AGENTS.md](./AGENTS.md)（重点含 **`M3` 全量 LLM 审查禁正则替代** 与 **Docker 盲盒用户测试禁读文档** 铁律）
- **十一模块有向依赖 DAG、10 大交接信封与 3 大内核只读端口总宪章**：[docs/00-BASELINE-CHARTER.md](./docs/00-BASELINE-CHARTER.md)
- **`M6` 默认首套 18 分钟完整试卷方案**：[docs/modules/M6-adversarial-exam/exam-paper-ai-agent-v1.md](./docs/modules/M6-adversarial-exam/exam-paper-ai-agent-v1.md)
- **可视化三视角基线工作台（AnchorLine）**：[`.anchorline/WORKBENCH.html`](./.anchorline/WORKBENCH.html)（离线快照）或在线大屏 `http://127.0.0.1:18920`
- **三维耦合矩阵文档**：[`.anchorline/docs/04-COUPLING-MATRIX-AND-ADR.md`](./.anchorline/docs/04-COUPLING-MATRIX-AND-ADR.md)

---

## 2. 十一模块通俗分工与前后交接路线图

```mermaid
flowchart LR
    M0["M0 系统底座与流程总控台\n档案交接仓 + 事件总线 + 3 个只读端口"]
    M1["M1 岗位要求与淘汰红线"] -->|"岗位六维标准\n+ 硬淘汰规则"| M0
    M0 -->|"核对岗位"| M2["M2 简历收集与隐私脱敏"]
    M2 -->|"脱敏简历档案\n(resume.parsed)"| M3["M3 深度查假与实测核验\n(全量LLM+AgentOPS+Docker盲测)"]
    M2 -->|"脱敏切片入库"| M9["M9 招聘全景知识库\n(简历/项目/标杆/开源指纹)"]
    M9 -.->|"雷同与优质标杆召回"| M3
    M10["M10 经验观察与自进化"] -.->|"已批准新审查经验"| M3
    M3 -.->|"自由洞察经验线索"| M10
    M3 -->|"五项必查+自由洞察+实测报告\n(forensics.completed)"| M4["M4 六维均衡打分与分流\n(单项<=25%防失衡)"]
    M4 -->|"初筛分流结果\n(scoring.routed)"| M5["M5 人工复核与考试发信"]
    M2 -.->|"核对真实邮箱"| M5
    M5 -->|"已批准笔试链接"| M6["M6 18 分钟轻量实战笔试\n(代码修复+短设计)"]
    M6 -->|"笔试及格回流面试信"| M5
    M5 -->|"已批准面试链接"| M7["M7 免摄像头七层追问面试\n(四源对质+防复制切屏护栏)"]
    M3 & M6 & M9 -.->|"疑点+开源Diff+盲测Bug+笔试笔记"| M7
    M2 & M3 & M4 & M5 & M6 & M7 -->|"只读汇总全流程记录"| M8["M8 终审报告与招聘漏斗"]
    M8 -.->|"一键收藏优质标杆"| M9
    M4 & M5 & M6 & M7 & M8 -.->|"偏差与纠偏样本"| M10
```

---

## 3. 多人协作快速接入（随仓内置 AnchorLine，零 `pip` 第三方依赖）

```bash
# 首次克隆：一键安装到 Antigravity + 通用 Agent Skills 并执行 8 关门禁体检
python scripts/setup_anchorline.py

# 拉起在线三视角基线大屏或执行 PR 严格门禁校验
python tools/anchorline/scripts/anchorline_cli.py --root . hub --port 18920 --open
python tools/anchorline/scripts/anchorline_cli.py --root . check --strict
```

---

## 4. 十一模块「设计 × 功能 × 实现」三档对齐总表

> 建议开发顺序：`M0 → M1 → M2 → M9 → M3 → M4 → M5 → M6 → M7 → M8 → M10`，每次仅下发一个模块。

| 开发顺序 / 模块名称 | 核心职责与关键上游输入 | 主要对外产出 | 设计档 | 功能与演示档 | 实现与任务单 |
|---|---|---|---|---|---|
| **第 1 步 · `M0` 系统底座与流程总控台** | 统一保管 10 类交接档案、9 类事件路由与 3 个只读端口，提供 `/studio` 四格演示框 | `EnvelopeDepot` + `HandoffBus` | [design.md](./docs/modules/M0-kernel-studio/design.md) | [functional.md](./docs/modules/M0-kernel-studio/functional.md) | [implementation.md](./docs/modules/M0-kernel-studio/implementation.md) |
| **第 2 步 · `M1` 岗位要求与淘汰红线** | 配置六维权重（单项 `<= 25%`）、防伪词库、18 分钟题包与切屏阈值、硬淘汰规则 | `BlueprintSnapshot` + `HardGateEvaluatorPort` | [design.md](./docs/modules/M1-blueprint-gates/design.md) | [functional.md](./docs/modules/M1-blueprint-gates/functional.md) | [implementation.md](./docs/modules/M1-blueprint-gates/implementation.md) |
| **第 3 步 · `M2` 简历收集与隐私脱敏** | 核对 `M1` 岗位收投递/ZIP，拦坏件与白字作弊，拆出隐私与盲评正文 | `ParsedResumeEnvelope` (`resume.parsed`) | [design.md](./docs/modules/M2-ingestion-redaction/design.md) | [functional.md](./docs/modules/M2-ingestion-redaction/functional.md) | [implementation.md](./docs/modules/M2-ingestion-redaction/implementation.md) |
| **第 4 步 · `M9` 招聘全景知识库** | 存历史简历、项目切片、优质标杆简历、技术栈、开源指纹与自由情报，混合召回 | `KnowledgeSyncEnvelope` + `KnowledgeBasePort` | [design.md](./docs/modules/M9-knowledge-hub/design.md) | [functional.md](./docs/modules/M9-knowledge-hub/functional.md) | [implementation.md](./docs/modules/M9-knowledge-hub/implementation.md) |
| **第 5 步 · `M3` 深度查假与实测核验** | 全量 LLM 必查五项+自由洞察、联动 `M9` 雷同与标杆、个人 Toy 提权/开源 Diff 降权、轻量化 AgentOPS、Docker 盲盒用户测试（禁读文档） | `ForensicLedgerEnvelope` (`forensics.completed`) | [design.md](./docs/modules/M3-static-forensics/design.md) | [functional.md](./docs/modules/M3-static-forensics/functional.md) | [implementation.md](./docs/modules/M3-static-forensics/implementation.md) |
| **第 6 步 · `M4` 六维均衡打分与分流** | 原文引证降档，六维融合防失衡（单项 `<= 25%`、扣分封顶递减、缺项重归一化）与五态分流 | `ScoringRouteEnvelope` (`scoring.routed`) | [design.md](./docs/modules/M4-scoring-router/design.md) | [functional.md](./docs/modules/M4-scoring-router/functional.md) | [implementation.md](./docs/modules/M4-scoring-router/implementation.md) |
| **第 7 步 · `M5` 人工复核与考试发信** | 承接 `M4` 初筛与 `M6` 笔试回流，HR 拍板灰区并审核发送考试通知激活链接 | `InvitationTokenEnvelope(SENT)` | [design.md](./docs/modules/M5-outbox-gate/design.md) | [functional.md](./docs/modules/M5-outbox-gate/functional.md) | [implementation.md](./docs/modules/M5-outbox-gate/implementation.md) |
| **第 8 步 · `M6` 18 分钟轻量实战笔试** | 10 分钟代码修复透明单测 + 8 分钟结合简历短设计（取消 90s Diff 追问），温和基础防作弊 | `ExamAssessmentEnvelope` + [试卷方案](./docs/modules/M6-adversarial-exam/exam-paper-ai-agent-v1.md) | [design.md](./docs/modules/M6-adversarial-exam/design.md) | [functional.md](./docs/modules/M6-adversarial-exam/functional.md) | [implementation.md](./docs/modules/M6-adversarial-exam/implementation.md) |
| **第 9 步 · `M7` 免摄像头七层追问面试** | 七层四维立体深挖、四源证据当面对质、禁复制/输入法焦点检测/全屏防切屏护栏（预留 Kiosk 壳） | `InterviewAssessmentEnvelope` | [design.md](./docs/modules/M7-redblue-interview/design.md) | [functional.md](./docs/modules/M7-redblue-interview/functional.md) | [implementation.md](./docs/modules/M7-redblue-interview/implementation.md) |
| **第 10 步 · `M8` 终审报告与招聘漏斗** | 只读汇总 `M1..M7` 全部记录，输出三关对比报告、UX/原创结论与全局漏斗 | `ExecutiveDossierEnvelope` (`dossier.synthesized`) | [design.md](./docs/modules/M8-executive-dossier/design.md) | [functional.md](./docs/modules/M8-executive-dossier/functional.md) | [implementation.md](./docs/modules/M8-executive-dossier/implementation.md) |
| **第 11 步 · `M10` 经验观察与自进化** | 观察偏差/纠偏/`M3` 新线索，LLM 归纳规则并在 `M9` 标杆库影子回测，人工审批热注入与回滚 | `EvolutionRuleEnvelope` + `EvolutionRulePort` | [design.md](./docs/modules/M10-evolution-observer/design.md) | [functional.md](./docs/modules/M10-evolution-observer/functional.md) | [implementation.md](./docs/modules/M10-evolution-observer/implementation.md) |
