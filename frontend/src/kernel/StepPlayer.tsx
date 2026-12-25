// TRACE: M0-FN-01 / M0-FN-04 / M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md

import type { DemoCatalogItem, DemoRunResult } from "./types";

interface StepPlayerProps {
  demos: DemoCatalogItem[];
  activeScenarioId: string;
  running: boolean;
  result: DemoRunResult | null;
  onRunScenario: (scenarioId: string) => void;
}

const STEP_STATUS_LABEL: Record<string, string> = {
  PASS: "通过",
  WARN: "注意",
  BLOCKED: "拦截",
  INFO: "记录",
};

export function StepPlayer({ demos, activeScenarioId, running, result, onRunScenario }: StepPlayerProps) {
  return (
    <section className="panel" aria-label="四格流程演示框">
      <h2 className="panel-heading">M0 系统底座演示（四格流程透视）</h2>
      <div className="four-grid">
        <div className="cell-card grid-samples">
          <h3 className="cell-title">1. 选测试案例</h3>
          <div className="demo-list">
            {demos.map((demo) => (
              <button
                key={demo.scenario_id}
                type="button"
                className={`demo-item ${activeScenarioId === demo.scenario_id ? "active" : ""}`}
                disabled={running}
                onClick={() => onRunScenario(demo.scenario_id)}
              >
                <div className="demo-item-title">
                  {demo.scenario_id} · {demo.title}
                </div>
                <div className="demo-item-summary">{demo.summary}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="cell-card grid-upstream">
          <h3 className="cell-title">2. 上一关传入数据</h3>
          {result ? (
            result.upstream_inputs.map((item, idx) => (
              <div key={idx} className="step-row">
                <div className="step-head">
                  <span>{item.label}</span>
                </div>
                <div className="step-detail">{item.detail}</div>
              </div>
            ))
          ) : (
            <div className="muted">{running ? "正在运行演示..." : "请点击左侧任一案例开始演示。"}</div>
          )}
        </div>

        <div className="cell-card">
          <h3 className="cell-title">3. 本模块处理步骤</h3>
          {result ? (
            result.steps.map((step) => (
              <div key={step.seq} className="step-row">
                <div className="step-head">
                  <span>
                    {step.seq}. {step.title}
                  </span>
                  <span className={`status-tag ${step.status.toLowerCase()}`}>
                    {STEP_STATUS_LABEL[step.status] ?? step.status}
                  </span>
                </div>
                <div className="step-detail">{step.detail}</div>
              </div>
            ))
          ) : (
            <div className="muted">运行后逐步展示检查结果与拦截明细。</div>
          )}
        </div>

        <div className="cell-card">
          <h3 className="cell-title">4. 交给下一关的结果与事件</h3>
          {result ? (
            <>
              {result.emitted_events.length > 0 && (
                <div style={{ marginBottom: 10 }}>
                  {result.emitted_events.map((ev) => (
                    <div key={ev.event_id} className="step-row">
                      <div className="step-head">
                        <span>{ev.event_type}</span>
                        <span className="status-tag warn">{ev.dispatch_status}</span>
                      </div>
                      <div className="step-detail">
                        目标：{ev.target_modules.join("、")} ｜ {ev.detail}
                      </div>
                    </div>
                  ))}
                </div>
              )}
              <pre className="code-block">
                {JSON.stringify(result.output_envelope ?? {}, null, 2)}
              </pre>
            </>
          ) : (
            <div className="muted">运行后展示封存的交接数据与触发事件。</div>
          )}
        </div>
      </div>
    </section>
  );
}
