// TRACE: M2-FN-01 / M2-FN-04 / M2-IMPL-01 / M2-IMPL-04 -> docs/modules/M2-ingestion-redaction/functional.md
import { useEffect, useState } from "react";
import { withBase } from "../../kernel/basePath";
import { DonutChart } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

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
  const [selectedId, setSelectedId] = useState("");
  const [jobSlug, setJobSlug] = useState("ai-agent-engineer");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  async function refresh() {
    const r = await fetch("/api/m2/envelopes");
    if (r.ok) {
      const d = await r.json();
      const list: ParsedEnvItem[] = d.envelopes || [];
      setItems(list);
      if (!selectedId && list.length > 0) setSelectedId(list[0].candidate_id);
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

  const okCount = items.filter((i) => i.parse_status === "OK" && i.tampering_signals.length === 0).length;
  const tamperCount = items.filter((i) => i.tampering_signals.length > 0).length;
  const qCount = items.filter((i) => i.parse_status !== "OK").length;
  const active = items.find((i) => i.candidate_id === selectedId) ?? items[0] ?? null;

  return (
    <div>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="ok-banner">{msg}</div>}

      <div className="split-2" style={{ marginBottom: 16 }}>
        <section className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">
            <span>解析与风险拦截分布</span>
            <a className="btn-secondary btn-sm" href={withBase(`/apply/${jobSlug}`)}>打开公开投递页</a>
          </h3>
          <DonutChart
            centerValue={items.length}
            centerLabel="份简历"
            segments={[
              { label: "正常脱敏通过", value: okCount, color: "#059669" },
              { label: "隐藏白字异常", value: tamperCount, color: "#d97706" },
              { label: "损坏乱码隔离", value: qCount, color: "#dc2626" },
            ]}
          />
        </section>

        <section className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title"><span>批量导入与投递通道</span></h3>
          <div className="search-row">
            <input className="text-input" value={jobSlug} onChange={(e) => setJobSlug(e.target.value)} placeholder="目标岗位标识" />
            <label className="btn-primary">
              导入简历 / ZIP
              <input type="file" accept=".pdf,.docx,.md,.txt,.html,.zip" hidden onChange={handleUpload} />
            </label>
          </div>
          <div className="muted" style={{ fontSize: 12.5 }}>
            支持 PDF / DOCX / MD / TXT / HTML 与 ZIP 批量导入；系统会自动拆离实名联系方式（仅供发信与终审）并拦截隐藏白字指令与乱码文件。
          </div>
        </section>
      </div>

      <div className="split-workbench">
        <div className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">已收件简历（{items.length}）</h3>
          {items.map((it) => (
            <div
              key={it.candidate_id}
              className={`step-row selectable ${active?.candidate_id === it.candidate_id ? "selected" : ""}`}
              onClick={() => setSelectedId(it.candidate_id)}
            >
              <div className="step-head">
                <span>{it.identity_vault.raw_name || it.candidate_id}</span>
                <span className={`status-tag ${it.parse_status !== "OK" ? "blocked" : it.tampering_signals.length > 0 ? "warn" : "pass"}`}>
                  {it.parse_status !== "OK" ? "已隔离" : it.tampering_signals.length > 0 ? "异常信号" : "已脱敏"}
                </span>
              </div>
              <div className="step-detail">{it.source_filename}</div>
            </div>
          ))}
        </div>

        <div className="panel" style={{ marginBottom: 0 }}>
          {!active ? (
            <div className="muted">选择左侧简历对比隐私保险箱与盲评视图。</div>
          ) : (
            <>
              <h3 className="cell-title">
                <span>实名保险箱 vs 盲评脱敏视图 · {active.source_filename}</span>
                <span className={`status-tag ${active.identity_vault.email_verified ? "pass" : "warn"}`}>
                  {active.identity_vault.email_verified ? "邮箱已在原文命中" : "邮箱待核对"}
                </span>
              </h3>
              <div className="split-2">
                <div className="cell-card">
                  <h4 className="cell-title">实名隐私库（仅 M5 / M8 可见）</h4>
                  <table className="kv-table">
                    <tbody>
                      <tr><th>姓名</th><td>{active.identity_vault.raw_name || "—"}</td></tr>
                      <tr><th>邮箱</th><td>{active.identity_vault.raw_email || "—"}</td></tr>
                      <tr><th>核验说明</th><td>{active.identity_vault.verification_reason || active.quarantine_reason || "—"}</td></tr>
                    </tbody>
                  </table>
                  {active.tampering_signals.length > 0 && (
                    <div className="red-pen-box">
                      {active.tampering_signals.map((s, i) => (
                        <div key={i}><strong>{s.signal_type}：</strong>{s.detail}</div>
                      ))}
                    </div>
                  )}
                </div>
                <div className="cell-card">
                  <h4 className="cell-title">盲评正文（流入 M3 / M4 / M9）</h4>
                  <div className="qa-answer" style={{ minHeight: 100 }}>
                    {active.blind_eval_view.redacted_text || active.quarantine_reason || "（无可用正文）"}
                  </div>
                  <div className="chip-row" style={{ marginTop: 10 }}>
                    {active.blind_eval_view.time_spans.map((t, i) => <span key={i} className="chip">时间段：{t}</span>)}
                    {active.blind_eval_view.repo_urls.map((u, i) => <span key={i} className="chip">仓库：{u}</span>)}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      <section className="panel" style={{ marginTop: 16 }}>
        <ModuleDemoDrawer moduleId="M2" apiBase="/api/m2" />
      </section>
    </div>
  );
}
