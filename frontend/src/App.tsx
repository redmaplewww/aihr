// TRACE: M0-FN-01..05 / M1..M10 -> docs/modules/M0-kernel-studio/functional.md

import { useEffect, useState } from "react";
import { getDemos, getHealth, getRecentEvents, getSubjectHandoffs, getTopology, runM0Demo } from "./kernel/api";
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
import { M1StudioPanel } from "./modules/m1_blueprint_gates/M1StudioPanel";
import { ApplyPage } from "./modules/m2_ingestion_redaction/ApplyPage";
import { M2StudioPanel } from "./modules/m2_ingestion_redaction/M2StudioPanel";
import { M3StudioPanel } from "./modules/m3_static_forensics/M3StudioPanel";
import { M4StudioPanel } from "./modules/m4_scoring_router/M4StudioPanel";
import { M5StudioPanel } from "./modules/m5_outbox_gate/M5StudioPanel";
import { ExamPage } from "./modules/m6_adversarial_exam/ExamPage";
import { M6StudioPanel } from "./modules/m6_adversarial_exam/M6StudioPanel";
import { InterviewPage } from "./modules/m7_redblue_interview/InterviewPage";
import { M7StudioPanel } from "./modules/m7_redblue_interview/M7StudioPanel";
import { M8StudioPanel } from "./modules/m8_executive_dossier/M8StudioPanel";
import { M9StudioPanel } from "./modules/m9_knowledge_hub/M9StudioPanel";
import { M10StudioPanel } from "./modules/m10_evolution_observer/M10StudioPanel";

function matchStandaloneRoute(): { kind: "apply" | "exam" | "interview"; param: string } | null {
  const path = window.location.pathname;
  const applyM = path.match(/^\/apply\/([^/]+)/);
  if (applyM) return { kind: "apply", param: decodeURIComponent(applyM[1]) };
  const examM = path.match(/^\/exam\/([^/]+)/);
  if (examM) return { kind: "exam", param: decodeURIComponent(examM[1]) };
  const itvM = path.match(/^\/interview\/([^/]+)/);
  if (itvM) return { kind: "interview", param: decodeURIComponent(itvM[1]) };
  return null;
}

function initialSelectedModule(): string {
  const m = window.location.pathname.match(/^\/studio\/(m\d+)/i);
  if (m) return m[1].toUpperCase();
  return "M0";
}

export default function App() {
  const standalone = matchStandaloneRoute();
  if (standalone?.kind === "apply") return <ApplyPage jobSlug={standalone.param} />;
  if (standalone?.kind === "exam") return <ExamPage token={standalone.param} />;
  if (standalone?.kind === "interview") return <InterviewPage token={standalone.param} />;

  return <StudioShell />;
}

function StudioShell() {
  const [topology, setTopology] = useState<TopologySnapshot | null>(null);
  const [demos, setDemos] = useState<DemoCatalogItem[]>([]);
  const [selectedModuleId, setSelectedModuleId] = useState(initialSelectedModule);
  const [activeScenarioId, setActiveScenarioId] = useState("");
  const [demoResult, setDemoResult] = useState<DemoRunResult | null>(null);
  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const [healthOpen, setHealthOpen] = useState(false);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [recentEvents, setRecentEvents] = useState<HandoffEventRecord[]>([]);

  const [traceOpen, setTraceOpen] = useState(false);
  const [subjectInput, setSubjectInput] = useState("cand_demo_001");
  const [traceData, setTraceData] = useState<SubjectHandoffs | null>(null);
  const [traceError, setTraceError] = useState("");

  useEffect(() => {
    Promise.all([getTopology(), getDemos()])
      .then(([topo, demoResp]) => {
        setTopology(topo);
        setDemos(demoResp.demos);
      })
      .catch((err: unknown) => {
        setErrorMsg(err instanceof Error ? err.message : "加载总控台数据失败");
      });
  }, []);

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
    switch (selectedModuleId) {
      case "M0":
        return (
          <StepPlayer
            demos={demos}
            activeScenarioId={activeScenarioId}
            running={running}
            result={demoResult}
            onRunScenario={handleRunScenario}
          />
        );
      case "M1": return <M1StudioPanel />;
      case "M2": return <M2StudioPanel />;
      case "M9": return <M9StudioPanel />;
      case "M3": return <M3StudioPanel />;
      case "M4": return <M4StudioPanel />;
      case "M5": return <M5StudioPanel />;
      case "M6": return <M6StudioPanel />;
      case "M7": return <M7StudioPanel />;
      case "M8": return <M8StudioPanel />;
      case "M10": return <M10StudioPanel />;
      default: return null;
    }
  }

  return (
    <div className="studio-shell">
      <header className="studio-topbar">
        <h1 className="studio-brand">AIHR 招聘工作流总台</h1>
        <div className="topbar-actions">
          <button
            type="button"
            className="btn-secondary"
            onClick={() => {
              setTraceOpen(true);
              setTraceError("");
            }}
          >
            候选人流转追踪
          </button>
          <button type="button" className="btn-primary" onClick={handleOpenHealth}>
            系统运行状态
          </button>
        </div>
      </header>

      {errorMsg && <div className="error-banner">{errorMsg}</div>}

      {topology && (
        <TopologyBar
          topology={topology}
          selectedModuleId={selectedModuleId}
          onSelectModule={setSelectedModuleId}
        />
      )}

      {renderSelectedPanel()}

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
                  <th>已建数据表</th>
                  <td>{health.db.tables.join("、")}</td>
                </tr>
                <tr>
                  <th>大模型网关</th>
                  <td>{health.llm_model}</td>
                </tr>
                <tr>
                  <th>三大只读端口</th>
                  <td>
                    {Object.entries(health.ports)
                      .map(([k, v]) => `${k}：${v ? "已挂载" : "待挂载"}`)
                      .join(" ｜ ")}
                  </td>
                </tr>
              </tbody>
            </table>
            <h4 style={{ margin: "12px 0 8px", fontSize: 13 }}>最近交接流水</h4>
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
            placeholder="输入候选人编号或岗位标识"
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
              <pre className="code-block">{JSON.stringify(traceData, null, 2)}</pre>
            )}
          </>
        )}
      </NativeDialog>
    </div>
  );
}
