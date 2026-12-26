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
        <span>M7 免摄像头七层 AI 追问面试</span>
        <span className="status-tag mounted">无 25s 快问 · 三位一体防作弊护栏</span>
      </h2>
      <div className="cell-card">
        <h4 className="cell-title">D1..D7 七层四维立体深挖结构</h4>
        {layers.map((l) => (
          <div key={l.layer_id} className="step-row">
            <div className="step-head">
              <span>{l.title}</span>
              <span className="status-tag pass">{l.layer_id}</span>
            </div>
            <div className="step-detail">{l.goal}</div>
          </div>
        ))}
      </div>
      <ModuleDemoBar moduleId="M7" apiBase="/api/m7" />
    </section>
  );
}
