// TRACE: M5-FN-01 / M5-FN-02 / M5-FN-03 / M5-DEMO-01..03 -> docs/modules/M5-outbox-gate/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

interface GrayItem {
  candidate_id: string;
  job_slug: string;
  status: string;
  note: string;
}

interface OutboxItem {
  outbox_id: string;
  candidate_id: string;
  invite_type: string;
  outbox_status: string;
  workbench_path: string;
  approved_by: string;
}

export function M5StudioPanel() {
  const [gray, setGray] = useState<GrayItem[]>([]);
  const [outbox, setOutbox] = useState<OutboxItem[]>([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");

  async function refresh() {
    const [g, o] = await Promise.all([
      fetch("/api/m5/gray-queue").then((r) => r.json()),
      fetch("/api/m5/outbox").then((r) => r.json()),
    ]);
    setGray(g.items || []);
    setOutbox(o.outbox || []);
  }

  useEffect(() => {
    refresh().catch(() => {});
  }, []);

  async function decideGray(cid: string, decision: "approve_exam" | "reject") {
    setErr("");
    setMsg("");
    const r = await fetch(`/api/m5/gray-queue/${encodeURIComponent(cid)}/decide`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision, reviewer: "hr_admin" }),
    });
    if (!r.ok) {
      const b = await r.json().catch(() => ({}));
      setErr(b.detail || "审批操作失败");
      return;
    }
    setMsg(decision === "approve_exam" ? `已放行 ${cid} 进入待发笔试信箱` : `已归档 ${cid}`);
    await refresh();
  }

  async function approveSend(outboxId: string) {
    setErr("");
    setMsg("");
    const r = await fetch(`/api/m5/outbox/${encodeURIComponent(outboxId)}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reviewer: "hr_admin" }),
    });
    if (!r.ok) {
      const b = await r.json().catch(() => ({}));
      setErr(b.detail || "发函失败");
      return;
    }
    setMsg("已批准发送并激活专属链接");
    await refresh();
  }

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>人工复核与考试发信</span>
      </h2>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="ok-banner">{msg}</div>}
      <div className="split-2">
        <div className="cell-card">
          <h4 className="cell-title">灰区人工复核（{gray.length}）</h4>
          {gray.length === 0 ? (
            <div className="muted">暂无待复核候选人。</div>
          ) : (
            gray.map((g) => (
              <div key={g.candidate_id} className="step-row">
                <div className="step-head">
                  <span>{g.candidate_id}</span>
                  <span className={`status-tag ${g.status === "PENDING_REVIEW" ? "warn" : g.status === "APPROVED_EXAM" ? "pass" : "blocked"}`}>
                    {g.status === "PENDING_REVIEW" ? "待复核" : g.status === "APPROVED_EXAM" ? "已放行" : "已归档"}
                  </span>
                </div>
                <div className="step-detail">{g.note}</div>
                {g.status === "PENDING_REVIEW" && (
                  <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                    <button type="button" className="btn-primary btn-sm" onClick={() => decideGray(g.candidate_id, "approve_exam")}>放行发笔试</button>
                    <button type="button" className="btn-secondary btn-sm" onClick={() => decideGray(g.candidate_id, "reject")}>礼貌归档</button>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
        <div className="cell-card">
          <h4 className="cell-title">待发与已发通知（{outbox.length}）</h4>
          {outbox.length === 0 ? (
            <div className="muted">发件箱为空。</div>
          ) : (
            outbox.map((o) => (
              <div key={o.outbox_id} className="step-row">
                <div className="step-head">
                  <span>{o.candidate_id} · {o.invite_type === "EXAM" ? "笔试函" : "面试函"}</span>
                  <span className={`status-tag ${o.outbox_status === "SENT" ? "pass" : o.outbox_status === "BLOCKED_INVALID_EMAIL" ? "blocked" : "warn"}`}>
                    {o.outbox_status === "SENT" ? "已激活" : o.outbox_status === "PENDING_APPROVAL" ? "待批准" : "邮箱阻断"}
                  </span>
                </div>
                <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                  {o.outbox_status === "PENDING_APPROVAL" && (
                    <button type="button" className="btn-primary btn-sm" onClick={() => approveSend(o.outbox_id)}>批准发送</button>
                  )}
                  {o.outbox_status === "SENT" && (
                    <a className="btn-secondary btn-sm" href={o.workbench_path}>进入工作台</a>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
      <ModuleDemoBar moduleId="M5" apiBase="/api/m5" />
    </section>
  );
}
