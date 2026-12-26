// TRACE: M2-FN-01 / M2-FN-04 / M2-IMPL-01 / M2-IMPL-04 -> docs/modules/M2-ingestion-redaction/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

interface ParsedEnvItem {
  candidate_id: string;
  job_slug: string;
  source_filename: string;
  parse_status: string;
  quarantine_reason: string;
  tampering_signals: Array<{ signal_type: string; page: number | null; detail: string }>;
  identity_vault: { raw_name: string; raw_email: string; email_verified: boolean; verification_reason: string };
  blind_eval_view: { redacted_text: string; time_spans: string[]; repo_urls: string[] };
}

export function M2StudioPanel() {
  const [items, setItems] = useState<ParsedEnvItem[]>([]);
  const [jobSlug, setJobSlug] = useState("ai-agent-engineer");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  async function refresh() {
    const r = await fetch("/api/m2/envelopes");
    if (r.ok) {
      const d = await r.json();
      setItems(d.envelopes || []);
    }
  }

  useEffect(() => {
    refresh().catch(() => {});
  }, []);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setErr("");
    setMsg("");
    const fd = new FormData();
    fd.append("job_slug", jobSlug);
    fd.append("file", file);
    const r = await fetch("/api/m2/import", { method: "POST", body: fd });
    const body = await r.json().catch(() => ({}));
    if (!r.ok) {
      setErr(body.detail || `上传失败（HTTP ${r.status}）`);
      return;
    }
    setMsg(`已处理 ${body.total_files} 份：通过 ${body.accepted_count}，去重 ${body.deduplicated_count}，隔离 ${body.quarantined_count}`);
    await refresh();
  }

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>M2 简历收集与隐私脱敏</span>
        <a className="btn-secondary" href={`/apply/${jobSlug}`} style={{ textDecoration: "none" }}>
          打开公开投递页
        </a>
      </h2>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="cell-card" style={{ marginBottom: 10, color: "var(--ok)" }}>{msg}</div>}
      <div className="search-row">
        <input className="text-input" value={jobSlug} onChange={(e) => setJobSlug(e.target.value)} placeholder="目标岗位标识" />
        <label className="btn-primary" style={{ display: "inline-flex", alignItems: "center" }}>
          导入简历 / ZIP
          <input type="file" accept=".pdf,.docx,.md,.txt,.html,.zip" hidden onChange={handleUpload} />
        </label>
      </div>
      {items.length > 0 && (
        <div className="cell-card">
          <h4 className="cell-title">已入库脱敏档案（{items.length}）</h4>
          {items.slice(0, 6).map((it) => (
            <div key={it.candidate_id} className="step-row">
              <div className="step-head">
                <span>{it.source_filename}（{it.candidate_id}）</span>
                <span className={`status-tag ${it.parse_status === "OK" ? "pass" : "blocked"}`}>{it.parse_status}</span>
              </div>
              <div className="step-detail">
                回邮核验：{it.identity_vault.email_verified ? "已命中原文" : "未命中/待核对"} ｜ 隐藏作弊信号：{it.tampering_signals.length} 条 ｜ 公开仓：{it.blind_eval_view.repo_urls.length} 个
              </div>
            </div>
          ))}
        </div>
      )}
      <ModuleDemoBar moduleId="M2" apiBase="/api/m2" />
    </section>
  );
}
