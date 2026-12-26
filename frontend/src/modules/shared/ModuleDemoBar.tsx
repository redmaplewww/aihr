// TRACE: M0-FN-05 / M1..M10-DEMO -> docs/modules/M0-kernel-studio/functional.md
import { useEffect, useState } from "react";
import { StepPlayer } from "../../kernel/StepPlayer";
import type { DemoCatalogItem, DemoRunResult } from "../../kernel/types";

interface Props {
  moduleId: string;
  apiBase: string;
}

export function ModuleDemoBar({ moduleId, apiBase }: Props) {
  const [demos, setDemos] = useState<DemoCatalogItem[]>([]);
  const [activeId, setActiveId] = useState("");
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<DemoRunResult | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    setResult(null);
    setActiveId("");
    setErr("");
    fetch(`${apiBase}/demos`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`加载演示列表失败（${r.status}）`))))
      .then((d: { demos: DemoCatalogItem[] }) => setDemos(d.demos || []))
      .catch((e: unknown) => setErr(e instanceof Error ? e.message : "加载演示列表失败"));
  }, [apiBase, moduleId]);

  async function runScenario(scenarioId: string) {
    setActiveId(scenarioId);
    setRunning(true);
    setErr("");
    try {
      const r = await fetch(`${apiBase}/demos/${encodeURIComponent(scenarioId)}`, { method: "POST" });
      if (!r.ok) {
        const body = await r.json().catch(() => ({}));
        throw new Error(body.detail || `演练失败（HTTP ${r.status}）`);
      }
      setResult((await r.json()) as DemoRunResult);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "演练运行失败");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div style={{ marginTop: 16 }}>
      {err && <div className="error-banner">{err}</div>}
      <StepPlayer
        title={`${moduleId} 演练案例`}
        demos={demos}
        activeScenarioId={activeId}
        running={running}
        result={result}
        onRunScenario={runScenario}
      />
    </div>
  );
}
