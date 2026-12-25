// TRACE: M0-FN-02 / M0-FN-04 / M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md

import type {
  DemoCatalogItem,
  DemoRunResult,
  HandoffEventRecord,
  HealthInfo,
  SubjectHandoffs,
  TopologySnapshot,
} from "./types";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, init);
  if (!resp.ok) {
    const errText = await resp.text();
    throw new Error(`请求失败（HTTP ${resp.status}）：${errText}`);
  }
  return (await resp.json()) as T;
}

export function getTopology(): Promise<TopologySnapshot> {
  return fetchJson<TopologySnapshot>("/api/m0/topology");
}

export function getHealth(): Promise<HealthInfo> {
  return fetchJson<HealthInfo>("/api/m0/health");
}

export function getDemos(): Promise<{ module_id: string; demos: DemoCatalogItem[] }> {
  return fetchJson<{ module_id: string; demos: DemoCatalogItem[] }>("/api/m0/demos");
}

export function runM0Demo(scenarioId: string): Promise<DemoRunResult> {
  return fetchJson<DemoRunResult>(`/api/m0/demo/${encodeURIComponent(scenarioId)}`, {
    method: "POST",
  });
}

export function getRecentEvents(limit = 30): Promise<{ events: HandoffEventRecord[] }> {
  return fetchJson<{ events: HandoffEventRecord[] }>(`/api/m0/events?limit=${limit}`);
}

export function getSubjectHandoffs(subjectId: string): Promise<SubjectHandoffs> {
  return fetchJson<SubjectHandoffs>(`/api/m0/handoffs/${encodeURIComponent(subjectId)}`);
}
