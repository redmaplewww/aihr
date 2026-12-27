// TRACE: M0-FN-01..05 / M1..M10 -> docs/modules/M0-kernel-studio/functional.md

import { type ComponentType, useEffect, useState } from "react";
import { getDemos, getHealth, getRecentEvents, getSubjectHandoffs, getTopology, runM0Demo } from "./kernel/api";
import { stripBase } from "./kernel/basePath";
import { NativeDialog } from "./kernel/NativeDialog";
import { StepPlayer } from "./kernel/StepPlayer";
import { TopologyBar } from "./kernel/TopologyBar";
import type {
  DemoCatalogItem,
  DemoRunResult,
  HandoffEventRecord,
  HealthInfo,
  SubjectHandoffs,
  TopologySnapshot,
} from "./kernel/types";

type StudioPanelProps = {
  initialCandidateId?: string;
  onJumpToModule?: (moduleId: string, candidateId?: string) => void;
};

declare global {
  interface ImportMeta {
    glob<T = unknown>(pattern: string, opts: { eager: true }): Record<string, T>;
  }
}

// 通过 Vite 约定式动态发现装配模块面板与独立候选人页，保持 CD-000 与业务模块零静态 import 耦合
const _panelMods = import.meta.glob<Record<string, ComponentType<StudioPanelProps>>>("./modules/*/*StudioPanel.tsx", {
  eager: true,
});
const _pageMods = import.meta.glob<Record<string, ComponentType<Record<string, string>>>>("./modules/*/*Page.tsx", {
  eager: true,
});

const STUDIO_PANELS: Record<string, ComponentType<StudioPanelProps>> = {};
for (const mod of Object.values(_panelMods)) {
  for (const [exportName, comp] of Object.entries(mod)) {
    const m = exportName.match(/^(M\d+)StudioPanel$/);
    if (m) STUDIO_PANELS[m[1]] = comp;
  }
}

function findPageComponent(name: string): ComponentType<Record<string, string>> | null {
  for (const mod of Object.values(_pageMods)) {
    if (name in mod) return mod[name];
  }
  return null;
}

const ApplyPageComp = findPageComponent("ApplyPage");
const ExamPageComp = findPageComponent("ExamPage");
const InterviewPageComp = findPageComponent("InterviewPage");

const NAV_GROUPS: Array<{ label: string; items: Array<{ id: string; title: string }> }> = [
  {
    label: "总览与终审",
    items: [{ id: "M8", title: "终审报告与漏斗" }],
  },
  {
    label: "岗位与采集",
    items: [
      { id: "M1", title: "岗位要求与红线" },
      { id: "M2", title: "简历收集与脱敏" },
    ],
  },
  {
    label: "查假与初筛",
    items: [
      { id: "M3", title: "深度查假与实测" },
      { id: "M4", title: "六维打分与分流" },
    ],
  },
  {
    label: "发信与阅卷",
    items: [
      { id: "M5", title: "复核与发信箱" },
      { id: "M6", title: "笔试卷与批改" },
      { id: "M7", title: "面试聊天记录" },
    ],
  },
  {
    label: "知识库与进化",
    items: [
      { id: "M9", title: "招聘全景知识库" },
      { id: "M10", title: "经验观察与进化" },
      { id: "M0", title: "底座与交接总览" },
    ],
  },
];

const MODULE_TITLES: Record<string, string> = Object.fromEntries(
  NAV_GROUPS.flatMap((g) => g.items.map((it) => [it.id, it.title]))
);

function matchStandaloneRoute(): { kind: "apply" | "exam" | "interview"; param: string } | null {
  const path = stripBase(window.location.pathname);
  if (path === "/apply" || path === "/apply/") {
    return { kind: "apply", param: "ai-agent-engineer" };
  }
  const applyM = path.match(/^\/apply\/([^/]+)/);
  if (applyM) return { kind: "apply", param: decodeURIComponent(applyM[1]) };
  const examM = path.match(/^\/exam\/([^/]+)/);
  if (examM) return { kind: "exam", param: decodeURIComponent(examM[1]) };
  const itvM = path.match(/^\/interview\/([^/]+)/);
  if (itvM) return { kind: "interview", param: decodeURIComponent(itvM[1]) };
  return null;
}

function initialSelectedModule(): string {
  const m = stripBase(window.location.pathname).match(/^\/studio\/(m\d+)/i);
  if (m) return m[1].toUpperCase();
  return "M8";
}

export default function App() {
  const standalone = matchStandaloneRoute();
  if (standalone?.kind === "apply") {
    return ApplyPageComp ? <ApplyPageComp jobSlug={standalone.param} /> : <div className="panel muted">模块尚未挂载</div>;
  }
  if (standalone?.kind === "exam") {
    return ExamPageComp ? <ExamPageComp token={standalone.param} /> : <div className="panel muted">模块尚未挂载</div>;
  }
  if (standalone?.kind === "interview") {
    return InterviewPageComp ? <InterviewPageComp token={standalone.param} /> : <div className="panel muted">模块尚未挂载</div>;
  }

  return <StudioShell />;
}

function StudioShell() {
  const [topology, setTopology] = useState<TopologySnapshot | null>(null);
  const [demos, setDemos] = useState<DemoCatalogItem[]>([]);
  const [selectedModuleId, setSelectedModuleId] = useState(initialSelectedModule);
  const [focusCandidateId, setFocusCandidateId] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [activeScenarioId, setActiveScenarioId] = useState("");
  const [demoResult, setDemoResult] = useState<DemoRunResult | null>(null);
  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [noticeMsg, setNoticeMsg] = useState("");
  const [seeding, setSeeding] = useState(false);
  const [seedNonce, setSeedNonce] = useState(0);

  const [healthOpen, setHealthOpen] = useState(false);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [recentEvents, setRecentEvents] = useState<HandoffEventRecord[]>([]);

  const [traceOpen, setTraceOpen] = useState(false);
  const [subjectInput, setSubjectInput] = useState("cand_seed_lin");
  const [traceData, setTraceData] = useState<SubjectHandoffs | null>(null);
  const [traceError, setTraceError] = useState("");

  useEffect(() => {
    Promise.all([getTopology(), getDemos(), getHealth()])
      .then(([topo, demoResp, h]) => {
        setTopology(topo);
        setDemos(demoResp.demos);
        setHealth(h);
      })
      .catch((err: unknown) => {
        setErrorMsg(err instanceof Error ? err.message : "加载工作台数据失败");
      });
  }, []);

  function jumpToModule(moduleId: string, candidateId?: string) {
    setSelectedModuleId(moduleId);
    if (candidateId) setFocusCandidateId(candidateId);
    setSidebarOpen(false);
  }

  async function handleRunScenario(scenarioId: string) {
    setErrorMsg("");
    setActiveScenarioId(scenarioId);
    setRunning(true);
    try {
      const res = await runM0Demo(scenarioId);
      setDemoResult(res);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "演示运行失败");
    } finally {
      setRunning(false);
    }
  }

  async function handleSeedData() {
    setSeeding(true);
    setErrorMsg("");
    setNoticeMsg("");
    try {
      const r = await fetch("/api/m0/seed-sample-data?force=true", { method: "POST" });
      const body = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(body.detail || `载入失败（HTTP ${r.status}）`);
      setNoticeMsg(`已载入 ${body.count ?? 6} 名仿真候选人数据并刷新所有模块。`);
      setSeedNonce((n) => n + 1);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "载入测试数据失败");
    } finally {
      setSeeding(false);
    }
  }

  async function handleOpenHealth() {
    setHealthOpen(true);
    setErrorMsg("");
    try {
      const [h, ev] = await Promise.all([getHealth(), getRecentEvents(20)]);
      setHealth(h);
      setRecentEvents(ev.events);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "读取系统运行状态失败");
    }
  }

  async function handleQueryTrace() {
    const trimmed = subjectInput.trim();
    if (!trimmed) return;
    setTraceError("");
    try {
      const data = await getSubjectHandoffs(trimmed);
      setTraceData(data);
    } catch (err: unknown) {
      setTraceError(err instanceof Error ? err.message : "查询流转记录失败");
    }
  }

  function renderSelectedPanel() {
    if (selectedModuleId === "M0") {
      return (
        <>
          {topology && (
            <TopologyBar
              topology={topology}
              selectedModuleId={selectedModuleId}
              onSelectModule={(id) => jumpToModule(id)}
            />
          )}
          <details className="demo-drawer" open>
            <summary>M0 底座交接演练沙盘</summary>
            <div className="demo-drawer-body">
              <StepPlayer
                title="M0 底座交接演练"
                demos={demos}
                activeScenarioId={activeScenarioId}
                running={running}
                result={demoResult}
                onRunScenario={handleRunScenario}
              />
            </div>
          </details>
        </>
      );
    }
    const Panel = STUDIO_PANELS[selectedModuleId];
    if (!Panel) return <div className="panel muted">模块尚未挂载</div>;
    return (
      <Panel
        key={seedNonce}
        initialCandidateId={selectedModuleId === "M6" || selectedModuleId === "M7" ? focusCandidateId : undefined}
        onJumpToModule={selectedModuleId === "M8" ? jumpToModule : undefined}
      />
    );
  }

  return (
    <div className="app-layout">
      <aside className={`app-sidebar ${sidebarOpen ? "open" : ""}`} aria-label="主导航">
        <div className="sidebar-brand">
          <span className="brand-mark" aria-hidden="true">HR</span>
          <div>
            <h1 className="brand-title">AIHR 招聘工作台</h1>
            <div className="brand-sub">AI Agent 研发岗</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <div className="nav-group-label">{group.label}</div>
              {group.items.map((it) => (
                <button
                  key={it.id}
                  type="button"
                  className="nav-item"
                  aria-current={selectedModuleId === it.id ? "page" : undefined}
                  onClick={() => jumpToModule(it.id)}
                >
                  <span className="nav-code">{it.id}</span>
                  <span>{it.title}</span>
                </button>
              ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="llm-status-line">
            <span className={`llm-dot ${health?.llm_configured ? "online" : "offline"}`} aria-hidden="true" />
            <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              {health?.llm_configured ? health.llm_model : "模型待配置"}
            </span>
          </div>
          <button
            type="button"
            className="sidebar-seed-btn"
            disabled={seeding}
            onClick={handleSeedData}
          >
            {seeding ? "正在刷新..." : "刷新测试数据"}
          </button>
        </div>
      </aside>

      <div className="app-main">
        <header className="app-topbar">
          <div className="topbar-title-group">
            <button
              type="button"
              className="btn-ghost btn-sm mobile-menu-btn"
              onClick={() => setSidebarOpen((v) => !v)}
            >
              菜单
            </button>
            <span className="topbar-code-badge">{selectedModuleId}</span>
            <h2 className="topbar-title">{MODULE_TITLES[selectedModuleId] || selectedModuleId}</h2>
          </div>
          <div className="topbar-actions">
            <button type="button" className="btn-ghost btn-sm" onClick={() => jumpToModule("M0")}>
              交接图谱
            </button>
            <button
              type="button"
              className="btn-secondary btn-sm"
              onClick={() => {
                setTraceOpen(true);
                setTraceError("");
              }}
            >
              候选人追踪
            </button>
            <button type="button" className="btn-primary btn-sm" onClick={handleOpenHealth}>
              系统状态
            </button>
          </div>
        </header>

        <main className="app-content">
          {errorMsg && <div className="error-banner">{errorMsg}</div>}
          {noticeMsg && <div className="ok-banner">{noticeMsg}</div>}
          {renderSelectedPanel()}
        </main>
      </div>

      <NativeDialog
        open={healthOpen}
        title="系统运行状态"
        onClose={() => setHealthOpen(false)}
      >
        {health ? (
          <>
            <table className="kv-table">
              <tbody>
                <tr>
                  <th>数据库模式</th>
                  <td>{health.db.journal_mode.toUpperCase()}（外键约束：{health.db.foreign_keys ? "已开启" : "未开启"}）</td>
                </tr>
                <tr>
                  <th>数据表数量</th>
                  <td>{health.db.table_count} 张</td>
                </tr>
                <tr>
                  <th>大模型网关</th>
                  <td>{health.llm_model}</td>
                </tr>
                <tr>
                  <th>内核端口</th>
                  <td>
                    {Object.entries(health.ports)
                      .map(([k, v]) => `${k}：${v ? "已挂载" : "待挂载"}`)
                      .join(" ｜ ")}
                  </td>
                </tr>
              </tbody>
            </table>
            <h4 className="cell-title">最近交接流水</h4>
            {recentEvents.length > 0 ? (
              recentEvents.map((ev) => (
                <div key={ev.event_id} className="step-row">
                  <div className="step-head">
                    <span>
                      {ev.producer_module} · {ev.event_type}（{ev.subject_id}）
                    </span>
                    <span className="status-tag warn">{ev.dispatch_status}</span>
                  </div>
                  <div className="step-detail">{ev.detail}</div>
                </div>
              ))
            ) : (
              <div className="muted">当前尚未产生线上交接事件。</div>
            )}
          </>
        ) : (
          <div className="muted">正在读取状态...</div>
        )}
      </NativeDialog>

      <NativeDialog
        open={traceOpen}
        title="候选人流转追踪"
        onClose={() => setTraceOpen(false)}
      >
        <div className="search-row">
          <input
            type="text"
            className="text-input"
            value={subjectInput}
            onChange={(e) => setSubjectInput(e.target.value)}
            placeholder="输入候选人编号（如 cand_seed_lin）"
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.nativeEvent.isComposing) {
                handleQueryTrace();
              }
            }}
          />
          <button type="button" className="btn-primary" onClick={handleQueryTrace}>
            查询
          </button>
        </div>
        {traceError && <div className="error-banner">{traceError}</div>}
        {traceData && (
          <>
            <div className="muted" style={{ marginBottom: 8 }}>
              共找到 {traceData.envelopes.length} 份交接档案，{traceData.events.length} 条流转事件。
            </div>
            {traceData.envelopes.length === 0 && traceData.events.length === 0 ? (
              <div className="muted">该编号暂无正式落盘的交接记录。</div>
            ) : (
              <pre className="code-block light">{JSON.stringify(traceData, null, 2)}</pre>
            )}
          </>
        )}
      </NativeDialog>
    </div>
  );
}
