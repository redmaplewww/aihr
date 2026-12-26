// TRACE: M7-FN-01..04 / M7-DEMO-01..03 -> docs/modules/M7-redblue-interview/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

export function M7StudioPanel() {
  const [layers, setLayers] = useState<Array<{ layer_id: string; title: string; goal: string }>>([]);

  useEffect(() => {
    fetch("/api/m7/playbooks")
      .then((r) => r.json())
      .then((d) => setLayers(d.playbooks?.[0]?.layers || []))
      .catch(() => {});
  }, []);

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>免摄像头七层 AI 追问面试</span>
      </h2>
      <div className="cell-card">
        <h4 className="cell-title">追问层级</h4>
        {layers.map((l) => (
          <div key={l.layer_id} className="step-row">
            <div className="step-head">
              <span>{l.title}</span>
              <span className="status-tag info">{l.layer_id}</span>
            </div>
            <div className="step-detail">{l.goal}</div>
          </div>
        ))}
      </div>
      <ModuleDemoBar moduleId="M7" apiBase="/api/m7" />
    </section>
  );
}
