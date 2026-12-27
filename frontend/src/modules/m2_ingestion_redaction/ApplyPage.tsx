// TRACE: M2-FN-01 / M2-IMPL-01 -> docs/modules/M2-ingestion-redaction/functional.md
import { useEffect, useState } from "react";
import { withBase } from "../../kernel/basePath";

interface Props {
  jobSlug: string;
}

interface PortalStatus {
  candidate_id: string;
  job_slug: string;
  parse_status: string;
  stage: string;
  stage_title: string;
  stage_message: string;
  exam_path: string | null;
  interview_path: string | null;
  exam_completed: boolean;
  exam_passed: boolean | null;
  interview_completed: boolean;
}

function stepState(portal: PortalStatus | null): ["done" | "active" | "pending", "done" | "active" | "pending", "done" | "active" | "pending"] {
  if (!portal) return ["active", "pending", "pending"];
  if (portal.interview_completed) return ["done", "done", "done"];
  if (portal.interview_path) return ["done", "done", "active"];
  if (portal.exam_completed && portal.exam_passed) return ["done", "done", "active"];
  if (portal.exam_completed && portal.exam_passed === false) return ["done", "done", "pending"];
  if (portal.exam_path) return ["done", "active", "pending"];
  return ["active", "pending", "pending"];
}

export function ApplyPage({ jobSlug }: Props) {
  const [job, setJob] = useState<{ title: string; department: string; summary: string; exam_duration_minutes: number; hard_requirements: string[] } | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [portalToken, setPortalToken] = useState("");
  const [portal, setPortal] = useState<PortalStatus | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [lookupId, setLookupId] = useState("");
  const [lookupEmail, setLookupEmail] = useState("");
  const [lookupLoading, setLookupLoading] = useState(false);
  const [notice, setNotice] = useState("");
  const [err, setErr] = useState("");

  async function fetchPortal(tok: string) {
    setRefreshing(true);
    try {
      const r = await fetch(`/api/m2/public/portal/${encodeURIComponent(tok)}`);
      const body = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(body.detail || `无法读取进度（HTTP ${r.status}）`);
      setPortal(body as PortalStatus);
      setPortalToken(tok);
    } catch (ex: unknown) {
      setErr(ex instanceof Error ? ex.message : "读取投递进度失败");
    } finally {
      setRefreshing(false);
    }
  }

  useEffect(() => {
    fetch(`/api/m2/public/jobs/${encodeURIComponent(jobSlug)}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`岗位暂不可用（HTTP ${r.status}）`))))
      .then(setJob)
      .catch((e: unknown) => setErr(e instanceof Error ? e.message : "加载岗位信息失败"));

    const params = new URLSearchParams(window.location.search);
    const savedTok = params.get("portal");
    if (savedTok) {
      fetchPortal(savedTok);
    }
  }, [jobSlug]);

  useEffect(() => {
    if (portal?.stage !== "SCREENING_IN_PROGRESS" || !portalToken) return;
    const id = window.setInterval(() => {
      fetchPortal(portalToken);
    }, 4000);
    return () => window.clearInterval(id);
  }, [portal?.stage, portalToken]);

  function persistPortalUrl(tok: string) {
    const nextUrl = `${window.location.pathname}?portal=${encodeURIComponent(tok)}`;
    window.history.replaceState(null, "", nextUrl);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      setErr("请先选择简历文件（支持 PDF / DOCX / MD / TXT / HTML）");
      return;
    }
    setSubmitting(true);
    setErr("");
    setNotice("");
    try {
      const fd = new FormData();
      fd.append("name", name);
      fd.append("email", email);
      fd.append("file", file);
      const r = await fetch(`/api/m2/public/jobs/${encodeURIComponent(jobSlug)}/apply`, { method: "POST", body: fd });
      const body = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(body.detail || `投递失败（HTTP ${r.status}）`);
      if (body.portal_token && body.portal) {
        setPortalToken(body.portal_token);
        setPortal(body.portal as PortalStatus);
        persistPortalUrl(body.portal_token);
        setNotice(`${body.message}。已为你生成专属进度页链接，建议收藏本页便于随时续考。`);
      } else {
        setNotice(`${body.message}（投递编号：${body.candidate_id}）。若你此前已投递过同一份简历，请在下方使用投递编号与原投递邮箱找回测评入口。`);
      }
    } catch (ex: unknown) {
      setErr(ex instanceof Error ? ex.message : "投递失败");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleLookup(e?: React.FormEvent) {
    e?.preventDefault();
    if (!lookupId.trim() || !lookupEmail.trim()) {
      setErr("请填写完整的投递编号与投递邮箱");
      return;
    }
    setLookupLoading(true);
    setErr("");
    setNotice("");
    try {
      const r = await fetch(`/api/m2/public/jobs/${encodeURIComponent(jobSlug)}/lookup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ candidate_id: lookupId.trim(), email: lookupEmail.trim() }),
      });
      const body = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(body.detail || `查询失败（HTTP ${r.status}）`);
      setPortalToken(body.portal_token);
      setPortal(body.portal as PortalStatus);
      persistPortalUrl(body.portal_token);
      setNotice("已找回你的投递进度与当前可用测评入口。");
    } catch (ex: unknown) {
      setErr(ex instanceof Error ? ex.message : "查询进度失败");
    } finally {
      setLookupLoading(false);
    }
  }

  const [s1, s2, s3] = stepState(portal);
  const tagClass = (st: "done" | "active" | "pending") => (st === "done" ? "pass" : st === "active" ? "info" : "");
  const tagText = (st: "done" | "active" | "pending") => (st === "done" ? "已完成" : st === "active" ? "当前阶段" : "待开启");

  return (
    <div className="studio-shell" style={{ maxWidth: 780 }}>
      <header className="studio-topbar">
        <h1 className="studio-brand">{job ? job.title : "职位投递与在线测评"}</h1>
        <span className="status-tag info">投递 → 笔试 → 面试</span>
      </header>

      {err && <div className="error-banner">{err}</div>}
      {notice && <div className="ok-banner">{notice}</div>}

      {portal && (
        <section className="panel" aria-live="polite">
          <div className="panel-heading" style={{ flexWrap: "wrap", gap: 8 }}>
            <span>投递进度与测评入口</span>
            <button
              type="button"
              className="btn-secondary btn-sm"
              disabled={refreshing}
              onClick={() => portalToken && fetchPortal(portalToken)}
            >
              {refreshing ? "刷新中..." : "刷新进度"}
            </button>
          </div>

          <div className="chip-row" style={{ marginBottom: 12 }}>
            <span className="chip">投递编号：{portal.candidate_id}</span>
            <span className="chip">{portal.stage_title}</span>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 10, marginBottom: 14 }}>
            <div className="cell-card">
              <div className="step-head"><span>1. 简历初筛</span><span className={`status-tag ${tagClass(s1)}`}>{tagText(s1)}</span></div>
              <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>自动解析与隐私脱敏评估</div>
            </div>
            <div className="cell-card">
              <div className="step-head"><span>2. 实战笔试</span><span className={`status-tag ${tagClass(s2)}`}>{tagText(s2)}</span></div>
              <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>45 分钟开放工具迷你 Agent + 问答</div>
            </div>
            <div className="cell-card">
              <div className="step-head"><span>3. AI 技术面试</span><span className={`status-tag ${tagClass(s3)}`}>{tagText(s3)}</span></div>
              <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>免摄像头全屏文字深聊</div>
            </div>
          </div>

          <p style={{ margin: "0 0 12px", lineHeight: 1.65 }}>{portal.stage_message}</p>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
            {portal.exam_path && !portal.exam_completed && (
              <a className="btn-primary" href={withBase(portal.exam_path)} style={{ textDecoration: "none" }}>
                进入 45 分钟实战笔试
              </a>
            )}
            {portal.interview_path && !portal.interview_completed && (
              <a className="btn-primary" href={withBase(portal.interview_path)} style={{ textDecoration: "none" }}>
                进入免摄像头 AI 技术面试
              </a>
            )}
          </div>

          <p className="muted" style={{ fontSize: 12, marginTop: 12, marginBottom: 0 }}>
            请保存本页网址（已包含专属进度凭证），或记住投递编号与投递邮箱，随时可回到此页面继续笔试或面试。
          </p>
        </section>
      )}

      {job && (
        <section className="panel">
          <p className="muted" style={{ marginTop: 0 }}>
            {job.department} ｜ 在线流程：投递简历 → {job.exam_duration_minutes} 分钟迷你 Agent 实战笔试（允许使用本地 IDE / AI 编程工具）→ 免摄像头 AI 技术深聊
          </p>
          <p style={{ marginBottom: job.hard_requirements.length > 0 ? 10 : 0 }}>{job.summary}</p>
          {job.hard_requirements.length > 0 && (
            <ul style={{ paddingLeft: 18, fontSize: 13, marginBottom: 0 }}>
              {job.hard_requirements.map((h) => <li key={h}>{h}</li>)}
            </ul>
          )}
        </section>
      )}

      <form className="panel" onSubmit={handleSubmit}>
        <h2 className="panel-heading" style={{ marginBottom: 12 }}>
          <span>{portal ? "重新投递或更新简历" : "上传简历开始投递"}</span>
        </h2>
        <div style={{ display: "grid", gap: 12 }}>
          <label style={{ fontSize: 13 }}>
            姓名
            <input className="text-input" style={{ width: "100%", marginTop: 4 }} value={name} onChange={(e) => setName(e.target.value)} placeholder="请与简历中姓名保持一致" />
          </label>
          <label style={{ fontSize: 13 }}>
            联系邮箱
            <input className="text-input" style={{ width: "100%", marginTop: 4 }} type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="请确保简历正文中包含该邮箱，便于核验发函与续考" />
          </label>
          <label style={{ fontSize: 13 }}>
            简历文件
            <input style={{ display: "block", marginTop: 4 }} type="file" accept=".pdf,.docx,.md,.txt,.html" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          </label>
          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting ? "正在安全上传简历..." : "提交简历"}
          </button>
        </div>
      </form>

      <section className="panel">
        <details>
          <summary style={{ cursor: "pointer", fontWeight: 600, fontSize: 14 }}>
            已投递过？凭投递编号与邮箱查询笔试/面试入口
          </summary>
          <form onSubmit={handleLookup} style={{ display: "grid", gap: 10, marginTop: 12 }}>
            <input
              className="text-input"
              value={lookupId}
              onChange={(e) => setLookupId(e.target.value)}
              placeholder="投递编号（例如 cand_xxxxxxxxxx）"
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.nativeEvent.isComposing) handleLookup();
              }}
            />
            <input
              className="text-input"
              type="email"
              value={lookupEmail}
              onChange={(e) => setLookupEmail(e.target.value)}
              placeholder="投递时填写的邮箱"
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.nativeEvent.isComposing) handleLookup();
              }}
            />
            <div>
              <button type="submit" className="btn-secondary" disabled={lookupLoading}>
                {lookupLoading ? "查询中..." : "找回进度与入口"}
              </button>
            </div>
          </form>
        </details>
      </section>
    </div>
  );
}
