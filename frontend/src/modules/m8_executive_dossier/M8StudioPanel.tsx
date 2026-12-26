// TRACE: M8-FN-01..03 / M8-DEMO-01..03 -> docs/modules/M8-executive-dossier/functional.md
import { useEffect, useState } from "react";
import {
  DumbbellWaterChart,
  RadarChart,
  ScoreRing,
  TrapezoidFunnelChart,
} from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";
import { NativeDialog } from "../../kernel/NativeDialog";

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

interface MetaCompetency {
  candidate_id: string;
  self_learning_agility: number;
  ai_native_consciousness: number;
  engineering_taste_boundary: number;
  composite_meta_score: number;
  profile_tag: string;
  evidence_bullets: string[];
}

const VERDICT_LABELS: Record<string, string> = {
  STRONG_RECOMMEND: "强烈推荐",
  RECOMMEND_DOWNGRADED: "降档推荐",
  GRAY_HUMAN_REVIEW: "待人工复核",
  REJECT_FABRICATION: "不推荐（造假）",
  REJECT_CAPABILITY: "不推荐（能力）",
};

const NAME_HINTS: Record<string, string> = {
  cand_seed_lin: "林致远",
  cand_seed_chen: "陈浩然",
  cand_seed_zhao: "赵子轩",
  cand_seed_wang: "王晨曦",
  cand_seed_wu: "吴明",
};

function shortLabel(cid: string): string {
  return NAME_HINTS[cid] || cid.replace(/^cand_/, "");
}

export function M8StudioPanel({
  onJumpToModule,
}: {
  onJumpToModule?: (moduleId: string, candidateId?: string) => void;
}) {
  const [dossiers, setDossiers] = useState<DossierItem[]>([]);
  const [metaMap, setMetaMap] = useState<Record<string, MetaCompetency>>({});
  const [selectedId, setSelectedId] = useState("");
  const [funnel, setFunnel] = useState<{
    stages: Array<{ stage: string; label: string; count: number }>;
    branches: Record<string, number>;
  } | null>(null);
  const [active, setActive] = useState<DossierItem | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  useEffect(() => {
    Promise.all([
      fetch("/api/m8/dossiers").then((r) => r.json()),
      fetch("/api/m8/funnel-overview").then((r) => r.json()),
      fetch("/api/m8/meta-competencies").then((r) => r.json()),
    ])
      .then(([d, f, m]) => {
        const list: DossierItem[] = d.dossiers || [];
        setDossiers(list);
        setFunnel(f);
        const mmap: Record<string, MetaCompetency> = {};
        for (const it of m.items || []) mmap[it.candidate_id] = it;
        setMetaMap(mmap);
        if (list.length > 0) setSelectedId(list[0].candidate_id);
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
      setMsg(`已将 ${shortLabel(cid)} 收藏入优质标杆库`);
    } else {
      const b = await r.json().catch(() => ({}));
      setErr(b.detail || `收藏失败（HTTP ${r.status}）`);
    }
  }

  const selDossier = dossiers.find((d) => d.candidate_id === selectedId) ?? dossiers[0] ?? null;
  const selMeta = selDossier ? metaMap[selDossier.candidate_id] : null;

  return (
    <div>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="ok-banner">{msg}</div>}

      <div className="chart-grid-3">
        <div className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">
            <span>招聘转化漏斗</span>
          </h3>
          {funnel ? (
            <>
              <TrapezoidFunnelChart stages={funnel.stages} />
              <div className="chip-row" style={{ marginTop: 10 }}>
                <span className="chip">文件隔离 {funnel.branches.m2_quarantine ?? 0}</span>
                <span className="chip">模型重试 {funnel.branches.m3_quarantine ?? 0}</span>
                <span className="chip">灰区复核 {funnel.branches.m4_gray_review ?? 0}</span>
                <span className="chip">硬淘汰 {funnel.branches.m4_hard_rejected ?? 0}</span>
                <span className="chip">低分归档 {funnel.branches.m4_low_fit ?? 0}</span>
              </div>
            </>
          ) : (
            <div className="muted">加载中...</div>
          )}
        </div>

        <div className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">
            <span>初筛 vs 实测核验（挤水分）</span>
          </h3>
          <DumbbellWaterChart
            items={dossiers.map((d) => ({
              id: d.candidate_id,
              label: shortLabel(d.candidate_id),
              claimed: d.claimed_balanced_score,
              verified: d.verified_capability_score,
            }))}
            selectedId={selDossier?.candidate_id}
            onSelect={(id) => setSelectedId(id)}
          />
          {selDossier && (
            <div className="step-row" style={{ marginTop: 10, background: "#f8fafc" }}>
              <div className="step-head">
                <span>{shortLabel(selDossier.candidate_id)}</span>
                <span className={`status-tag ${selDossier.water_squeezed_delta >= 12 ? "blocked" : "pass"}`}>
                  {selDossier.water_squeezed_delta > 0
                    ? `水分落差 -${selDossier.water_squeezed_delta}`
                    : `实测溢价 +${Math.abs(selDossier.water_squeezed_delta)}`}
                </span>
              </div>
              <div className="step-detail">{selDossier.oss_originality_summary}</div>
            </div>
          )}
        </div>

        <div className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">
            <span>抽象能力画像{selDossier ? ` · ${shortLabel(selDossier.candidate_id)}` : ""}</span>
            {selMeta && <span className="status-tag info">{selMeta.profile_tag}</span>}
          </h3>
          {selMeta ? (
            <>
              <RadarChart
                size={228}
                color="#7c3aed"
                axes={[
                  { label: "自学能力", value: selMeta.self_learning_agility },
                  { label: "AI 意识", value: selMeta.ai_native_consciousness },
                  { label: "工程边界", value: selMeta.engineering_taste_boundary },
                ]}
                ariaLabel="自学能力、AI 意识与工程边界三角雷达图"
              />
              <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 12, color: "var(--text-muted)" }}>
                {selMeta.evidence_bullets.slice(0, 3).map((b, i) => (
                  <li key={i} style={{ marginBottom: 3 }}>{b}</li>
                ))}
              </ul>
            </>
          ) : (
            <div className="muted">选择候选人查看元能力证据雷达。</div>
          )}
        </div>
      </div>

      <section className="panel">
        <h3 className="panel-heading">
          <span>终审决策清单（{dossiers.length}）</span>
        </h3>
        <div className="table-wrapper" tabIndex={0} role="region" aria-label="终审决策清单">
          <table className="data-table">
            <thead>
              <tr>
                <th>候选人</th>
                <th>定性</th>
                <th>初筛</th>
                <th>核验</th>
                <th>元能力均分</th>
                <th>原创与体验</th>
                <th>专注度</th>
                <th>快捷操作</th>
              </tr>
            </thead>
            <tbody>
              {dossiers.length === 0 ? (
                <tr><td colSpan={8} className="muted">暂无已合成的终审报告。</td></tr>
              ) : (
                dossiers.map((d) => {
                  const meta = metaMap[d.candidate_id];
                  const isSel = selDossier?.candidate_id === d.candidate_id;
                  return (
                    <tr
                      key={d.dossier_id}
                      onClick={() => setSelectedId(d.candidate_id)}
                      style={isSel ? { background: "#eff6ff", cursor: "pointer" } : { cursor: "pointer" }}
                    >
                      <th>
                        <div>{shortLabel(d.candidate_id)}</div>
                        <div className="muted" style={{ fontSize: 11 }}>{d.candidate_id}</div>
                      </th>
                      <td>
                        <span className={`status-tag ${d.verdict_tier === "STRONG_RECOMMEND" ? "pass" : d.verdict_tier.startsWith("REJECT") ? "blocked" : "warn"}`}>
                          {VERDICT_LABELS[d.verdict_tier] || d.verdict_tier}
                        </span>
                      </td>
                      <td style={{ fontVariantNumeric: "tabular-nums" }}>{d.claimed_balanced_score}</td>
                      <td>
                        <ScoreRing value={d.verified_capability_score} size={44} stroke={5} />
                      </td>
                      <td style={{ fontVariantNumeric: "tabular-nums" }}>
                        {meta ? <strong>{meta.composite_meta_score}</strong> : "—"}
                      </td>
                      <td style={{ fontSize: 12 }}>
                        <div>{d.oss_originality_summary}</div>
                        <div className="muted">{d.product_ux_summary}</div>
                      </td>
                      <td>
                        <span className={`status-tag ${d.focus_violation_level === "CLEAN" ? "pass" : d.focus_violation_level === "CRITICAL" ? "blocked" : "warn"}`}>
                          {d.focus_violation_level === "CLEAN" ? "正常" : d.focus_violation_level}
                        </span>
                      </td>
                      <td onClick={(e) => e.stopPropagation()}>
                        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                          {onJumpToModule && (
                            <>
                              <button type="button" className="btn-secondary btn-sm" onClick={() => onJumpToModule("M6", d.candidate_id)}>
                                看笔试卷
                              </button>
                              <button type="button" className="btn-secondary btn-sm" onClick={() => onJumpToModule("M7", d.candidate_id)}>
                                看面试记录
                              </button>
                            </>
                          )}
                          <button type="button" className="btn-primary btn-sm" onClick={() => setActive(d)}>报告</button>
                          <button type="button" className="btn-ghost btn-sm" onClick={() => promoteGold(d.candidate_id)}>收藏标杆</button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        <NativeDialog open={active !== null} title={active ? `终审报告 · ${shortLabel(active.candidate_id)}` : ""} onClose={() => setActive(null)}>
          {active && (
            <>
              <p style={{ marginTop: 0 }}>{active.summary}</p>
              <table className="kv-table">
                <tbody>
                  <tr><th>原创度结论</th><td>{active.oss_originality_summary}</td></tr>
                  <tr><th>盲盒体验</th><td>{active.product_ux_summary}</td></tr>
                  <tr><th>专注度记录</th><td>{active.focus_violation_level}</td></tr>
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
        <ModuleDemoDrawer moduleId="M8" apiBase="/api/m8" />
      </section>
    </div>
  );
}
