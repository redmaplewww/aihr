# AIHR — 模块化逻辑解耦、显式信封交接与红蓝攻防招聘系统

当前仓库已完成 **三维多对多耦合最高基线定锁（`LOCKED v1.0`）与九模块 27 份三档文档 `1:1` 对齐**，确立 **「模块内部工作逻辑物理隔离 × 跨模块经 `M0` 信封交接仓（`EnvelopeDepot`）与事件总线（`HandoffBus`）显式交接耦合」** 架构，并随仓内置零第三方依赖的 **AnchorLine `v1.2.0` 多人协作治理引擎**。

---

## 1. 核心基线与耦合拓扑入口

- **最高开发纪律与红线**：[AGENTS.md](./AGENTS.md)
- **九模块有向依赖 DAG、八大交接信封与 7 类交接事件总宪章**：[docs/00-BASELINE-CHARTER.md](./docs/00-BASELINE-CHARTER.md)
- **可视化三视角基线工作台（AnchorLine）**：[`.anchorline/WORKBENCH.html`](./.anchorline/WORKBENCH.html)（离线快照）或在线实时大屏 `http://127.0.0.1:18920`
- **产品动线 ↔ 功能交接 ↔ 代码模块三维耦合矩阵**：[`.anchorline/docs/04-COUPLING-MATRIX-AND-ADR.md`](./.anchorline/docs/04-COUPLING-MATRIX-AND-ADR.md)

---

## 2. 九模块有向依赖与交接拓扑速览

```mermaid
flowchart LR
    M0["M0 微内核枢纽\nEnvelopeDepot + HandoffBus"]
    M1["M1 岗位蓝图与硬门禁源"] -->|"BlueprintSnapshot\n+ HardGatePort"| M0
    M0 -->|"校验岗位"| M2["M2 防注入采集与双态脱敏"]
    M2 -->|"ParsedResumeEnvelope\n(resume.parsed)"| M3["M3 五探针静态取证"]
    M1 -.->|"年代字典/套皮库"| M3
    M3 -->|"ForensicLedgerEnvelope\n(forensics.completed)"| M4["M4 原文引证双轴算分分流"]
    M1 & M2 -.->|"Rubric/门禁 + 盲评原文"| M4
    M4 -->|"ScoringRouteEnvelope\n(scoring.routed)"| M5["M5 灰区拍板与发函安全闸门"]
    M2 -.->|"IdentityVault 真回邮"| M5
    M5 -->|"SENT 态 EXAM 令牌握手"| M6["M6 三段式灰盒笔试与净空沙箱"]
    M3 -.->|"核心疑点出模块B题"| M6
    M6 -->|"exam.graded(passed)\n回流签发面试待发函"| M5
    M5 -->|"SENT 态 INTERVIEW 令牌握手"| M7["M7 三权分立红蓝对抗面试"]
    M3 & M6 -.->|"HYP-* 疑点 + LockedCommitment 供词锁"| M7
    M2 & M3 & M4 & M5 & M6 & M7 -->|"全链路只读信封汇聚\n(interview.completed)"| M8["M8 法庭级三维终审卷宗与漏斗"]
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

| 批次 / 模块 | 强依赖上游交接输入 | 对外发布信封与交接事件 | 设计档 | 功能与演示档 | 实现与任务单 |
|---|---|---|---|---|---|
| **Batch 1 · `M0`** 微内核交接仓与拓扑底座 | 承载全模块信封注册与事件订阅 | `EnvelopeDepot` (`m0_envelopes`) + `HandoffBus` (`m0_handoff_events`) | [design.md](./docs/modules/M0-kernel-studio/design.md) | [functional.md](./docs/modules/M0-kernel-studio/functional.md) | [implementation.md](./docs/modules/M0-kernel-studio/implementation.md) |
| **Batch 2 · `M1`** 岗位蓝图与硬门禁中心 | `M0` 交接仓与门禁端口注册器 | `BlueprintSnapshot` + `HardGateEvaluatorPort` (`blueprint.published`) | [design.md](./docs/modules/M1-blueprint-gates/design.md) | [functional.md](./docs/modules/M1-blueprint-gates/functional.md) | [implementation.md](./docs/modules/M1-blueprint-gates/implementation.md) |
| **Batch 3 · `M2`** 防注入采集与双态脱敏 | `M1` `BlueprintSnapshot`（校验投递岗位） | `ParsedResumeEnvelope` (`resume.parsed`) | [design.md](./docs/modules/M2-ingestion-redaction/design.md) | [functional.md](./docs/modules/M2-ingestion-redaction/functional.md) | [implementation.md](./docs/modules/M2-ingestion-redaction/implementation.md) |
| **Batch 4 · `M3`** 五探针静态真实性取证 | `M1` 年代字典/套皮库 + `M2` `OK` 态 `BlindEvalView` | `ForensicLedgerEnvelope` (`forensics.completed`) | [design.md](./docs/modules/M3-static-forensics/design.md) | [functional.md](./docs/modules/M3-static-forensics/functional.md) | [implementation.md](./docs/modules/M3-static-forensics/implementation.md) |
| **Batch 5 · `M4`** 正交双轴评分与五态分流 | `M1` Rubric/硬门禁端口 + `M2` 盲评原文 + `M3` 取证账本 | `ScoringRouteEnvelope` (`scoring.routed`) | [design.md](./docs/modules/M4-scoring-router/design.md) | [functional.md](./docs/modules/M4-scoring-router/functional.md) | [implementation.md](./docs/modules/M4-scoring-router/implementation.md) |
| **Batch 6 · `M5`** 灰区拍板与发函安全闸门 | `M1` 发函模式 + `M2` `IdentityVault` + `M4` 路由 + `M6` 笔试回流 | `InvitationTokenEnvelope(SENT)` (`invitation.updated`) | [design.md](./docs/modules/M5-outbox-gate/design.md) | [functional.md](./docs/modules/M5-outbox-gate/functional.md) | [implementation.md](./docs/modules/M5-outbox-gate/implementation.md) |
| **Batch 7 · `M6`** 三段式反 AI 笔试与沙箱 | `M5` `SENT` 态 `EXAM` 令牌 + `M1` 题包 + `M3` 核心疑点 | `ExamAssessmentEnvelope` + `LockedCommitment` (`exam.graded`) | [design.md](./docs/modules/M6-adversarial-exam/design.md) | [functional.md](./docs/modules/M6-adversarial-exam/functional.md) | [implementation.md](./docs/modules/M6-adversarial-exam/implementation.md) |
| **Batch 8 · `M7`** 三权分立红蓝对抗面试 | `M5` `SENT` 态 `INTERVIEW` 令牌 + `M1` 剧本 + `M3` 疑点 + `M6` 供词锁 | `InterviewAssessmentEnvelope` (`interview.completed`) | [design.md](./docs/modules/M7-redblue-interview/design.md) | [functional.md](./docs/modules/M7-redblue-interview/functional.md) | [implementation.md](./docs/modules/M7-redblue-interview/implementation.md) |
| **Batch 9 · `M8`** 法庭级三维终审卷宗与漏斗 | `M1..M7` 全套已封存交接信封（纯只读汇聚） | `ExecutiveDossierEnvelope` (`dossier.synthesized`) | [design.md](./docs/modules/M8-executive-dossier/design.md) | [functional.md](./docs/modules/M8-executive-dossier/functional.md) | [implementation.md](./docs/modules/M8-executive-dossier/implementation.md) |
