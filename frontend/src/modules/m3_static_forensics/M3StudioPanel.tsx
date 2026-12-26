// TRACE: M3-FN-01..06 / M3-DEMO-01..04 -> docs/modules/M3-static-forensics/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

interface LedgerSummary {
  candidate_id: string;
  job_slug: string;
  analysis_mode: string;
  open_ended_insights: Array<{ title?: string; detail?: string }>;
  observation_candidates: Array<{ summary?: string }>;
  repo_audits: Array<{ repo_url: string; originality_tier: string; docker_blind_ux_report?: { boot_status: string; docs_blocked_verified: boolean } | null }>;
}

export function M3StudioPanel() {
  const [ledgers, setLedgers] = useState<LedgerSummary[]>([]);
  const [tab, setTab] = useState<"llm" | "repo" | "ux">("llm");

  useEffect(() => {
    fetch("/api/m3/ledgers")
      .then((r) => r.json())
      .then((d) => setLedgers(d.ledgers || []))
      .catch(() => {});
  }, []);

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>M3 简历深度查假与实测核验（核心引擎）</span>
        <span className="status-tag mounted">100% LLM 研判 · 禁正则替代 · 盲盒禁读文档</span>
      </h2>
      <div style={{ display: "flex", gap: 8, marginBottom: 12 }} role="tablist">
        <button type="button" role="tab" aria-selected={tab === "llm"} className={tab === "llm" ? "btn-primary" : "btn-secondary"} onClick={() => setTab("llm")}>
          必查五项与自由洞察
        </button>
        <button type="button" role="tab" aria-selected={tab === "repo"} className={tab === "repo" ? "btn-primary" : "btn-secondary"} onClick={() => setTab("repo")}>
          原创提权与开源 Diff
        </button>
        <button type="button" role="tab" aria-selected={tab === "ux"} className={tab === "ux" ? "btn-primary" : "btn-secondary"} onClick={() => setTab("ux")}>
          Docker 盲盒体验报告
        </button>
      </div>
      <div className="cell-card">
        {ledgers.length === 0 ? (
          <div className="muted">
            当前尚无线上取证账本。请点击下方演示剧本，查看「全量 LLM 审查防假降级」「M9 知识库对标」「真实 git diff + 轻量 AgentOPS」与「加固 Docker 盲盒护栏」。
          </div>
        ) : (
          ledgers.map((l) => (
            <div key={l.candidate_id} className="step-row">
              <div className="step-head">
                <span>{l.candidate_id}</span>
                <span className={`status-tag ${l.analysis_mode === "LLM_FULL_REVIEW" ? "pass" : "warn"}`}>{l.analysis_mode}</span>
              </div>
              {tab === "llm" && (
                <div className="step-detail">自由洞察 {l.open_ended_insights.length} 条 ｜ 上报 M10 新线索 {l.observation_candidates.length} 条</div>
              )}
              {tab === "repo" && (
                <div className="step-detail">{l.repo_audits.map((r) => `${r.repo_url || "无公开仓"}：${r.originality_tier}`).join(" ｜ ")}</div>
              )}
              {tab === "ux" && (
                <div className="step-detail">
                  {l.repo_audits.map((r) => `容器状态=${r.docker_blind_ux_report?.boot_status || "未运行"}，禁读文档核验=${r.docker_blind_ux_report?.docs_blocked_verified ? "已验证" : "待查"}`).join(" ｜ ")}
                </div>
              )}
            </div>
          ))
        )}
      </div>
      <ModuleDemoBar moduleId="M3" apiBase="/api/m3" />
    </section>
  );
}
