# AIHR — 模块化解耦与红蓝攻防招聘系统（基线与三档文档导航）

当前仓库已完成 **`v1.0` 最高基线定锁与九模块三档文档 `1:1` 对齐**（`M0` 微内核 + `M1..M8` 逐模块下发开发模式），并已随仓内置零第三方依赖的 **AnchorLine `v1.2.0` 多人协作治理引擎**（`tools/anchorline/` + `.agents/` + `.mcp.json`）。

---

## 1. 核心基线入口

- **最高开发纪律与红线**：[AGENTS.md](./AGENTS.md)
- **九模块解耦总宪章与跨模块信封契约总表**：[docs/00-BASELINE-CHARTER.md](./docs/00-BASELINE-CHARTER.md)
- **可视化三视角基线工作台（AnchorLine）**：[`.anchorline/WORKBENCH.html`](./.anchorline/WORKBENCH.html)（离线零服务快照）或在线交互大屏 `http://127.0.0.1:18920`
- **架构图与三维耦合矩阵索引**：[`.anchorline/docs/README.md`](./.anchorline/docs/README.md)

---

## 2. 多人协作快速接入（随仓内置 AnchorLine，零 `pip` 第三方依赖）

本仓库已内置完整 AnchorLine 运行时（仅需 **Python 3.10+** 标准库，支持 Windows / macOS / Linux），团队成员克隆仓库后无需额外安装第三方包即可共享同一套锁定基线、三维架构画布与防漂移门禁：

### A. 首次克隆一键挂载 AI 宿主插件与防漂移钩子（推荐）

```bash
# 一键安装到 Antigravity (~/.gemini/config/plugins/anchorline) + 通用 Agent Skills (~/.agents/skills) 并执行基线严格体检
python scripts/setup_anchorline.py

# 若同时使用 ZCode，附加挂载 ZCode 四事件防漂移钩子并自动打开 127.0.0.1:18920 三视角基线大屏
python scripts/setup_anchorline.py --zcode --open-hub
```

> **免安装开箱即用说明**：仓库根目录已同时提供 `.agents/rules/anchorline.md`、`.agents/skills/anchorline-{architect,governor}` 与 `.mcp.json`。即便协作成员暂未执行全局插件安装，支持工作区规则/技能或 `.mcp.json` 的 AI 编码工具也能自动识别最高基线规范与随仓 CLI。

### B. 多人协作日常基线命令（免安装随仓直跑）

```bash
# 1. 拉起本地三视角交互基线工作台（审核台 / 架构全景画布 / 五子页底账）
python tools/anchorline/scripts/anchorline_cli.py --root . hub --port 18920 --open

# 2. 拉起桌面右下角多会话跟随模块热力领航卡 (Corner HUD)
python tools/anchorline/scripts/anchorline_cli.py --root . hud

# 3. 动某模块代码前先声明开发焦点（例如认领 M0）
python tools/anchorline/scripts/anchorline_cli.py --root . focus --nodes PRD-000,FN-000,CD-000 --summary "按 M0 任务单实现微内核与 Studio 底座"

# 4. 提交 PR 前执行 8 项工作路径门禁与契约防漂移严格校验（必须 8/8 PASS）
python tools/anchorline/scripts/anchorline_cli.py --root . check --strict
```

### C. 多人协作防冲突与变更规约
1. **逐模块领单开发**：严格按 `M0 -> M1..M8` 单模块写集隔离推进（见各模块 `implementation.md` 的允许写集白名单），严禁跨模块横向 `import` 或偷改未认领模块目录。
2. **锁定契约防暗改**：当前 `PRD-* / FN-* / BND-* / WF-* / PRM-*` 已正式定锁（`LOCKED v1.0`）。如需调整受保护契约，必须先同步讨论修订三档文档并通过 `propose-amend` 提交 `PAMD-*` 待审变更单，经项目负责人在三视角工作台批准升版后方可合入。
3. **会话日志免冲突**：本地 AI 会话动态轨迹（`.anchorline/session_tracks.json`、`runtime_warnings.json`）已加入 `.gitignore`，避免多人并行开发产生无关 Git 冲突。

---

## 3. 九模块「设计 × 功能 × 实现」三档对齐矩阵

> 下发开发任务时，直接指定模块编号（如“下发 `M0`”），执行器仅允许在该模块的 `implementation.md` 限定写集内开发，并交付 `functional.md` 定义的可视化工作流与预置样本演示沙盘。

| 模块 | 模块名称 | 设计文档（Why & 机制） | 功能与演示文档（Workflow & Demo） | 实现与测试任务单（Where & Spec） |
|---|---|---|---|---|
| **`M0`** | 微内核与全流程工作流演示底座 | [design.md](./docs/modules/M0-kernel-studio/design.md) | [functional.md](./docs/modules/M0-kernel-studio/functional.md) | [implementation.md](./docs/modules/M0-kernel-studio/implementation.md) |
| **`M1`** | 岗位蓝图与硬门禁规则中心 | [design.md](./docs/modules/M1-blueprint-gates/design.md) | [functional.md](./docs/modules/M1-blueprint-gates/functional.md) | [implementation.md](./docs/modules/M1-blueprint-gates/implementation.md) |
| **`M2`** | 简历采集、防注入解析与双态脱敏 | [design.md](./docs/modules/M2-ingestion-redaction/design.md) | [functional.md](./docs/modules/M2-ingestion-redaction/functional.md) | [implementation.md](./docs/modules/M2-ingestion-redaction/implementation.md) |
| **`M3`** | 五重静态真实性取证引擎 | [design.md](./docs/modules/M3-static-forensics/design.md) | [functional.md](./docs/modules/M3-static-forensics/functional.md) | [implementation.md](./docs/modules/M3-static-forensics/implementation.md) |
| **`M4`** | 正交双轴评分与四路分流决策 | [design.md](./docs/modules/M4-scoring-router/design.md) | [functional.md](./docs/modules/M4-scoring-router/functional.md) | [implementation.md](./docs/modules/M4-scoring-router/implementation.md) |
| **`M5`** | 灰区人工复核与发函安全闸门 | [design.md](./docs/modules/M5-outbox-gate/design.md) | [functional.md](./docs/modules/M5-outbox-gate/functional.md) | [implementation.md](./docs/modules/M5-outbox-gate/implementation.md) |
| **`M6`** | 反 AI 三段式灰盒笔试与隔离沙箱 | [design.md](./docs/modules/M6-adversarial-exam/design.md) | [functional.md](./docs/modules/M6-adversarial-exam/functional.md) | [implementation.md](./docs/modules/M6-adversarial-exam/implementation.md) |
| **`M7`** | 三权分立红蓝对抗面试引擎 | [design.md](./docs/modules/M7-redblue-interview/design.md) | [functional.md](./docs/modules/M7-redblue-interview/functional.md) | [implementation.md](./docs/modules/M7-redblue-interview/implementation.md) |
| **`M8`** | 法庭级三维终审卷宗与漏斗看板 | [design.md](./docs/modules/M8-executive-dossier/design.md) | [functional.md](./docs/modules/M8-executive-dossier/functional.md) | [implementation.md](./docs/modules/M8-executive-dossier/implementation.md) |
