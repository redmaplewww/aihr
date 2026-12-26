// TRACE: M2-FN-01 / M2-IMPL-01 -> docs/modules/M2-ingestion-redaction/functional.md
import { useEffect, useState } from "react";

interface Props {
  jobSlug: string;
}

export function ApplyPage({ jobSlug }: Props) {
  const [job, setJob] = useState<{ title: string; department: string; summary: string; exam_duration_minutes: number; hard_requirements: string[] } | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState("");
  const [err, setErr] = useState("");

  useEffect(() => {
    fetch(`/api/m2/public/jobs/${encodeURIComponent(jobSlug)}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`岗位暂不可用（HTTP ${r.status}）`))))
      .then(setJob)
      .catch((e: unknown) => setErr(e instanceof Error ? e.message : "加载岗位信息失败"));
  }, [jobSlug]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      setErr("请先选择简历文件（支持 PDF / DOCX / MD / TXT）");
      return;
    }
    setSubmitting(true);
    setErr("");
    setResult("");
    try {
      const fd = new FormData();
      fd.append("name", name);
      fd.append("email", email);
      fd.append("file", file);
      const r = await fetch(`/api/m2/public/jobs/${encodeURIComponent(jobSlug)}/apply`, { method: "POST", body: fd });
      const body = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(body.detail || `投递失败（HTTP ${r.status}）`);
      setResult(`${body.message}（编号：${body.candidate_id}）`);
    } catch (ex: unknown) {
      setErr(ex instanceof Error ? ex.message : "投递失败");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="studio-shell" style={{ maxWidth: 720 }}>
      <header className="studio-topbar">
        <h1 className="studio-brand">{job ? `投递岗位 · ${job.title}` : "职位投递"}</h1>
        <a className="btn-secondary" href="/studio" style={{ textDecoration: "none" }}>返回总台</a>
      </header>
      {err && <div className="error-banner">{err}</div>}
      {job && (
        <section className="panel">
          <p className="muted" style={{ marginTop: 0 }}>{job.department} ｜ 后续实战笔试约 {job.exam_duration_minutes} 分钟</p>
          <p>{job.summary}</p>
          {job.hard_requirements.length > 0 && (
            <ul style={{ paddingLeft: 18, fontSize: 13 }}>
              {job.hard_requirements.map((h) => <li key={h}>{h}</li>)}
            </ul>
          )}
        </section>
      )}
      <form className="panel" onSubmit={handleSubmit}>
        <div style={{ display: "grid", gap: 12 }}>
          <label style={{ fontSize: 13 }}>
            姓名
            <input className="text-input" style={{ width: "100%", marginTop: 4 }} value={name} onChange={(e) => setName(e.target.value)} placeholder="请与简历中姓名保持一致" />
          </label>
          <label style={{ fontSize: 13 }}>
            联系邮箱
            <input className="text-input" style={{ width: "100%", marginTop: 4 }} type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="请与简历中邮箱一致，便于核验发函" />
          </label>
          <label style={{ fontSize: 13 }}>
            简历文件
            <input style={{ display: "block", marginTop: 4 }} type="file" accept=".pdf,.docx,.md,.txt,.html" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          </label>
          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting ? "正在安全提交..." : "提交简历"}
          </button>
          {result && <div className="cell-card" style={{ color: "var(--ok)" }}>{result}</div>}
        </div>
      </form>
    </div>
  );
}
