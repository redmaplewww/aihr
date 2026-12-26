// TRACE: M8-FN-01..03 / M8-DEMO-01..03 -> docs/modules/M8-executive-dossier/functional.md
import { useEffect, useState } from "react";
import { NativeDialog } from "../../kernel/NativeDialog";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

interface DossierItem {
  dossier_id: string;
  candidate_id: string;
  verdict_tier: string;
  claimed_balanced_score: number;
  verified_capability_score: number;
  water_squeezed_delta: number;
  authenticity_confidence: number;
  focus_violation_level: string;
  product_ux_summary: string;
  oss_originality_summary: string;
  summary: string;
  claim_reality_matrix: Array<{ topic: string; m3_claim: string; m6_evidence: string; m7_conclusion: string }>;
  decisive_moments: Array<{ stage: string; title: string; detail: string }>;
  final_round_ammo: string[];
}

const VERDICT_LABELS: Record<string, string> = {
  STRONG_RECOMMEND: "强烈推荐",
  RECOMMEND_DOWNGRADED: "降档推荐",
  GRAY_HUMAN_REVIEW: "待人工复核",
  REJECT_FABRICATION: "不推荐（造假）",
  REJECT_CAPABILITY: "不推荐（能力）",
};

export function M8StudioPanel() {
  const [dossiers, setDossiers] = useState<DossierItem[]>([]);
  const [funnel, setFunnel] = useState<{ stages: Array<{ stage: string; label: string; count: number }>; branches: Record<string, number> } | null>(null);
  const [active, setActive] = useState<DossierItem | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  useEffect(() => {
    Promise.all([
      fetch("/api/m8/dossiers").then((r) => r.json()),
      fetch("/api/m8/funnel-overview").then((r) => r.json()),
    ])
      .then(([d, f]) => {
        setDossiers(d.dossiers || []);
        setFunnel(f);
      })
      .catch(() => {});
  }, []);

  async function promoteGold(cid: string) {
    setMsg("");
    setErr("");
    const r = await fetch(`/api/m9/benchmarks/promote/${encodeURIComponent(cid)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ note: "M8 终审标星晋升" }),
    });
    if (r.ok) {
      setMsg(`已将 ${cid} 收藏入优质标杆库`);
    } else {
      const b = await r.json().catch(() => ({}));
      setErr(b.detail || `收藏失败（HTTP ${r.status}）`);
    }
  }

  const maxCount = Math.max(1, ...(funnel?.stages.map((s) => s.count) || [1]));

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>终审报告与招聘漏斗</span>
      </h2>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="ok-banner">{msg}</div>}

      <div className="split-2" style={{ marginBottom: 14 }}>
        <div className="cell-card">
          <h4 className="cell-title">招聘转化漏斗</h4>
          {funnel ? (
            funnel.stages.map((s) => (
              <div key={s.stage} className="funnel-row">
                <span className="funnel-label">{s.label}</span>
                <div className="bar-track">
                  <div className="bar-fill" style={{ width: `${Math.max(s.count > 0 ? 8 : 0, (s.count / maxCount) * 100)}%` }} />
                </div>
                <span className="funnel-count">{s.count}</span>
              </div>
            ))
          ) : (
            <div className="muted">加载中...</div>
          )}
        </div>

        <div className="cell-card">
          <h4 className="cell-title">分流与异常拦截</h4>
          {funnel ? (
            <table className="kv-table">
              <tbody>
                <tr><th>M2 文件异常隔离</th><td>{funnel.branches.m2_quarantine ?? 0}</td></tr>
                <tr><th>M3 模型待重试</th><td>{funnel.branches.m3_quarantine ?? 0}</td></tr>
                <tr><th>M4 灰区待复核</th><td>{funnel.branches.m4_gray_review ?? 0}</td></tr>
                <tr><th>M4 硬淘汰拦截</th><td>{funnel.branches.m4_hard_rejected ?? 0}</td></tr>
                <tr><th>M4 低分归档</th><td>{funnel.branches.m4_low_fit ?? 0}</td></tr>
              </tbody>
            </table>
          ) : (
            <div className="muted">加载中...</div>
          )}
        </div>
      </div>

      <div className="table-wrapper" tabIndex={0} role="region" aria-label="终审报告清单">
        <table className="data-table">
          <thead>
            <tr>
              <th>候选人</th>
              <th>终审定性</th>
              <th>初筛分</th>
              <th>核验分</th>
              <th>水分差</th>
              <th>原创度</th>
              <th>专注度</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {dossiers.length === 0 ? (
              <tr>
                <td colSpan={8} className="muted">暂无已合成的终审报告。</td>
              </tr>
            ) : (
              dossiers.map((d) => (
                <tr key={d.dossier_id}>
                  <th>{d.candidate_id}</th>
                  <td>
                    <span className={`status-tag ${d.verdict_tier === "STRONG_RECOMMEND" ? "pass" : d.verdict_tier.startsWith("REJECT") ? "blocked" : "warn"}`}>
                      {VERDICT_LABELS[d.verdict_tier] || d.verdict_tier}
                    </span>
                  </td>
                  <td>{d.claimed_balanced_score}</td>
                  <td><strong>{d.verified_capability_score}</strong></td>
                  <td style={{ color: d.water_squeezed_delta >= 12 ? "var(--danger)" : d.water_squeezed_delta <= 0 ? "var(--ok)" : "inherit" }}>
                    {d.water_squeezed_delta > 0 ? `+${d.water_squeezed_delta}` : d.water_squeezed_delta}
                  </td>
                  <td>{d.oss_originality_summary}</td>
                  <td>{d.focus_violation_level}</td>
                  <td>
                    <div style={{ display: "flex", gap: 6 }}>
                      <button type="button" className="btn-primary btn-sm" onClick={() => setActive(d)}>报告</button>
                      <button type="button" className="btn-secondary btn-sm" onClick={() => promoteGold(d.candidate_id)}>收藏标杆</button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <NativeDialog open={active !== null} title={active ? `终审报告 · ${active.candidate_id}` : ""} onClose={() => setActive(null)}>
        {active && (
          <>
            <p style={{ marginTop: 0 }}>{active.summary}</p>
            <table className="kv-table">
              <tbody>
                <tr><th>原创度结论</th><td>{active.oss_originality_summary}</td></tr>
                <tr><th>盲盒体验</th><td>{active.product_ux_summary}</td></tr>
                <tr><th>切屏专注度</th><td>{active.focus_violation_level}</td></tr>
              </tbody>
            </table>
            <h4 className="cell-title">跨三关对质矩阵</h4>
            <table className="kv-table">
              <tbody>
                {active.claim_reality_matrix.map((row, idx) => (
                  <tr key={idx}>
                    <th>{row.topic}</th>
                    <td>初筛：{row.m3_claim} ｜ 笔试：{row.m6_evidence} ｜ 面试：{row.m7_conclusion}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <h4 className="cell-title">终面追问要点</h4>
            <ul style={{ paddingLeft: 18, fontSize: 13 }}>
              {active.final_round_ammo.map((a, i) => <li key={i}>{a}</li>)}
            </ul>
          </>
        )}
      </NativeDialog>
      <ModuleDemoBar moduleId="M8" apiBase="/api/m8" />
    </section>
  );
}
