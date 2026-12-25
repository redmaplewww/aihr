// TRACE: M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md

import { useState } from "react";
import { NativeDialog } from "./NativeDialog";
import type { HandoffEdge, ModuleDescriptor, TopologySnapshot } from "./types";

interface TopologyBarProps {
  topology: TopologySnapshot;
  selectedModuleId: string;
  onSelectModule: (moduleId: string) => void;
}

export function TopologyBar({ topology, selectedModuleId, onSelectModule }: TopologyBarProps) {
  const [activeEdge, setActiveEdge] = useState<HandoffEdge | null>(null);

  return (
    <section className="panel" aria-label="十一模块流程衔接图">
      <div className="panel-heading">
        <span>十一模块流程衔接图（已上线 {topology.mounted_count} / {topology.module_count}）</span>
      </div>

      <div className="topology-grid" role="tablist" aria-label="选择模块">
        {topology.modules.map((mod: ModuleDescriptor) => {
          const isSelected = mod.module_id === selectedModuleId;
          return (
            <button
              key={mod.module_id}
              type="button"
              role="tab"
              aria-selected={isSelected}
              className={`module-node ${isSelected ? "selected" : ""}`}
              onClick={() => onSelectModule(mod.module_id)}
            >
              <div className="module-node-top">
                <span className="module-id">{mod.module_id}</span>
                <span className={`status-tag ${mod.mounted ? "mounted" : "pending"}`}>
                  {mod.mounted ? "已上线" : "待开发"}
                </span>
              </div>
              <span className="module-title">{mod.title}</span>
            </button>
          );
        })}
      </div>

      <div className="edges-strip" aria-label="跨模块交接连线">
        {topology.edges.map((edge) => (
          <button
            key={edge.edge_id}
            type="button"
            className="edge-pill"
            onClick={() => setActiveEdge(edge)}
          >
            {edge.from_module} → {edge.to_module}：{edge.carrier}
          </button>
        ))}
      </div>

      <NativeDialog
        open={activeEdge !== null}
        title={activeEdge ? `交接说明：${activeEdge.from_module} → ${activeEdge.to_module}` : "交接说明"}
        onClose={() => setActiveEdge(null)}
      >
        {activeEdge && (
          <table className="kv-table">
            <tbody>
              <tr>
                <th>产生模块</th>
                <td>{activeEdge.from_module}</td>
              </tr>
              <tr>
                <th>接收模块</th>
                <td>{activeEdge.to_module}</td>
              </tr>
              <tr>
                <th>传递载体</th>
                <td>{activeEdge.carrier}</td>
              </tr>
              <tr>
                <th>交接方式</th>
                <td>{activeEdge.channel_type}</td>
              </tr>
              <tr>
                <th>放行条件</th>
                <td>{activeEdge.precondition}</td>
              </tr>
              <tr>
                <th>业务说明</th>
                <td>{activeEdge.summary}</td>
              </tr>
            </tbody>
          </table>
        )}
      </NativeDialog>
    </section>
  );
}
