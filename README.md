# AIHR — 模块化逻辑解耦、显式信封交接与红蓝攻防招聘系统

当前仓库已完成 **三维多对多耦合最高基线定锁（`LOCKED v1.0`）与九模块 27 份三档文档 `1:1` 对齐**，确立 **「模块内部工作逻辑物理隔离 × 跨模块经 `M0` 信封交接仓（`EnvelopeDepot`）与事件总线（`HandoffBus`）显式交接耦合」** 架构，并随仓内置零第三方依赖的 **AnchorLine `v1.2.0` 多人协作治理引擎**。

---

## 1. 核心基线与耦合拓扑入口

- **最高开发纪律与红线**：[AGENTS.md](./AGENTS.md)
- **九模块有向依赖 DAG、八大交接信封与 7 类交接事件总宪章**：[docs/00-BASELINE-CHARTER.md](./docs/00-BASELINE-CHARTER.md)
- **可视化三视角基线工作台（AnchorLine）**：[`.anchorline/WORKBENCH.html`](./.anchorline/WORKBENCH.html)（离线快照）或在线实时大屏 `http://127.0.0.1:18920`
- **产品动线 ↔ 功能交接 ↔ 代码模块三维耦合矩阵**：[`.anchorline/docs/04-COUPLING-MATRIX-AND-ADR.md`](./.anchorline/docs/04-COUPLING-MATRIX-AND-ADR.md)

---

## 2. 九模块通俗分工与前后交接路线图

```mermaid
flowchart LR
    M0["M0 系统底座与流程总控台\n档案交接仓 + 自动流转"]
    M1["M1 岗位要求与淘汰红线"] -->|"岗位评分标准\n+ 硬淘汰规则"| M0
    M0 -->|"核对岗位"| M2["M2 简历收集与隐私脱敏"]
    M2 -->|"脱敏简历档案\n(resume.parsed)"| M3["M3 简历查假与代码核验"]
    M1 -.->|"技术年份/模板词库"| M3
    M3 -->|"简历查假疑点清单\n(forensics.completed)"| M4["M4 简历打分与初筛分流"]
    M1 & M2 -.->|"评分权重 + 简历原话"| M4
    M4 -->|"初筛打分与分流结果\n(scoring.routed)"| M5["M5 人工复核与考试发信"]
    M2 -.->|"核对真实邮箱"| M5
    M5 -->|"已批准笔试链接"| M6["M6 防代写在线实战笔试"]
    M3 -.->|"按简历疑点出改写题"| M6
    M6 -->|"笔试及格回流\n自动准备发面试信"| M5
    M5 -->|"已批准面试链接"| M7["M7 免摄像头 AI 追问面试"]
    M3 & M6 -.->|"简历疑点 + 笔试写下的参数"| M7
    M2 & M3 & M4 & M5 & M6 & M7 -->|"只读汇总三关全部记录\n(interview.completed)"| M8["M8 终审报告与招聘漏斗"]
```

---

## 3. 多人协作快速接入（随仓内置 AnchorLine，零 `pip` 第三方依赖）

本仓库已内置完整 AnchorLine 运行时（仅需 **Python 3.10+** 标准库，支持 Windows / macOS / Linux），团队成员克隆后无需额外安装第三方依赖即可共享锁定基线、三维耦合冲击画布与防漂移门禁：

```bash
# 首次克隆：一键安装到 Antigravity (~/.gemini/config/plugins/anchorline) + 通用 Agent Skills (~/.agents/skills) 并执行 8 关门禁体检
python scripts/setup_anchorline.py

# 同时挂载 ZCode 四事件钩子并打开 127.0.0.1:18920 三视角基线大屏
python scripts/setup_anchorline.py --zcode --open-hub

# 免全局安装直接随仓拉起三视角工作台或执行 PR 严格门禁校验
python tools/anchorline/scripts/anchorline_cli.py --root . hub --port 18920 --open
python tools/anchorline/scripts/anchorline_cli.py --root . check --strict
```

---

## 4. 九模块「设计 × 功能 × 实现」三档对齐与上下游交接矩阵

> 按有向依赖顺序逐模块下发任务（如“下发 `M0`”）。执行器仅允许在该模块 `implementation.md` 白名单写集内编码，通过 `M0` `EnvelopeDepot + HandoffBus` 完成上下游交接握手，并在 `/studio/m{i}` 交付「上游交接输入 → 内部工作流步进 → 下游交接输出」四段式沙盘。

| 开发顺序 / 模块名称 | 这一关干什么 & 从上游接什么 | 交给下一关什么结果 | 设计档 | 功能与演示档 | 实现与任务单 |
|---|---|---|---|---|---|
| **第 1 步 · `M0` 系统底座与流程总控台** | 统一保管各关交接数据、自动推送到下一关，提供流程演示总控台 | `EnvelopeDepot` (`m0_envelopes`) + `HandoffBus` (`m0_handoff_events`) | [design.md](./docs/modules/M0-kernel-studio/design.md) | [functional.md](./docs/modules/M0-kernel-studio/functional.md) | [implementation.md](./docs/modules/M0-kernel-studio/implementation.md) |
| **第 2 步 · `M1` 岗位要求与淘汰红线** | 设置招什么人、怎么打分、哪些硬伤直接淘汰（默认内置 AI Agent 岗） | `BlueprintSnapshot` + `HardGateEvaluatorPort` (`blueprint.published`) | [design.md](./docs/modules/M1-blueprint-gates/design.md) | [functional.md](./docs/modules/M1-blueprint-gates/functional.md) | [implementation.md](./docs/modules/M1-blueprint-gates/implementation.md) |
| **第 3 步 · `M2` 简历收集与隐私脱敏** | 核对 `M1` 岗位后收投递/ZIP 简历，拦坏件与白字作弊，隐去姓名联系方式 | `ParsedResumeEnvelope` (`resume.parsed`) | [design.md](./docs/modules/M2-ingestion-redaction/design.md) | [functional.md](./docs/modules/M2-ingestion-redaction/functional.md) | [implementation.md](./docs/modules/M2-ingestion-redaction/implementation.md) |
| **第 4 步 · `M3` 简历查假与代码核验** | 接收 `M2` 脱敏简历，排查夸大数字、假年份、套模板与空壳 GitHub 仓 | `ForensicLedgerEnvelope` (`forensics.completed`) | [design.md](./docs/modules/M3-static-forensics/design.md) | [functional.md](./docs/modules/M3-static-forensics/functional.md) | [implementation.md](./docs/modules/M3-static-forensics/implementation.md) |
| **第 5 步 · `M4` 简历打分与初筛分流** | 核对 `M2` 简历原话与 `M3` 查假清单算分，分出进笔试、待人工复核或淘汰 | `ScoringRouteEnvelope` (`scoring.routed`) | [design.md](./docs/modules/M4-scoring-router/design.md) | [functional.md](./docs/modules/M4-scoring-router/functional.md) | [implementation.md](./docs/modules/M4-scoring-router/implementation.md) |
| **第 6 步 · `M5` 人工复核与考试发信** | 承接 `M4` 初筛与 `M6` 笔试回流名单，HR 拍板可疑简历并审核发送考试通知 | `InvitationTokenEnvelope(SENT)` (`invitation.updated`) | [design.md](./docs/modules/M5-outbox-gate/design.md) | [functional.md](./docs/modules/M5-outbox-gate/functional.md) | [implementation.md](./docs/modules/M5-outbox-gate/implementation.md) |
| **第 7 步 · `M6` 防代写在线实战笔试** | 验证 `M5` 笔试链接，结合 `M3` 疑点考代码排障+项目改写+交卷 90 秒追问 | `ExamAssessmentEnvelope` + `LockedCommitment` (`exam.graded`) | [design.md](./docs/modules/M6-adversarial-exam/design.md) | [functional.md](./docs/modules/M6-adversarial-exam/functional.md) | [implementation.md](./docs/modules/M6-adversarial-exam/implementation.md) |
| **第 8 步 · `M7` 免摄像头 AI 追问面试** | 验证 `M5` 面试链接，拿着 `M3` 疑点与 `M6` 笔试记录深挖矛盾、防提词器 | `InterviewAssessmentEnvelope` (`interview.completed`) | [design.md](./docs/modules/M7-redblue-interview/design.md) | [functional.md](./docs/modules/M7-redblue-interview/functional.md) | [implementation.md](./docs/modules/M7-redblue-interview/implementation.md) |
| **第 9 步 · `M8` 终审报告与招聘漏斗** | 只读汇总 `M1..M7` 全部记录，输出简历×笔试×面试对比报告与人数转化漏斗 | `ExecutiveDossierEnvelope` (`dossier.synthesized`) | [design.md](./docs/modules/M8-executive-dossier/design.md) | [functional.md](./docs/modules/M8-executive-dossier/functional.md) | [implementation.md](./docs/modules/M8-executive-dossier/implementation.md) |
