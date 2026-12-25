// TRACE: M0-FN-01 / M0-FN-02 / M0-FN-03 / M0-FN-04 / M0-FN-05 / M0-DEMO-01 / M0-DEMO-02 / M0-DEMO-03 / M0-DEMO-04 -> docs/modules/M0-kernel-studio/functional.md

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

export default function App() {
  const [topology, setTopology] = useState<TopologySnapshot | null>(null);
  const [demos, setDemos] = useState<DemoCatalogItem[]>([]);
  const [selectedModuleId, setSelectedModuleId] = useState("M0");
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

  const selectedModule = topology?.modules.find((m) => m.module_id === selectedModuleId) ?? null;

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

      {selectedModuleId === "M0" ? (
        <StepPlayer
          demos={demos}
          activeScenarioId={activeScenarioId}
          running={running}
          result={demoResult}
          onRunScenario={handleRunScenario}
        />
      ) : (
        selectedModule && (
          <section className="panel">
            <h2 className="panel-heading">
              <span>
                {selectedModule.module_id} {selectedModule.title}
              </span>
              <span className="status-tag pending">待开发接入</span>
            </h2>
            <p className="muted" style={{ marginTop: 0 }}>
              {selectedModule.short_summary}
            </p>
            <table className="kv-table">
              <tbody>
                <tr>
                  <th>前置依赖模块</th>
                  <td>{selectedModule.depends_on_modules.join("、") || "无"}</td>
                </tr>
                <tr>
                  <th>上游传入档案</th>
                  <td>{selectedModule.upstream_envelopes.join("、") || "无"}</td>
                </tr>
                <tr>
                  <th>本关产出档案</th>
                  <td>{selectedModule.produced_envelope || "—"}</td>
                </tr>
                <tr>
                  <th>功能文档位置</th>
                  <td>{selectedModule.doc_path}</td>
                </tr>
              </tbody>
            </table>
            <div className="muted">
              当前该模块尚未接入运行代码，若有上游事件发往此处，系统会自动标记为“待下游模块消费”并平稳停靠。
            </div>
          </section>
        )
      )}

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
