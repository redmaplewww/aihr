// TRACE: M10-FN-01..04 / M10-DEMO-01..03 -> docs/modules/M10-evolution-observer/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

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
  const [obsCount, setObsCount] = useState(0);
  const [proposals, setProposals] = useState<ProposalItem[]>([]);
  const [rules, setRules] = useState<RuleItem[]>([]);
  const [err, setErr] = useState("");

  async function refresh() {
    const [o, p, r] = await Promise.all([
      fetch("/api/m10/observations").then((res) => res.json()),
      fetch("/api/m10/proposals").then((res) => res.json()),
      fetch("/api/m10/rules").then((res) => res.json()),
    ]);
    setObsCount(o.count || 0);
    setProposals(p.proposals || []);
    setRules(r.rules || []);
  }

  useEffect(() => {
    refresh().catch(() => {});
  }, []);

  async function runSynthesize() {
    setErr("");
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
    await refresh();
  }

  async function actionPost(url: string) {
    setErr("");
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
    if (!r.ok) {
      const b = await r.json().catch(() => ({}));
      setErr(b.detail || `操作失败（HTTP ${r.status}）`);
      return;
    }
    await refresh();
  }

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>M10 筛查经验观察与自进化引擎</span>
        <div style={{ display: "flex", gap: 8 }}>
          <span className="status-tag warn">线索池 {obsCount} 条</span>
          <button type="button" className="btn-primary" onClick={runSynthesize}>触发 AI 总结提案</button>
        </div>
      </h2>
      {err && <div className="error-banner">{err}</div>}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
        <div className="cell-card">
          <h4 className="cell-title">待审规则提案（{proposals.length}）</h4>
          {proposals.length === 0 ? (
            <div className="muted">当前无待审规则提案；需积累线索并通过 M9 标杆库影子回测后人工审批。</div>
          ) : (
            proposals.map((p) => (
              <div key={p.proposal_id} className="step-row">
                <div className="step-head">
                  <span>{p.title}</span>
                  <span className={`status-tag ${p.status === "RED_CARD_FP_RISK" ? "blocked" : p.status === "APPROVED" ? "pass" : "warn"}`}>{p.status}</span>
                </div>
                <div className="step-detail">{p.judgment_guide}</div>
                {p.backtest && (
                  <div className="step-detail">
                    影子回测：标杆误伤率 {(p.backtest.gold_false_positive_rate * 100).toFixed(1)}% ｜ 命中风险样本 {p.backtest.caught_risk_count} 份
                  </div>
                )}
                {p.status !== "APPROVED" && p.status !== "REJECTED" && (
                  <div style={{ display: "flex", gap: 8, marginTop: 6 }}>
                    <button type="button" className="btn-secondary" onClick={() => actionPost(`/api/m10/proposals/${p.proposal_id}/backtest`)}>标杆影子回测</button>
                    <button type="button" className="btn-primary" onClick={() => actionPost(`/api/m10/proposals/${p.proposal_id}/approve`)}>批准上线</button>
                    <button type="button" className="btn-secondary" onClick={() => actionPost(`/api/m10/proposals/${p.proposal_id}/reject`)}>驳回</button>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
        <div className="cell-card">
          <h4 className="cell-title">已生效热注入规则（{rules.length}）</h4>
          {rules.length === 0 ? (
            <div className="muted">当前尚无生效中的自进化补充规则。</div>
          ) : (
            rules.map((r) => (
              <div key={`${r.rule_id}_${r.version}`} className="step-row">
                <div className="step-head">
                  <span>{r.title}（v{r.version}）</span>
                  <span className="status-tag pass">{r.status}</span>
                </div>
                <div style={{ display: "flex", gap: 8, marginTop: 6 }}>
                  <button type="button" className="btn-secondary" onClick={() => actionPost(`/api/m10/rules/${r.rule_id}/rollback`)}>一键回滚</button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
      <ModuleDemoBar moduleId="M10" apiBase="/api/m10" />
    </section>
  );
}
