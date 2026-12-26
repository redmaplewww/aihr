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
        <span>简历收集与隐私脱敏</span>
        <a className="btn-secondary btn-sm" href={`/apply/${jobSlug}`}>
          打开投递页
        </a>
      </h2>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="ok-banner">{msg}</div>}
      <div className="search-row">
        <input className="text-input" value={jobSlug} onChange={(e) => setJobSlug(e.target.value)} placeholder="目标岗位标识" />
        <label className="btn-primary">
          导入简历 / ZIP
          <input type="file" accept=".pdf,.docx,.md,.txt,.html,.zip" hidden onChange={handleUpload} />
        </label>
      </div>
      {items.length > 0 && (
        <div className="table-wrapper" tabIndex={0} role="region" aria-label="脱敏简历列表">
          <table className="data-table">
            <thead>
              <tr>
                <th>文件</th>
                <th>候选人</th>
                <th>状态</th>
                <th>邮箱核验</th>
                <th>隐藏异常</th>
                <th>公开仓库</th>
              </tr>
            </thead>
            <tbody>
              {items.map((it) => (
                <tr key={it.candidate_id}>
                  <th>{it.source_filename}</th>
                  <td>{it.identity_vault.raw_name || it.candidate_id}</td>
                  <td>
                    <span className={`status-tag ${it.parse_status === "OK" ? "pass" : "blocked"}`}>
                      {it.parse_status === "OK" ? "已脱敏" : "已隔离"}
                    </span>
                  </td>
                  <td>{it.identity_vault.email_verified ? "已命中" : "待核对"}</td>
                  <td>{it.tampering_signals.length}</td>
                  <td>{it.blind_eval_view.repo_urls.length}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <ModuleDemoBar moduleId="M2" apiBase="/api/m2" />
    </section>
  );
}
