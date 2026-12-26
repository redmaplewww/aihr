// TRACE: M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md

import { useEffect, useRef, useState } from "react";
import { NativeDialog } from "./NativeDialog";
import type { HandoffEdge, ModuleDescriptor, TopologySnapshot } from "./types";

interface TopologyBarProps {
  topology: TopologySnapshot;
  selectedModuleId: string;
  onSelectModule: (moduleId: string) => void;
}

export function TopologyBar({ topology, selectedModuleId, onSelectModule }: TopologyBarProps) {
  const [activeEdge, setActiveEdge] = useState<HandoffEdge | null>(null);
  const railRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const activeBtn = railRef.current?.querySelector<HTMLButtonElement>('[aria-selected="true"]');
    activeBtn?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [selectedModuleId]);

  return (
    <section className="panel pipeline-panel" aria-label="流程模块导航">
      <div
        ref={railRef}
        className="pipeline-rail"
        role="tablist"
        aria-label="选择模块"
      >
        {topology.modules.map((mod: ModuleDescriptor) => {
          const isSelected = mod.module_id === selectedModuleId;
          return (
            <button
              key={mod.module_id}
              type="button"
              role="tab"
              aria-selected={isSelected}
              className="rail-tab"
              onClick={() => onSelectModule(mod.module_id)}
            >
              <span className="rail-tab-code">{mod.module_id}</span>
              <span>{mod.title}</span>
            </button>
          );
        })}
      </div>

      <details className="edge-disclosure">
        <summary>
          交接连线图谱（{topology.edges.length} 条）
        </summary>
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
      </details>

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
