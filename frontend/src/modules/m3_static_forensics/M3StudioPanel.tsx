// TRACE: M3-FN-01..06 / M3-DEMO-01..04 -> docs/modules/M3-static-forensics/functional.md
import { useEffect, useState } from "react";
import { RadarChart, ScoreRing } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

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
  repo_audits: Array<{
    repo_url: string;
    originality_tier: string;
    oss_upstream_diff?: { upstream_repo: string; net_changed_files: number; diff_summary: string; llm_contribution_assessment?: string } | null;
    agentops_tier_and_checks?: {
      tier: string;
      score: number;
      triggered_checks?: Array<{ check_id: string; title: string; passed: boolean; detail: string }>;
      readme_vs_runtime_gaps: string[];
    } | null;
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
    git_forensics?: {
      has_git_history?: boolean;
      commit_count?: number;
      unique_author_count?: number;
      dominant_author_ratio?: number;
      active_days?: number;
      first_commit_date?: string;
      last_commit_date?: string;
      span_days?: number;
      fix_or_test_commits?: number;
      bulk_dump_suspected?: boolean;
      multi_author_upstream_trace?: boolean;
      clone_status?: string;
      llm_contribution_assessment?: string;
    };
  }>;
}

interface BackgroundAlignmentView {
  overall_verdict?: string;
  score?: number;
  career_stage_vs_role?: string;
  business_soil_vs_tech_metrics?: string;
  timeline_and_git_calendar?: string;
  skill_trajectory_continuity?: string;
  reasoning?: string;
}

const BG_VERDICT_LABELS: Record<string, string> = {
  COHERENT: "背景与项目自洽",
  OVERSTATED_SCOPE: "角色权限越级疑点",
  CONTEXT_MISMATCH: "业务基建与指标错配",
  TIMELINE_CONFLICT: "时间轴与 Git 日历冲突",
};

const FIVE_LABELS: Array<[string, string]> = [
  ["metric_plausibility", "指标合理性"],
  ["engineering_ownership", "工程亲历感"],
  ["timeline_consistency", "时间线自洽"],
  ["template_and_similarity", "反模板程度"],
  ["role_depth_alignment", "岗位匹配度"],
];

const ORIG_LABELS: Record<string, string> = {
  ORIGINAL_PERSONAL_TOY: "个人自研小工具（已提权）",
  ORIGINAL_FULL_PROJECT: "完整原创项目（已提权）",
  OSS_COSMETIC_FORK: "开源套壳/轻改（已降权）",
  OSS_SUBSTANTIVE_CONTRIBUTION: "开源实质贡献",
  NO_PUBLIC_REPO: "无公开仓库",
};

const NAME_HINTS: Record<string, string> = {
  cand_seed_lin: "林致远",
  cand_seed_chen: "陈浩然",
  cand_seed_zhao: "赵子轩",
  cand_seed_wang: "王晨曦",
  cand_seed_wu: "吴明",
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
      setMsg(`已完成 ${NAME_HINTS[cid] || cid} 的实时模型深度审查（${body.analysis_mode}）`);
      setSelectedId(cid);
      await refresh();
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "实时审查失败");
    } finally {
      setRunningId("");
    }
  }

  const active = ledgers.find((l) => l.candidate_id === selectedId) ?? ledgers[0] ?? null;

  const fiveAxes = FIVE_LABELS.map(([k, label]) => {
    const it = active?.mandatory_five_reviews[k] as FiveCheckItem | undefined;
    return { label, value: Number(it?.score ?? 0) };
  });

  return (
    <div>
      {err && <div className="error-banner">{err}</div>}
      {msg && <div className="ok-banner">{msg}</div>}

      <div className="split-workbench">
        <div className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">已审查候选人（{ledgers.length}）</h3>
          {ledgers.map((l) => (
            <div
              key={l.candidate_id}
              className={`step-row selectable ${active?.candidate_id === l.candidate_id ? "selected" : ""}`}
              onClick={() => setSelectedId(l.candidate_id)}
            >
              <div className="step-head">
                <span>{NAME_HINTS[l.candidate_id] || l.candidate_id}</span>
                <span className={`status-tag ${l.analysis_mode === "LLM_FULL_REVIEW" ? "pass" : "warn"}`}>
                  {l.analysis_mode === "LLM_FULL_REVIEW" ? "LLM 已审" : "待重试"}
                </span>
              </div>
              <div className="step-detail">
                自由洞察 {l.open_ended_insights.length} · 进化线索 {l.observation_candidates.length}
              </div>
            </div>
          ))}
        </div>

        <div className="panel" style={{ marginBottom: 0 }}>
          <div className="panel-heading">
            <span>{active ? `${NAME_HINTS[active.candidate_id] || active.candidate_id} · 深度审查报告` : "深度审查报告"}</span>
            {active && (
              <button
                type="button"
                className="btn-primary btn-sm"
                disabled={runningId === active.candidate_id}
                onClick={() => handleInspect(active.candidate_id)}
              >
                {runningId === active.candidate_id ? "模型深度审查中..." : "用当前模型重新审查"}
              </button>
            )}
          </div>

          <div className="sub-tablist" role="tablist" aria-label="审查维度">
            <button type="button" role="tab" aria-selected={tab === "llm"} className="sub-tab" onClick={() => setTab("llm")}>
              五项审查雷达与洞察
            </button>
            <button type="button" role="tab" aria-selected={tab === "repo"} className="sub-tab" onClick={() => setTab("repo")}>
              原创度 / Diff / AgentOPS
            </button>
            <button type="button" role="tab" aria-selected={tab === "ux"} className="sub-tab" onClick={() => setTab("ux")}>
              Docker 盲盒用户体验
            </button>
          </div>

          {!active ? (
            <div className="muted">暂无审查记录。</div>
          ) : tab === "llm" ? (
            <div className="split-radar">
              <div className="cell-card">
                <h4 className="cell-title">必查五项雷达</h4>
                <RadarChart axes={fiveAxes} size={250} color="#2563eb" ariaLabel="M3 必查五项得分雷达图" />
              </div>
              <div>
                {FIVE_LABELS.map(([key, label]) => {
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
                        <div className="step-detail" style={{ color: "var(--text-soft)" }}>原文引证：「{item.evidence_quote}」</div>
                      )}
                    </div>
                  );
                })}
                {(() => {
                  const bg = active.mandatory_five_reviews["_background_project_alignment"] as BackgroundAlignmentView | undefined;
                  if (!bg || !bg.overall_verdict) return null;
                  const isOk = bg.overall_verdict === "COHERENT";
                  return (
                    <div className="step-row" style={{ marginTop: 10 }}>
                      <div className="step-head">
                        <span>项目 × 脱敏背景五维对应</span>
                        <span className={`status-tag ${isOk ? "pass" : "warn"}`}>
                          {BG_VERDICT_LABELS[bg.overall_verdict] || bg.overall_verdict}
                          {bg.score != null ? ` · ${bg.score}` : ""}
                        </span>
                      </div>
                      {bg.reasoning && <div className="step-detail">{bg.reasoning}</div>}
                      {bg.career_stage_vs_role && <div className="step-detail">资历与角色：{bg.career_stage_vs_role}</div>}
                      {bg.business_soil_vs_tech_metrics && <div className="step-detail">场景与指标：{bg.business_soil_vs_tech_metrics}</div>}
                      {bg.timeline_and_git_calendar && <div className="step-detail">时间与提交：{bg.timeline_and_git_calendar}</div>}
                    </div>
                  );
                })()}
                {active.open_ended_insights.length > 0 && (
                  <div style={{ marginTop: 12 }}>
                    <h4 className="cell-title">自由洞察（不封顶思考）</h4>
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
            </div>
          ) : tab === "repo" ? (
            active.repo_audits.map((r, i) => (
              <div key={i} className="cell-card white" style={{ marginBottom: 12 }}>
                <div className="step-head" style={{ marginBottom: 10 }}>
                  <span>{r.repo_url || "未提供公开代码仓"}</span>
                  <span className={`status-tag ${r.originality_tier.startsWith("ORIGINAL") ? "pass" : r.originality_tier === "OSS_COSMETIC_FORK" ? "blocked" : "info"}`}>
                    {ORIG_LABELS[r.originality_tier] || r.originality_tier}
                  </span>
                </div>
                {r.git_forensics && r.git_forensics.has_git_history && (
                  <div className="cell-card" style={{ marginBottom: 12 }}>
                    <div className="step-head" style={{ marginBottom: 6 }}>
                      <span>Git 演进轨迹（共 {r.git_forensics.commit_count ?? 0} 次提交 · 活跃 {r.git_forensics.active_days ?? 0} 天）</span>
                      <span className={`status-tag ${r.git_forensics.bulk_dump_suspected || r.git_forensics.multi_author_upstream_trace ? "warn" : "pass"}`}>
                        {r.git_forensics.bulk_dump_suspected
                          ? "疑似单次突击搬运"
                          : r.git_forensics.multi_author_upstream_trace
                          ? "含多人上游历史痕迹"
                          : `主作者占比 ${Math.round((r.git_forensics.dominant_author_ratio ?? 1) * 100)}%`}
                      </span>
                    </div>
                    <div className="step-detail">
                      时间区间：{r.git_forensics.first_commit_date || "—"} 至 {r.git_forensics.last_commit_date || "—"}（跨度 {r.git_forensics.span_days ?? 0} 天，修复/单测类提交 {r.git_forensics.fix_or_test_commits ?? 0} 次）
                    </div>
                    {r.git_forensics.llm_contribution_assessment && !r.oss_upstream_diff && (
                      <div className="step-detail" style={{ marginTop: 4 }}>{r.git_forensics.llm_contribution_assessment}</div>
                    )}
                  </div>
                )}
                {r.oss_upstream_diff && (
                  <div className="cell-card" style={{ marginBottom: 12 }}>
                    <div className="step-head" style={{ marginBottom: 6 }}>
                      <span>上游开源 Diff：{r.oss_upstream_diff.upstream_repo}</span>
                      <span className="status-tag warn">净改动 {r.oss_upstream_diff.net_changed_files} 个文件</span>
                    </div>
                    <pre className="code-block" style={{ maxHeight: 160 }}>{r.oss_upstream_diff.diff_summary}</pre>
                    {r.oss_upstream_diff.llm_contribution_assessment && (
                      <div className="step-detail" style={{ marginTop: 6 }}>{r.oss_upstream_diff.llm_contribution_assessment}</div>
                    )}
                  </div>
                )}
                {r.agentops_tier_and_checks && (
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 10 }}>
                      <ScoreRing value={r.agentops_tier_and_checks.score} size={58} stroke={6} label="卫生分" />
                      <div>
                        <div style={{ fontWeight: 700, fontSize: 13.5 }}>AgentOPS 分级体检（{r.agentops_tier_and_checks.tier} 档）</div>
                        {r.agentops_tier_and_checks.readme_vs_runtime_gaps.length > 0 && (
                          <div style={{ color: "var(--danger)", fontSize: 12 }}>
                            文档与实测偏差：{r.agentops_tier_and_checks.readme_vs_runtime_gaps.join("；")}
                          </div>
                        )}
                      </div>
                    </div>
                    {r.agentops_tier_and_checks.triggered_checks && (
                      <div className="test-matrix">
                        {r.agentops_tier_and_checks.triggered_checks.map((ck) => (
                          <div key={ck.check_id} className={`test-tile ${ck.passed ? "pass" : "fail"}`}>
                            <div style={{ fontWeight: 700, display: "flex", justifyContent: "space-between" }}>
                              <span>{ck.check_id}</span>
                              <span>{ck.passed ? "✓" : "✗"}</span>
                            </div>
                            <div>{ck.title}</div>
                            <div style={{ color: "#64748b", fontSize: 11 }}>{ck.detail}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))
          ) : (
            active.repo_audits.map((r, i) => {
              const ux = r.docker_blind_ux_report;
              if (!ux) return <div key={i} className="muted">该候选人无容器盲盒实测记录。</div>;
              return (
                <div key={i} className="split-radar">
                  <div className="cell-card">
                    <h4 className="cell-title">盲盒五维体验雷达</h4>
                    <RadarChart
                      size={250}
                      color="#059669"
                      axes={[
                        { label: "产品动线", value: ux.journey_score },
                        { label: "使用逻辑", value: ux.logic_score },
                        { label: "界面体验", value: ux.ux_score },
                        { label: "异常容错", value: ux.error_recovery_score },
                        { label: "流程闭环", value: ux.completeness_score },
                      ]}
                    />
                  </div>
                  <div className="cell-card">
                    <div className="step-head" style={{ marginBottom: 10 }}>
                      <span>容器运行状态：{ux.boot_status}</span>
                      <span className={`status-tag ${ux.docs_blocked_verified ? "pass" : "blocked"}`}>
                        {ux.docs_blocked_verified ? "已严格屏蔽文档与源码" : "待核查"}
                      </span>
                    </div>
                    {ux.found_bugs.length > 0 ? (
                      <div className="red-pen-box">
                        <strong>用户实测发现的问题：</strong>
                        <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                          {ux.found_bugs.map((b, bi) => <li key={bi}>{b}</li>)}
                        </ul>
                      </div>
                    ) : (
                      <div className="ok-banner">首次黑盒用户操作流畅，未发现严重阻塞缺陷。</div>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      <section className="panel" style={{ marginTop: 16 }}>
        <ModuleDemoDrawer moduleId="M3" apiBase="/api/m3" />
      </section>
    </div>
  );
}
