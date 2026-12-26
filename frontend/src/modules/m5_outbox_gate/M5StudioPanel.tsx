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
    await refresh();
  }

  async function approveSend(outboxId: string) {
    setErr("");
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
    await refresh();
  }

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>M5 人工复核与考试发信</span>
        <span className="status-tag mounted">双向承接 M4 初筛与 M6 笔试回流</span>
      </h2>
      {err && <div className="error-banner">{err}</div>}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
        <div className="cell-card">
          <h4 className="cell-title">灰区人工复核队列（{gray.length}）</h4>
          {gray.length === 0 ? (
            <div className="muted">当前无待复核灰区候选人。</div>
          ) : (
            gray.map((g) => (
              <div key={g.candidate_id} className="step-row">
                <div className="step-head">
                  <span>{g.candidate_id}</span>
                  <span className="status-tag warn">{g.status}</span>
                </div>
                <div className="step-detail">{g.note}</div>
                {g.status === "PENDING_REVIEW" && (
                  <div style={{ display: "flex", gap: 8, marginTop: 6 }}>
                    <button type="button" className="btn-primary" onClick={() => decideGray(g.candidate_id, "approve_exam")}>放行发笔试</button>
                    <button type="button" className="btn-secondary" onClick={() => decideGray(g.candidate_id, "reject")}>礼貌归档</button>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
        <div className="cell-card">
          <h4 className="cell-title">笔试 / 面试待发信箱（{outbox.length}）</h4>
          {outbox.length === 0 ? (
            <div className="muted">当前发件箱为空。</div>
          ) : (
            outbox.map((o) => (
              <div key={o.outbox_id} className="step-row">
                <div className="step-head">
                  <span>{o.candidate_id} · {o.invite_type === "EXAM" ? "笔试函" : "面试函"}</span>
                  <span className={`status-tag ${o.outbox_status === "SENT" ? "pass" : o.outbox_status === "BLOCKED_INVALID_EMAIL" ? "blocked" : "warn"}`}>
                    {o.outbox_status}
                  </span>
                </div>
                <div style={{ display: "flex", gap: 8, marginTop: 6 }}>
                  {o.outbox_status === "PENDING_APPROVAL" && (
                    <button type="button" className="btn-primary" onClick={() => approveSend(o.outbox_id)}>批准发送并激活链接</button>
                  )}
                  {o.outbox_status === "SENT" && (
                    <a className="btn-secondary" href={o.workbench_path} style={{ textDecoration: "none" }}>打开专属工作台</a>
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
