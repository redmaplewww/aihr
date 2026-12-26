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
  TEMPLATE_AND_OSS_FINGERPRINT: "模板与开源指纹",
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
        <span>M9 招聘全景知识库（零隐私 · 六类资产）</span>
        <span className="status-tag mounted">已沉淀 {docs.length} 份 · 开源指纹 {fps.length} 条</span>
      </h2>
      <div className="search-row">
        <input
          className="text-input"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="输入项目描述或技术栈，测试三层混合召回（如 MetaGPT / FAISS）"
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.nativeEvent.isComposing) runQuery();
          }}
        />
        <button type="button" className="btn-primary" onClick={runQuery}>混合召回</button>
      </div>
      {hits.length > 0 && (
        <div className="cell-card" style={{ marginBottom: 12 }}>
          <h4 className="cell-title">Top-{hits.length} 候选召回（仅供 LLM 语义裁定，绝不机械定罪）</h4>
          {hits.map((h) => (
            <div key={h.doc_id} className="step-row">
              <div className="step-head">
                <span>{h.title}</span>
                <span className="status-tag pass">分值 {h.score}</span>
              </div>
              <div className="step-detail">{h.excerpt}{h.upstream_repo_url ? ` ｜ 上游：${h.upstream_repo_url}` : ""}</div>
            </div>
          ))}
        </div>
      )}
      <div className="cell-card">
        <h4 className="cell-title">已入库资产概览</h4>
        {docs.slice(0, 8).map((d) => (
          <div key={d.doc_id} className="step-row">
            <div className="step-head">
              <span>{d.title}</span>
              <span className="status-tag warn">{ASSET_LABELS[d.asset_type] || d.asset_type}</span>
            </div>
            <div className="step-detail">{d.content_text.slice(0, 140)}</div>
          </div>
        ))}
      </div>
      <ModuleDemoBar moduleId="M9" apiBase="/api/m9" />
    </section>
  );
}
