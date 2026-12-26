// TRACE: M1-FN-01 / M1-FN-02 / M1-FN-03 / M1-DEMO-01..03 -> docs/modules/M1-blueprint-gates/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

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

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>岗位要求与淘汰红线</span>
      </h2>
      {err && <div className="error-banner">{err}</div>}
      <div className="split-2">
        <div>
          {items.map((bp) => (
            <div key={bp.slug} className="cell-card" style={{ marginBottom: 12 }}>
              <div className="step-head" style={{ marginBottom: 8 }}>
                <span>{bp.title}</span>
                <span className="status-tag pass">
                  v{bp.version} · 笔试 {bp.exam_duration_minutes} 分钟
                </span>
              </div>
              <p className="muted" style={{ margin: "0 0 12px" }}>{bp.summary}</p>
              {bp.rubric_dimensions.map((d) => (
                <div key={d.dim_id} style={{ display: "grid", gridTemplateColumns: "140px 1fr 48px", alignItems: "center", gap: 10, padding: "5px 0", fontSize: 13 }}>
                  <span style={{ fontWeight: 600, color: "var(--text-muted)" }}>{d.title}</span>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${Math.min(100, d.weight * 400)}%` }} />
                  </div>
                  <span style={{ textAlign: "right", fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>
                    {(d.weight * 100).toFixed(0)}%
                  </span>
                </div>
              ))}
            </div>
          ))}
        </div>
        <div className="cell-card">
          <h4 className="cell-title">硬性淘汰条件</h4>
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
      </div>
      <ModuleDemoBar moduleId="M1" apiBase="/api/m1" />
    </section>
  );
}
