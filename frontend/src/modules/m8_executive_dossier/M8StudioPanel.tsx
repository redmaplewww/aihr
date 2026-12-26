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

export function M8StudioPanel() {
  const [dossiers, setDossiers] = useState<DossierItem[]>([]);
  const [funnel, setFunnel] = useState<{ stages: Array<{ stage: string; label: string; count: number }>; branches: Record<string, number> } | null>(null);
  const [active, setActive] = useState<DossierItem | null>(null);
  const [msg, setMsg] = useState("");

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
    const r = await fetch(`/api/m9/benchmarks/promote/${encodeURIComponent(cid)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ note: "M8 终审标星晋升" }),
    });
    if (r.ok) setMsg(`已将 ${cid} 的脱敏档案晋升收藏入 M9 优质标杆库`);
    else {
      const b = await r.json().catch(() => ({}));
      setMsg(`晋升未完成：${b.detail || r.status}`);
    }
  }

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>M8 终审报告与招聘漏斗</span>
        <span className="status-tag mounted">对 M1..M7 保持 100% 纯只读</span>
      </h2>
      {msg && <div className="cell-card" style={{ marginBottom: 10 }}>{msg}</div>}
      {funnel && (
        <div className="cell-card" style={{ marginBottom: 12 }}>
          <h4 className="cell-title">全流程闭合转化漏斗</h4>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(150px, 1fr))", gap: 8 }}>
            {funnel.stages.map((s) => (
              <div key={s.stage} className="step-row" style={{ marginBottom: 0 }}>
                <div className="step-detail" style={{ marginTop: 0 }}>{s.label}</div>
                <div style={{ fontSize: 18, fontWeight: 700 }}>{s.count}</div>
              </div>
            ))}
          </div>
        </div>
      )}
      <div className="cell-card">
        <h4 className="cell-title">候选人终审报告列表（{dossiers.length}）</h4>
        {dossiers.length === 0 ? (
          <div className="muted">尚无已合成的终审报告，可通过下方演示剧本查看真材实料、注水降档与作弊拦截样本。</div>
        ) : (
          dossiers.map((d) => (
            <div key={d.dossier_id} className="step-row">
              <div className="step-head">
                <span>{d.candidate_id} · 初筛 {d.claimed_balanced_score} → 核验 {d.verified_capability_score}（水分差 {d.water_squeezed_delta}）</span>
                <span className={`status-tag ${d.verdict_tier === "STRONG_RECOMMEND" ? "pass" : d.verdict_tier.startsWith("REJECT") ? "blocked" : "warn"}`}>
                  {d.verdict_tier}
                </span>
              </div>
              <div style={{ display: "flex", gap: 8, marginTop: 6 }}>
                <button type="button" className="btn-primary" onClick={() => setActive(d)}>查看终审报告</button>
                <button type="button" className="btn-secondary" onClick={() => promoteGold(d.candidate_id)}>收藏为优质标杆</button>
              </div>
            </div>
          ))
        )}
      </div>
      <NativeDialog open={active !== null} title={active ? `终审报告 · ${active.candidate_id}` : ""} onClose={() => setActive(null)}>
        {active && (
          <>
            <p>{active.summary}</p>
            <table className="kv-table">
              <tbody>
                <tr><th>原创度结论</th><td>{active.oss_originality_summary}</td></tr>
                <tr><th>产品盲盒体验</th><td>{active.product_ux_summary}</td></tr>
                <tr><th>防作弊切屏等级</th><td>{active.focus_violation_level}</td></tr>
              </tbody>
            </table>
            <h4 className="cell-title">跨三关主张对质矩阵</h4>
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
            <h4 className="cell-title">终面追问弹药</h4>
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
