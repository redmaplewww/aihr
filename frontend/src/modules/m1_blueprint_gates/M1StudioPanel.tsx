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
  exam_cartridge_id: string;
  exam_duration_minutes: number;
  interview_playbook_id: string;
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
        <span>M1 岗位要求与淘汰红线</span>
        <span className="status-tag mounted">已接入</span>
      </h2>
      {err && <div className="error-banner">{err}</div>}
      {items.map((bp) => (
        <div key={bp.slug} className="cell-card" style={{ marginBottom: 12 }}>
          <div className="step-head" style={{ marginBottom: 8 }}>
            <span>
              {bp.title}（{bp.slug} · v{bp.version}）
            </span>
            <span className="status-tag pass">
              笔试 {bp.exam_duration_minutes} 分钟 · {bp.outbound_mode === "APPROVAL_GATE" ? "人工批复发信" : "自动发信"}
            </span>
          </div>
          <p className="muted" style={{ margin: "0 0 10px" }}>{bp.summary}</p>
          <table className="kv-table">
            <tbody>
              {bp.rubric_dimensions.map((d) => (
                <tr key={d.dim_id}>
                  <th>{d.title}</th>
                  <td>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                      <div style={{ width: 180, height: 8, background: "var(--border)", borderRadius: 99, overflow: "hidden" }}>
                        <div style={{ width: `${Math.min(100, d.weight * 400)}%`, height: "100%", background: "var(--accent)" }} />
                      </div>
                      <span>{(d.weight * 100).toFixed(0)}%（上限 ≤25%）</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
      <div className="cell-card">
        <h4 className="cell-title">确定性硬淘汰门禁（仅客观事实）</h4>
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
      <ModuleDemoBar moduleId="M1" apiBase="/api/m1" />
    </section>
  );
}
