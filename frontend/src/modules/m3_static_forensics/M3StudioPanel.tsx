// TRACE: M3-FN-01..06 / M3-DEMO-01..04 -> docs/modules/M3-static-forensics/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

interface FiveCheckItem {
  verdict?: string;
  label?: string;
  score?: number;
  evidence_quote?: string;
  reasoning?: string;
}

interface LedgerSummary {
  candidate_id: string;
  job_slug: string;
  analysis_mode: string;
  mandatory_five_reviews: Record<string, FiveCheckItem | string | unknown>;
  open_ended_insights: Array<{ title?: string; polarity?: string; detail?: string }>;
  observation_candidates: Array<{ summary?: string }>;
  applied_evolution_rule_ids: string[];
  repo_audits: Array<{
    repo_url: string;
    originality_tier: string;
    oss_upstream_diff?: { upstream_repo: string; net_changed_files: number; diff_summary: string } | null;
    agentops_tier_and_checks?: { tier: string; score: number; readme_vs_runtime_gaps: string[] } | null;
    docker_blind_ux_report?: {
      boot_status: string;
      docs_blocked_verified: boolean;
      journey_score: number;
      logic_score: number;
      ux_score: number;
      error_recovery_score: number;
      completeness_score: number;
      found_bugs: string[];
    } | null;
  }>;
}

const FIVE_LABELS: Record<string, string> = {
  metric_plausibility: "指标合理性",
  engineering_ownership: "工程亲历感",
  timeline_consistency: "时间线自洽",
  template_and_similarity: "模板相似度",
  role_depth_alignment: "岗位匹配度",
};

const ORIG_LABELS: Record<string, string> = {
  ORIGINAL_PERSONAL_TOY: "个人自研小工具（提权）",
  ORIGINAL_FULL_PROJECT: "完整原创项目（提权）",
  OSS_COSMETIC_FORK: "开源套壳/轻改（降权）",
  OSS_SUBSTANTIVE_CONTRIBUTION: "开源实质贡献",
  NO_PUBLIC_REPO: "无公开仓库",
};

export function M3StudioPanel() {
  const [ledgers, setLedgers] = useState<LedgerSummary[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [tab, setTab] = useState<"llm" | "repo" | "ux">("llm");
  const [runningId, setRunningId] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  async function refresh() {
    const r = await fetch("/api/m3/ledgers");
    const d = await r.json();
    const list: LedgerSummary[] = d.ledgers || [];
    setLedgers(list);
    if (!selectedId && list.length > 0) setSelectedId(list[0].candidate_id);
  }

  useEffect(() => {
    refresh().catch(() => {});
  }, []);

  async function handleInspect(cid: string) {
    setRunningId(cid);
    setErr("");
    setMsg("");
    try {
      const r = await fetch(`/api/m3/inspect/${encodeURIComponent(cid)}`, { method: "POST" });
      const body = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(body.detail || `审查失败（HTTP ${r.status}）`);
      setMsg(`已完成 ${cid} 的实时模型审查（模式：${body.analysis_mode}）`);
      setSelectedId(cid);
      await refresh();
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "实时审查失败");
    } finally {
      setRunningId("");
    }
  }

  const active = ledgers.find((l) => l.candidate_id === selectedId) ?? ledgers[0] ?? null;

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>简历深度查假与实测核验</span>
        {active && (
          <button
            type="button"
            className="btn-primary btn-sm"
            disabled={runningId === active.candidate_id}
            onClick={() => handleInspect(active.candidate_id)}
          >
            {runningId === active.candidate_id ? "大模型审查中..." : "用当前模型重新审查"}
          </button>
        )}
      </h2>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="ok-banner">{msg}</div>}

      <div className="split-radar">
        <div className="cell-card">
          <h4 className="cell-title">已审查候选人（{ledgers.length}）</h4>
          {ledgers.map((l) => (
            <div
              key={l.candidate_id}
              className={`step-row selectable ${active?.candidate_id === l.candidate_id ? "selected" : ""}`}
              onClick={() => setSelectedId(l.candidate_id)}
            >
              <div className="step-head">
                <span>{l.candidate_id}</span>
                <span className={`status-tag ${l.analysis_mode === "LLM_FULL_REVIEW" ? "pass" : "warn"}`}>
                  {l.analysis_mode === "LLM_FULL_REVIEW" ? "已审查" : "待重试"}
                </span>
              </div>
              <div className="step-detail">
                自由洞察 {l.open_ended_insights.length} 条 · 线索 {l.observation_candidates.length} 条
              </div>
            </div>
          ))}
        </div>

        <div className="cell-card">
          <div className="sub-tablist" role="tablist" aria-label="审查维度">
            <button type="button" role="tab" aria-selected={tab === "llm"} className="sub-tab" onClick={() => setTab("llm")}>
              五项审查与洞察
            </button>
            <button type="button" role="tab" aria-selected={tab === "repo"} className="sub-tab" onClick={() => setTab("repo")}>
              原创度与对比
            </button>
            <button type="button" role="tab" aria-selected={tab === "ux"} className="sub-tab" onClick={() => setTab("ux")}>
              盲盒体验分
            </button>
          </div>

          {!active ? (
            <div className="muted">暂无审查记录。</div>
          ) : tab === "llm" ? (
            <div>
              {Object.entries(FIVE_LABELS).map(([key, label]) => {
                const item = active.mandatory_five_reviews[key] as FiveCheckItem | undefined;
                if (!item || typeof item !== "object") return null;
                return (
                  <div key={key} className="step-row">
                    <div className="step-head">
                      <span>{label}</span>
                      <span className="status-tag info">
                        {item.verdict || item.label || "—"} {item.score != null ? `· ${item.score}` : ""}
                      </span>
                    </div>
                    <div className="step-detail">{item.reasoning || ""}</div>
                    {item.evidence_quote && (
                      <div className="step-detail" style={{ color: "var(--text-soft)" }}>
                        引证：「{item.evidence_quote}」
                      </div>
                    )}
                  </div>
                );
              })}
              {active.open_ended_insights.length > 0 && (
                <div style={{ marginTop: 12 }}>
                  <h4 className="cell-title">自由洞察</h4>
                  {active.open_ended_insights.map((ins, i) => (
                    <div key={i} className="step-row">
                      <div className="step-head">
                        <span>{ins.title || "补充观察"}</span>
                        <span className={`status-tag ${ins.polarity === "POSITIVE" ? "pass" : "warn"}`}>
                          {ins.polarity === "POSITIVE" ? "亮点" : "风险"}
                        </span>
                      </div>
                      <div className="step-detail">{ins.detail}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : tab === "repo" ? (
            active.repo_audits.map((r, i) => (
              <div key={i} className="step-row">
                <div className="step-head">
                  <span>{r.repo_url || "未提供公开仓库"}</span>
                  <span className={`status-tag ${r.originality_tier.startsWith("ORIGINAL") ? "pass" : r.originality_tier === "OSS_COSMETIC_FORK" ? "blocked" : "info"}`}>
                    {ORIG_LABELS[r.originality_tier] || r.originality_tier}
                  </span>
                </div>
                {r.oss_upstream_diff && (
                  <div className="step-detail">
                    上游：{r.oss_upstream_diff.upstream_repo} ｜ 净改动文件 {r.oss_upstream_diff.net_changed_files} 个
                  </div>
                )}
                {r.agentops_tier_and_checks && (
                  <div className="step-detail">
                    工程卫生：{r.agentops_tier_and_checks.tier} 档 · {r.agentops_tier_and_checks.score} 分
                    {r.agentops_tier_and_checks.readme_vs_runtime_gaps.length > 0 && ` ｜ 偏差：${r.agentops_tier_and_checks.readme_vs_runtime_gaps.join("；")}`}
                  </div>
                )}
              </div>
            ))
          ) : (
            active.repo_audits.map((r, i) => {
              const ux = r.docker_blind_ux_report;
              if (!ux) return <div key={i} className="muted">该候选人无容器盲盒实测记录。</div>;
              return (
                <div key={i} className="step-row">
                  <div className="step-head">
                    <span>容器状态：{ux.boot_status}</span>
                    <span className={`status-tag ${ux.docs_blocked_verified ? "pass" : "blocked"}`}>
                      {ux.docs_blocked_verified ? "已屏蔽文档" : "待核查"}
                    </span>
                  </div>
                  {ux.boot_status === "BOOTED" && (
                    <div style={{ marginTop: 8, display: "grid", gap: 6 }}>
                      {[
                        ["产品动线", ux.journey_score],
                        ["使用逻辑", ux.logic_score],
                        ["界面体验", ux.ux_score],
                        ["异常容错", ux.error_recovery_score],
                        ["流程闭环", ux.completeness_score],
                      ].map(([label, val]) => (
                        <div key={String(label)} style={{ display: "grid", gridTemplateColumns: "80px 1fr 42px", alignItems: "center", gap: 10, fontSize: 12 }}>
                          <span style={{ color: "var(--text-muted)" }}>{label}</span>
                          <div className="bar-track">
                            <div className={`bar-fill ${Number(val) >= 75 ? "ok" : Number(val) < 60 ? "warn" : ""}`} style={{ width: `${Math.min(100, Number(val))}%` }} />
                          </div>
                          <span style={{ textAlign: "right", fontWeight: 700 }}>{val}</span>
                        </div>
                      ))}
                    </div>
                  )}
                  {ux.found_bugs.length > 0 && (
                    <div className="step-detail" style={{ marginTop: 8, color: "var(--danger)" }}>
                      发现问题：{ux.found_bugs.join("；")}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>
      <ModuleDemoBar moduleId="M3" apiBase="/api/m3" />
    </section>
  );
}
