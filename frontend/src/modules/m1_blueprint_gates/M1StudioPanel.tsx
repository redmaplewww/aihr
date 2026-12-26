// TRACE: M1-FN-01 / M1-FN-02 / M1-FN-03 / M1-DEMO-01..03 -> docs/modules/M1-blueprint-gates/functional.md
import { useEffect, useState } from "react";
import { DonutChart } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

interface BlueprintItem {
  slug: string;
  title: string;
  department: string;
  summary: string;
  version: number;
  outbound_mode: string;
  exam_duration_minutes: number;
  rubric_dimensions: Array<{ dim_id: string; title: string; weight: number }>;
  hard_requirements: string[];
}

export function M1StudioPanel() {
  const [items, setItems] = useState<BlueprintItem[]>([]);
  const [rules, setRules] = useState<Array<{ rule_id: string; title: string; description: string }>>([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    Promise.all([
      fetch("/api/m1/blueprints").then((r) => r.json()),
      fetch("/api/m1/hard-gates").then((r) => r.json()),
    ])
      .then(([bpRes, gateRes]) => {
        setItems(bpRes.blueprints || []);
        setRules(gateRes.rules || []);
      })
      .catch((e: unknown) => setErr(e instanceof Error ? e.message : "读取岗位标准失败"));
  }, []);

  const bp = items[0];

  return (
    <div>
      {err && <div className="error-banner">{err}</div>}
      {bp && (
        <div className="split-2" style={{ marginBottom: 16 }}>
          <section className="panel" style={{ marginBottom: 0 }}>
            <h3 className="cell-title">
              <span>{bp.title} · 权重占比</span>
              <span className="status-tag pass">v{bp.version} · 笔试 {bp.exam_duration_minutes} 分钟</span>
            </h3>
            <p className="muted" style={{ margin: "0 0 12px" }}>{bp.summary}</p>
            <DonutChart
              segments={bp.rubric_dimensions.map((d) => ({
                label: d.title,
                value: Math.round(d.weight * 100),
              }))}
              centerValue="6维"
              centerLabel="封顶25%"
            />
          </section>

          <section className="panel" style={{ marginBottom: 0 }}>
            <h3 className="cell-title">
              <span>单维度上限护栏校验</span>
              <span className="status-tag info">单项 ≤ 25%</span>
            </h3>
            <div style={{ display: "grid", gap: 10 }}>
              {bp.rubric_dimensions.map((d) => (
                <div key={d.dim_id} style={{ display: "grid", gridTemplateColumns: "140px 1fr 48px", alignItems: "center", gap: 10, fontSize: 13 }}>
                  <span style={{ fontWeight: 600, color: "var(--text-muted)" }}>{d.title}</span>
                  <div className="bar-track">
                    <div className={`bar-fill ${d.weight <= 0.25 ? "ok" : "danger"}`} style={{ width: `${Math.min(100, d.weight * 400)}%` }} />
                  </div>
                  <span style={{ textAlign: "right", fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>
                    {(d.weight * 100).toFixed(0)}%
                  </span>
                </div>
              ))}
            </div>
            <div className="chip-row" style={{ marginTop: 14 }}>
              <span className="chip">外发模式：{bp.outbound_mode}</span>
              <span className="chip">硬门槛规则：{rules.length} 条</span>
            </div>
          </section>
        </div>
      )}

      <section className="panel">
        <h3 className="panel-heading"><span>硬性淘汰红线（{rules.length}）</span></h3>
        <div className="split-2">
          {rules.map((r) => (
            <div key={r.rule_id} className="step-row">
              <div className="step-head">
                <span>{r.title}</span>
                <span className="status-tag blocked">{r.rule_id}</span>
              </div>
              <div className="step-detail">{r.description}</div>
            </div>
          ))}
        </div>
        <ModuleDemoDrawer moduleId="M1" apiBase="/api/m1" />
      </section>
    </div>
  );
}
