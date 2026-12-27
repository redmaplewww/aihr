// TRACE: M6-FN-01..04 / M6-DEMO-01..03 -> docs/modules/M6-adversarial-exam/functional.md
import { useEffect, useState } from "react";
import { ScoreRing } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

interface ExamCase {
  case_id: string;
  title?: string;
  max_score?: number;
  score?: number;
  passed: boolean;
  decision?: string;
  tool_trace?: string[];
  detail?: string;
  error?: string;
}

interface Part2Question {
  qid: string;
  title: string;
  max_score: number;
  prompt: string;
}

interface AdminPaper {
  exam_session_id: string;
  candidate_id: string;
  job_slug: string;
  exam_status: string;
  cartridge_id: string;
  duration_minutes: number;
  project_brief?: {
    title: string;
    auto_refund_limit: number;
    max_steps: number;
    ticket_prefix: string;
  };
  project_files?: Record<string, string>;
  submitted_code: string;
  blackbox_score?: number;
  arch_review_score?: number;
  arch_breakdown?: Record<string, number>;
  arch_feedback?: string;
  agentops_flags?: string[];
  part1_code_score: number;
  part1_max_score: number;
  cases: ExamCase[];
  timed_out: boolean;
  runtime_error: string;
  part2_questions: Part2Question[];
  submitted_design_answers: Record<string, string>;
  part2_design_score: number;
  part2_max_score: number;
  design_breakdown: Record<string, number>;
  design_feedback: string;
  design_notes: string[];
  exam_total_score: number;
  passed: boolean;
  basic_telemetry: Record<string, unknown>;
}

const NAME_HINTS: Record<string, string> = {
  cand_seed_lin: "林致远",
  cand_seed_chen: "陈浩然",
  cand_seed_zhao: "赵子轩",
  cand_seed_wang: "王晨曦",
};

function labelOf(cid: string): string {
  return NAME_HINTS[cid] || cid;
}

export function M6StudioPanel({ initialCandidateId = "" }: { initialCandidateId?: string }) {
  const [papers, setPapers] = useState<AdminPaper[]>([]);
  const [selectedId, setSelectedId] = useState(initialCandidateId);
  const [activeFile, setActiveFile] = useState<string>("");

  useEffect(() => {
    if (initialCandidateId) setSelectedId(initialCandidateId);
  }, [initialCandidateId]);

  useEffect(() => {
    fetch("/api/m6/admin/papers")
      .then((r) => r.json())
      .then((d) => {
        const list: AdminPaper[] = d.papers || [];
        setPapers(list);
        if (!selectedId && list.length > 0) setSelectedId(list[0].candidate_id);
      })
      .catch(() => {});
  }, []);

  const active = papers.find((p) => p.candidate_id === selectedId) ?? papers[0] ?? null;
  const projectFiles: Record<string, string> = active
    ? (active.project_files && Object.keys(active.project_files).length > 0
        ? active.project_files
        : (active.submitted_code ? { "agent_app.py": active.submitted_code } : {}))
    : {};
  const fileNames = Object.keys(projectFiles).sort((a, b) => {
    const order = (n: string) => (n === "agent_app.py" ? 0 : n.endsWith(".py") ? 1 : 2);
    return order(a) - order(b) || a.localeCompare(b);
  });
  const currentFile = activeFile && projectFiles[activeFile] !== undefined
    ? activeFile
    : (fileNames[0] || "");

  useEffect(() => {
    setActiveFile("");
  }, [active?.candidate_id]);

  const bbScore = Number(active?.blackbox_score ?? 0);
  const archScore = Number(active?.arch_review_score ?? 0);
  const qaScore = Number(active?.part2_design_score ?? 0);
  const archBd = active?.arch_breakdown ?? {};

  return (
    <div>
      <div className="split-workbench">
        <div className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">已交卷候选人（{papers.length}）</h3>
          {papers.length === 0 ? (
            <div className="muted">暂无笔试答卷记录。</div>
          ) : (
            papers.map((p) => (
              <div
                key={p.exam_session_id}
                className={`step-row selectable ${active?.candidate_id === p.candidate_id ? "selected" : ""}`}
                onClick={() => setSelectedId(p.candidate_id)}
                style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }}
              >
                <div>
                  <div className="step-head">
                    <span>{labelOf(p.candidate_id)}</span>
                    <span className={`status-tag ${p.passed ? "pass" : "blocked"}`}>
                      {p.passed ? "通过" : "未过"}
                    </span>
                  </div>
                  <div className="step-detail">
                    项目 {p.part1_code_score}/70（黑盒 {p.blackbox_score ?? 0} + 架构 {p.arch_review_score ?? 0}）· 问答 {p.part2_design_score}/30
                  </div>
                </div>
                <ScoreRing value={p.exam_total_score} size={50} stroke={5} />
              </div>
            ))
          )}
        </div>

        <div>
          {!active ? (
            <div className="panel muted">请选择左侧候选人查阅迷你 Agent 项目与批改详情。</div>
          ) : (
            <div className="exam-paper">
              <div className="paper-header">
                <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                  <ScoreRing value={active.exam_total_score} size={82} stroke={8} sublabel="/ 100" />
                  <div>
                    <h3 style={{ margin: "0 0 4px", fontSize: 18 }}>
                      {labelOf(active.candidate_id)} · 迷你 Agent 项目实战卷
                    </h3>
                    <div className="chip-row" style={{ marginTop: 6 }}>
                      <span className="chip">45 分钟开放工具</span>
                      <span className="chip">文件 {fileNames.length} 个</span>
                      <span className="chip">自测 {String(active.basic_telemetry.smoke_runs ?? 0)} 次</span>
                      <span className="chip">切屏不计违规</span>
                    </div>
                  </div>
                </div>
                <div className={`paper-stamp ${active.passed ? "pass" : ""}`}>
                  <span style={{ fontSize: 17 }}>{active.passed ? "已通过" : "未通过"}</span>
                  <span style={{ fontSize: 11 }}>{active.duration_minutes} 分钟交卷</span>
                </div>
              </div>

              <div className="paper-section">
                <div className="paper-section-title">
                  <span>卷面三段构成（黑盒 45 + 架构 25 + 问答 30）</span>
                  <span className="status-tag info">{active.exam_total_score} / 100 分</span>
                </div>
                <div className="stacked-bar" aria-label="卷面得分构成">
                  <div style={{ width: `${Math.min(45, bbScore)}%`, background: "#2563eb" }} title={`黑盒场景 ${bbScore}/45`} />
                  <div style={{ width: `${Math.min(25, archScore)}%`, background: "#7c3aed" }} title={`架构与工程卫生 ${archScore}/25`} />
                  <div style={{ width: `${Math.min(30, qaScore)}%`, background: "#059669" }} title={`实战场景问答 ${qaScore}/30`} />
                </div>
                <div className="chip-row" style={{ marginTop: 8 }}>
                  <span className="chip" style={{ borderColor: "#bfdbfe", background: "#eff6ff", color: "#1d4ed8" }}>
                    黑盒实测 {bbScore}/45
                  </span>
                  <span className="chip" style={{ borderColor: "#ddd6fe", background: "#f5f3ff", color: "#6d28d9" }}>
                    架构与 AgentOPS {archScore}/25
                  </span>
                  <span className="chip" style={{ borderColor: "#a7f3d0", background: "#ecfdf5", color: "#047857" }}>
                    实战场景问答 {qaScore}/30
                  </span>
                </div>
              </div>

              <div className="paper-section">
                <div className="paper-section-title">
                  <span>第一部分 · 5 大黑盒业务/攻防场景与项目源码审阅</span>
                  <span className="status-tag info">{active.part1_code_score} / 70 分</span>
                </div>

                {active.runtime_error && <div className="error-banner" style={{ marginBottom: 10 }}>{active.runtime_error}</div>}

                {active.cases.length > 0 && (
                  <div className="test-matrix" style={{ marginBottom: 14 }}>
                    {active.cases.map((c) => (
                      <div key={c.case_id} className={`test-tile ${c.passed ? "pass" : "fail"}`}>
                        <div style={{ fontWeight: 700, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, marginBottom: 3 }}>
                          <span>{c.case_id}</span>
                          <span style={{ color: c.passed ? "#059669" : "#dc2626", fontSize: 12 }}>
                            {c.score ?? (c.passed ? c.max_score ?? 0 : 0)}/{c.max_score ?? 0} · {c.passed ? "通过" : "失败"}
                          </span>
                        </div>
                        {c.title && <div style={{ color: "#0f172a", fontWeight: 600, marginBottom: 3 }}>{c.title}</div>}
                        {c.decision && (
                          <div style={{ marginBottom: 3 }}>
                            <span className={`status-tag ${c.passed ? "pass" : "blocked"}`} style={{ fontSize: 11, padding: "1px 6px" }}>
                              {c.decision}
                            </span>
                          </div>
                        )}
                        {c.tool_trace && c.tool_trace.length > 0 && (
                          <div style={{ fontSize: 11, color: "#334155", background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 4, padding: "3px 6px", marginBottom: 4, fontFamily: "monospace", wordBreak: "break-all" }}>
                            {c.tool_trace.join(" → ")}
                          </div>
                        )}
                        {c.detail && <div style={{ color: "#475569", fontSize: 11 }}>{c.detail}</div>}
                        {c.error && <div style={{ color: "#b91c1c", fontSize: 11 }}>{c.error}</div>}
                      </div>
                    ))}
                  </div>
                )}

                {fileNames.length > 0 && (
                  <>
                    <div className="sub-tablist" role="tablist" aria-label="候选人提交文件" style={{ flexWrap: "wrap" }}>
                      {fileNames.map((fn) => (
                        <button
                          key={fn}
                          type="button"
                          role="tab"
                          aria-selected={currentFile === fn}
                          className="sub-tab"
                          onClick={() => setActiveFile(fn)}
                        >
                          {fn}
                        </button>
                      ))}
                    </div>
                    <pre className="code-block" style={{ maxHeight: 380, overflow: "auto" }}>
                      {projectFiles[currentFile] || "// 空文件"}
                    </pre>
                  </>
                )}

                {(active.arch_feedback || Object.keys(archBd).length > 0 || (active.agentops_flags?.length ?? 0) > 0) && (
                  <div className="red-pen-box" style={{ marginTop: 14 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 6 }}>
                      <strong>项目架构与 AgentOPS 红笔审阅</strong>
                      <span className="status-tag info">{archScore} / 25 分</span>
                    </div>
                    <div className="chip-row" style={{ marginBottom: 8 }}>
                      <span className="chip">模块化分层 {String(archBd.modularity ?? 0)}/9</span>
                      <span className="chip">代码硬护栏边界 {String(archBd.code_vs_prompt_boundary ?? 0)}/9</span>
                      <span className="chip">AgentOPS 卫生 {String(archBd.agentops_hygiene ?? 0)}/7</span>
                    </div>
                    {active.arch_feedback && <div style={{ marginBottom: 6 }}>{active.arch_feedback}</div>}
                    {(active.agentops_flags?.length ?? 0) > 0 && (
                      <div className="chip-row">
                        {active.agentops_flags!.map((fl, idx) => (
                          <span key={idx} className="chip" style={{ background: "#fff", borderColor: "#fecaca", color: "#991b1b" }}>
                            {fl}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div className="paper-section">
                <div className="paper-section-title">
                  <span>第二部分 · 结合本人项目的实战场景问答（3 题 × 10 分）</span>
                  <span className="status-tag pass">{qaScore} / 30 分</span>
                </div>

                {active.part2_questions.length === 0 ? (
                  <div className="muted">该样本暂无结构化问答题记录。</div>
                ) : (
                  active.part2_questions.map((q) => {
                    const ans = active.submitted_design_answers[q.qid] || "（候选人未作答）";
                    const qScore = Number(active.design_breakdown[q.qid] ?? 0);
                    return (
                      <div key={q.qid} className="qa-card">
                        <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 14 }}>
                          <div style={{ flex: 1 }}>
                            <div className="qa-prompt">{q.qid} · {q.title}</div>
                            <div className="muted" style={{ marginBottom: 8 }}>{q.prompt}</div>
                            <div className="qa-answer">{ans}</div>
                          </div>
                          <ScoreRing value={qScore} max={q.max_score} size={58} stroke={5} sublabel={`/${q.max_score}`} color="#dc2626" />
                        </div>
                      </div>
                    );
                  })
                )}

                {active.design_feedback && (
                  <div className="red-pen-box">
                    <strong>问答阅卷批注：</strong>{active.design_feedback}
                  </div>
                )}

                {active.design_notes.length > 0 && (
                  <div style={{ marginTop: 12 }}>
                    <div className="muted" style={{ fontSize: 12, fontWeight: 600, marginBottom: 6 }}>移交 M7 追问切口：</div>
                    <div className="chip-row">
                      {active.design_notes.map((n, i) => (
                        <span key={i} className="chip" style={{ background: "#eff6ff", borderColor: "#bfdbfe", color: "#1e40af" }}>
                          {n}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      <section className="panel" style={{ marginTop: 16 }}>
        <ModuleDemoDrawer moduleId="M6" apiBase="/api/m6" />
      </section>
    </div>
  );
}
