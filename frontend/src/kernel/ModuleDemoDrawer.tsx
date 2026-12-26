// TRACE: M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md
import { useEffect, useState } from "react";
import { StepPlayer } from "./StepPlayer";
import type { DemoCatalogItem, DemoRunResult } from "./types";

interface ModuleDemoDrawerProps {
  moduleId: string;
  apiBase: string;
}

export function ModuleDemoDrawer({ moduleId, apiBase }: ModuleDemoDrawerProps) {
  const [demos, setDemos] = useState<DemoCatalogItem[]>([]);
  const [activeId, setActiveId] = useState("");
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<DemoRunResult | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    fetch(`${apiBase}/demos`)
      .then((r) => r.json())
      .then((d) => setDemos(d.demos || []))
      .catch(() => {});
  }, [apiBase]);

  async function runScenario(scenarioId: string) {
    setActiveId(scenarioId);
    setRunning(true);
    setErr("");
    try {
      const r = await fetch(`${apiBase}/demos/${encodeURIComponent(scenarioId)}`, { method: "POST" });
      if (!r.ok) {
        const body = await r.json().catch(() => ({}));
        throw new Error(body.detail || `HTTP ${r.status}`);
      }
      setResult(await r.json());
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "演示运行失败");
    } finally {
      setRunning(false);
    }
  }

  return (
    <details className="demo-drawer">
      <summary>展开流程演练沙盘（开发自检 · {demos.length} 个剧本）</summary>
      <div className="demo-drawer-body">
        {err && <div className="error-banner">{err}</div>}
        <StepPlayer
          title={`${moduleId} 交接演练`}
          demos={demos}
          activeScenarioId={activeId}
          running={running}
          result={result}
          onRunScenario={runScenario}
        />
      </div>
    </details>
  );
}
