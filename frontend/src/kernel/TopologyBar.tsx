// TRACE: M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md

import { useState } from "react";
import { NativeDialog } from "./NativeDialog";
import type { HandoffEdge, TopologySnapshot } from "./types";

interface TopologyBarProps {
  topology: TopologySnapshot;
  selectedModuleId: string;
  onSelectModule: (moduleId: string) => void;
}

export function TopologyBar({ topology, selectedModuleId, onSelectModule }: TopologyBarProps) {
  const [activeEdge, setActiveEdge] = useState<HandoffEdge | null>(null);

  return (
    <section className="panel" aria-label="跨模块交接连线图谱">
      <div className="panel-heading">
        <span>跨模块交接连线图谱（{topology.edges.length} 条）</span>
      </div>
      <div className="edges-strip" aria-label="跨模块交接连线">
        {topology.edges.map((edge) => {
          const hit = edge.from_module === selectedModuleId || edge.to_module === selectedModuleId;
          return (
            <button
              key={edge.edge_id}
              type="button"
              className="edge-pill"
              style={hit ? { borderColor: "#2563eb", color: "#1d4ed8", background: "#eff6ff" } : undefined}
              onClick={() => setActiveEdge(edge)}
            >
              {edge.from_module} → {edge.to_module}：{edge.carrier}
            </button>
          );
        })}
      </div>

      <NativeDialog
        open={activeEdge !== null}
        title={activeEdge ? `交接说明：${activeEdge.from_module} → ${activeEdge.to_module}` : "交接说明"}
        onClose={() => setActiveEdge(null)}
      >
        {activeEdge && (
          <>
            <table className="kv-table">
              <tbody>
                <tr><th>产生模块</th><td>{activeEdge.from_module}</td></tr>
                <tr><th>接收模块</th><td>{activeEdge.to_module}</td></tr>
                <tr><th>传递载体</th><td>{activeEdge.carrier}</td></tr>
                <tr><th>交接方式</th><td>{activeEdge.channel_type}</td></tr>
                <tr><th>放行条件</th><td>{activeEdge.precondition}</td></tr>
                <tr><th>业务说明</th><td>{activeEdge.summary}</td></tr>
              </tbody>
            </table>
            <div style={{ display: "flex", gap: 8 }}>
              <button type="button" className="btn-secondary btn-sm" onClick={() => { onSelectModule(activeEdge.from_module); setActiveEdge(null); }}>
                打开 {activeEdge.from_module}
              </button>
              <button type="button" className="btn-primary btn-sm" onClick={() => { onSelectModule(activeEdge.to_module); setActiveEdge(null); }}>
                打开 {activeEdge.to_module}
              </button>
            </div>
          </>
        )}
      </NativeDialog>
    </section>
  );
}
