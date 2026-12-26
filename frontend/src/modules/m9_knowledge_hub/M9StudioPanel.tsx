// TRACE: M9-FN-01 / M9-FN-02 / M9-FN-03 / M9-FN-04 / M9-DEMO-01..03 -> docs/modules/M9-knowledge-hub/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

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

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>招聘全景知识库</span>
        <span className="status-tag info">资产 {docs.length} 份 · 指纹 {fps.length} 条</span>
      </h2>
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
        <div className="cell-card" style={{ marginBottom: 14 }}>
          <h4 className="cell-title">命中结果（{hits.length}）</h4>
          {hits.map((h) => (
            <div key={h.doc_id} className="step-row">
              <div className="step-head">
                <span>{h.title}</span>
                <span className="status-tag pass">{h.score}</span>
              </div>
              <div className="step-detail">{h.excerpt}{h.upstream_repo_url ? ` ｜ ${h.upstream_repo_url}` : ""}</div>
            </div>
          ))}
        </div>
      )}
      <div className="table-wrapper" tabIndex={0} role="region" aria-label="知识库资产列表">
        <table className="data-table">
          <thead>
            <tr>
              <th>标题</th>
              <th>分类</th>
              <th>摘要</th>
            </tr>
          </thead>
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
      <ModuleDemoBar moduleId="M9" apiBase="/api/m9" />
    </section>
  );
}
