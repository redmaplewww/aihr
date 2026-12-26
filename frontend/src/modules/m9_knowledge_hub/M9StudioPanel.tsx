// TRACE: M9-FN-01 / M9-FN-02 / M9-FN-03 / M9-FN-04 / M9-DEMO-01..03 -> docs/modules/M9-knowledge-hub/functional.md
import { useEffect, useState } from "react";
import { DonutChart } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

interface KbDoc {
  doc_id: string;
  asset_type: string;
  title: string;
  content_text: string;
  tags: string[];
  source_ref: string;
  version: number;
}

const ASSET_LABELS: Record<string, string> = {
  CANDIDATE_RESUME: "脱敏简历",
  PROJECT_SLICE: "项目切片",
  GOLD_BENCHMARK_RESUME: "优质标杆",
  TECH_STACK_GRAPH: "技术栈节点",
  TEMPLATE_AND_OSS_FINGERPRINT: "开源指纹",
  FREEFORM_INTEL: "自由情报",
};

export function M9StudioPanel() {
  const [docs, setDocs] = useState<KbDoc[]>([]);
  const [fps, setFps] = useState<Array<{ fp_id: string; repo_name: string; upstream_repo_url: string }>>([]);
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<Array<{ doc_id: string; title: string; score: number; upstream_repo_url: string; excerpt: string }>>([]);

  useEffect(() => {
    Promise.all([
      fetch("/api/m9/documents").then((r) => r.json()),
      fetch("/api/m9/oss-fingerprints").then((r) => r.json()),
    ])
      .then(([d, f]) => {
        setDocs(d.documents || []);
        setFps(f.fingerprints || []);
      })
      .catch(() => {});
  }, []);

  async function runQuery() {
    if (!query.trim()) return;
    const r = await fetch("/api/m9/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query_text: query.trim(), top_k: 5 }),
    });
    if (r.ok) {
      const body = await r.json();
      setHits(body.hits || []);
    }
  }

  const countByType: Record<string, number> = {};
  for (const d of docs) countByType[d.asset_type] = (countByType[d.asset_type] || 0) + 1;
  const maxHitScore = Math.max(0.01, ...hits.map((h) => h.score));

  return (
    <div>
      <div className="split-2" style={{ marginBottom: 16 }}>
        <section className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title"><span>知识资产结构分布</span></h3>
          <DonutChart
            centerValue={docs.length}
            centerLabel="份资产"
            segments={Object.entries(ASSET_LABELS).map(([k, label]) => ({
              label,
              value: countByType[k] || 0,
            }))}
          />
        </section>

        <section className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">
            <span>热门开源骨架指纹（{fps.length}）</span>
          </h3>
          <div style={{ display: "grid", gap: 8 }}>
            {fps.map((fp) => (
              <div key={fp.fp_id} className="step-row">
                <div className="step-head">
                  <span>{fp.repo_name}</span>
                  <span className="status-tag warn">Diff 参照源</span>
                </div>
                <div className="step-detail">{fp.upstream_repo_url}</div>
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="panel">
        <h3 className="cell-title"><span>混合召回检索（仅返回候选 Top-K 供 LLM 裁定）</span></h3>
        <div className="search-row">
          <input
            className="text-input"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="检索相似项目、开源模板或优质标杆（如 MetaGPT / SQLite）"
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.nativeEvent.isComposing) runQuery();
            }}
          />
          <button type="button" className="btn-primary" onClick={runQuery}>检索</button>
        </div>
        {hits.length > 0 && (
          <div style={{ marginBottom: 14, display: "grid", gap: 8 }}>
            {hits.map((h) => (
              <div key={h.doc_id} className="step-row">
                <div className="step-head">
                  <span>{h.title}</span>
                  <span className="status-tag pass">相关度 {h.score}</span>
                </div>
                <div className="bar-track" style={{ margin: "6px 0" }}>
                  <div className="bar-fill ok" style={{ width: `${Math.min(100, (h.score / maxHitScore) * 100)}%` }} />
                </div>
                <div className="step-detail">{h.excerpt}{h.upstream_repo_url ? ` ｜ ${h.upstream_repo_url}` : ""}</div>
              </div>
            ))}
          </div>
        )}

        <div className="table-wrapper" tabIndex={0} role="region" aria-label="知识库资产列表">
          <table className="data-table">
            <thead><tr><th>标题</th><th>分类</th><th>摘要</th></tr></thead>
            <tbody>
              {docs.map((d) => (
                <tr key={d.doc_id}>
                  <th>{d.title}</th>
                  <td><span className="status-tag warn">{ASSET_LABELS[d.asset_type] || d.asset_type}</span></td>
                  <td className="muted">{d.content_text.slice(0, 110)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <ModuleDemoDrawer moduleId="M9" apiBase="/api/m9" />
      </section>
    </div>
  );
}
