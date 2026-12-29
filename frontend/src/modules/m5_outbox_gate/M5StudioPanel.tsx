// TRACE: M5-FN-01 / M5-FN-02 / M5-FN-03 / M5-DEMO-01..03 -> docs/modules/M5-outbox-gate/functional.md
import { useEffect, useState } from "react";
import { withBase } from "../../kernel/basePath";
import { DonutChart } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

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

const NAME_HINTS: Record<string, string> = {
  cand_seed_lin: "林致远",
  cand_seed_chen: "陈浩然",
  cand_seed_zhao: "赵子轩",
  cand_seed_wang: "王晨曦",
};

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
    setMsg(decision === "approve_exam" ? `已放行 ${NAME_HINTS[cid] || cid} 进入待发笔试信箱` : `已归档 ${NAME_HINTS[cid] || cid}`);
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
    setMsg("已批准发送并激活专属考试/面试链接");
    await refresh();
  }

  const pendingGray = gray.filter((g) => g.status === "PENDING_REVIEW").length;
  const pendingSend = outbox.filter((o) => o.outbox_status === "PENDING_APPROVAL").length;
  const sent = outbox.filter((o) => o.outbox_status === "SENT").length;
  const blocked = outbox.filter((o) => o.outbox_status === "BLOCKED_INVALID_EMAIL").length;

  return (
    <div>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="ok-banner">{msg}</div>}

      <section className="panel" style={{ marginBottom: 16 }}>
        <h3 className="cell-title"><span>复核与发信状态总览</span></h3>
        <DonutChart
          centerValue={pendingGray + outbox.length}
          centerLabel="项记录"
          segments={[
            { label: "已激活链接", value: sent, color: "#059669" },
            { label: "待 HR 批准发信", value: pendingSend, color: "#2563eb" },
            { label: "灰区待人工复核", value: pendingGray, color: "#d97706" },
            { label: "邮箱核验阻断", value: blocked, color: "#dc2626" },
          ]}
        />
      </section>

      <div className="split-2">
        <section className="panel">
          <h3 className="cell-title">灰区人工复核（{gray.length}）</h3>
          {gray.length === 0 ? (
            <div className="muted">暂无待复核候选人。</div>
          ) : (
            gray.map((g) => (
              <div key={g.candidate_id} className="step-row">
                <div className="step-head">
                  <span>{NAME_HINTS[g.candidate_id] || g.candidate_id}</span>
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
        </section>

        <section className="panel">
          <h3 className="cell-title">通知发件箱（{outbox.length}）</h3>
          {outbox.length === 0 ? (
            <div className="muted">发件箱为空。</div>
          ) : (
            outbox.map((o) => (
              <div key={o.outbox_id} className="step-row">
                <div className="step-head">
                  <span>{NAME_HINTS[o.candidate_id] || o.candidate_id} · {o.invite_type === "EXAM" ? "笔试函" : "面试函"}</span>
                  <span className={`status-tag ${o.outbox_status === "SENT" ? "pass" : o.outbox_status === "BLOCKED_INVALID_EMAIL" ? "blocked" : "warn"}`}>
                    {o.outbox_status === "SENT" ? "已激活" : o.outbox_status === "PENDING_APPROVAL" ? "待批准" : "邮箱阻断"}
                  </span>
                </div>
                <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                  {o.outbox_status === "PENDING_APPROVAL" && (
                    <button type="button" className="btn-primary btn-sm" onClick={() => approveSend(o.outbox_id)}>批准发送</button>
                  )}
                  {o.outbox_status === "SENT" && (
                    <a className="btn-secondary btn-sm" href={withBase(o.workbench_path)}>打开候选人端链接</a>
                  )}
                </div>
              </div>
            ))
          )}
        </section>
      </div>

      <section className="panel">
        <ModuleDemoDrawer moduleId="M5" apiBase="/api/m5" />
      </section>
    </div>
  );
}
