// TRACE: M10-FN-01..04 / M10-DEMO-01..03 -> docs/modules/M10-evolution-observer/functional.md
import { useEffect, useState } from "react";
import { DonutChart, ScoreRing } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

interface ObservationItem {
  obs_id: string;
  source_type: string;
  candidate_id: string;
  signal_summary: string;
}

interface ProposalItem {
  proposal_id: string;
  title: string;
  target_stage: string;
  judgment_guide: string;
  status: string;
  backtest: { caught_risk_count: number; gold_false_positive_rate: number; risk_flag?: string } | null;
}

interface RuleItem {
  rule_id: string;
  version: number;
  title: string;
  status: string;
  approved_by: string;
}

export function M10StudioPanel() {
  const [observations, setObservations] = useState<ObservationItem[]>([]);
  const [proposals, setProposals] = useState<ProposalItem[]>([]);
  const [rules, setRules] = useState<RuleItem[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  async function refresh() {
    const [o, p, r] = await Promise.all([
      fetch("/api/m10/observations").then((res) => res.json()),
      fetch("/api/m10/proposals").then((res) => res.json()),
      fetch("/api/m10/rules").then((res) => res.json()),
    ]);
    setObservations(o.observations || []);
    setProposals(p.proposals || []);
    setRules(r.rules || []);
  }

  useEffect(() => {
    refresh().catch(() => {});
  }, []);

  async function runSynthesize() {
    setBusy(true);
    setErr("");
    setMsg("");
    try {
      const r = await fetch("/api/m10/synthesize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ job_slug: "ai-agent-engineer", min_samples: 3 }),
      });
      const b = await r.json().catch(() => ({}));
      if (!r.ok) {
        setErr(b.detail || `归纳失败（HTTP ${r.status}）`);
        return;
      }
      setMsg(`已归纳生成 ${b.count ?? 0} 条待审规则提案`);
      await refresh();
    } finally {
      setBusy(false);
    }
  }

  async function actionPost(url: string, label: string) {
    setErr("");
    setMsg("");
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
    if (!r.ok) {
      const b = await r.json().catch(() => ({}));
      setErr(b.detail || `操作失败（HTTP ${r.status}）`);
      return;
    }
    setMsg(label);
    await refresh();
  }

  const bySrc: Record<string, number> = {};
  for (const o of observations) bySrc[o.source_type] = (bySrc[o.source_type] || 0) + 1;
  const avgSafety =
    proposals.length > 0
      ? Math.round(
          (proposals.reduce((acc, p) => acc + (1 - (p.backtest?.gold_false_positive_rate ?? 0)), 0) / proposals.length) * 100
        )
      : 100;

  return (
    <div>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="ok-banner">{msg}</div>}

      <div className="split-2" style={{ marginBottom: 16 }}>
        <section className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title"><span>观察线索来源分布</span></h3>
          <DonutChart
            centerValue={observations.length}
            centerLabel="条线索"
            segments={Object.entries(bySrc).map(([label, value]) => ({ label, value }))}
          />
        </section>

        <section className="panel" style={{ marginBottom: 0, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 18 }}>
          <div>
            <h3 className="cell-title"><span>规则影子回测安全度</span></h3>
            <p className="muted" style={{ margin: "0 0 12px" }}>
              新归纳的审查规则须先在 M9 历史库与优质标杆库做影子回放，避免误伤真人才。
            </p>
            <button type="button" className="btn-primary btn-sm" disabled={busy} onClick={runSynthesize}>
              {busy ? "模型归纳中..." : "AI 总结新规则提案"}
            </button>
          </div>
          <ScoreRing value={avgSafety} size={86} stroke={8} label="无误伤率" sublabel="%" />
        </section>
      </div>

      <div className="split-2">
        <section className="panel">
          <h3 className="cell-title">待审规则提案（{proposals.length}）</h3>
          {proposals.length === 0 ? (
            <div className="muted">暂无待审提案。</div>
          ) : (
            proposals.map((p) => (
              <div key={p.proposal_id} className="step-row">
                <div className="step-head">
                  <span>{p.title}</span>
                  <span className={`status-tag ${p.status === "RED_CARD_FP_RISK" ? "blocked" : p.status === "APPROVED" ? "pass" : p.status === "PASS_LOW_FP_RISK" ? "info" : "warn"}`}>
                    {p.status}
                  </span>
                </div>
                <div className="step-detail">{p.judgment_guide}</div>
                {p.backtest && (
                  <div className="step-detail">
                    标杆误伤率 {(p.backtest.gold_false_positive_rate * 100).toFixed(1)}% · 命中风险 {p.backtest.caught_risk_count} 份
                  </div>
                )}
                {p.status !== "APPROVED" && p.status !== "REJECTED" && (
                  <div style={{ display: "flex", gap: 6, marginTop: 8, flexWrap: "wrap" }}>
                    <button type="button" className="btn-secondary btn-sm" onClick={() => actionPost(`/api/m10/proposals/${p.proposal_id}/backtest`, "已完成标杆库影子回测")}>影子回测</button>
                    <button type="button" className="btn-primary btn-sm" onClick={() => actionPost(`/api/m10/proposals/${p.proposal_id}/approve`, "已批准并热注入 M3")}>批准上线</button>
                    <button type="button" className="btn-ghost btn-sm" onClick={() => actionPost(`/api/m10/proposals/${p.proposal_id}/reject`, "已驳回提案")}>驳回</button>
                  </div>
                )}
              </div>
            ))
          )}
        </section>

        <section className="panel">
          <h3 className="cell-title">已生效规则（{rules.length}）</h3>
          {rules.length === 0 ? (
            <div className="muted">当前无生效中的补充规则。</div>
          ) : (
            rules.map((r) => (
              <div key={`${r.rule_id}_${r.version}`} className="step-row">
                <div className="step-head">
                  <span>{r.title}（v{r.version}）</span>
                  <span className="status-tag pass">{r.status}</span>
                </div>
                <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                  <button type="button" className="btn-secondary btn-sm" onClick={() => actionPost(`/api/m10/rules/${r.rule_id}/rollback`, "已一键回滚规则")}>一键回滚</button>
                </div>
              </div>
            ))
          )}
          <h3 className="cell-title" style={{ marginTop: 16 }}>近期观察线索</h3>
          {observations.slice(0, 6).map((o) => (
            <div key={o.obs_id} className="step-row">
              <div className="step-head">
                <span>{o.candidate_id}</span>
                <span className="status-tag info">{o.source_type}</span>
              </div>
              <div className="step-detail">{o.signal_summary}</div>
            </div>
          ))}
        </section>
      </div>

      <section className="panel">
        <ModuleDemoDrawer moduleId="M10" apiBase="/api/m10" />
      </section>
    </div>
  );
}
