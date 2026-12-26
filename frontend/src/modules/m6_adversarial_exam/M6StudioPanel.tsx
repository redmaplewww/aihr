// TRACE: M6-FN-01..04 / M6-DEMO-01..03 -> docs/modules/M6-adversarial-exam/functional.md
import { useEffect, useState } from "react";
import { ScoreRing } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

interface ExamCase {
  case_id: string;
  title?: string;
  passed: boolean;
  detail?: string;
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
  starter_code: string;
  submitted_code: string;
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
  const [codeView, setCodeView] = useState<"split" | "submitted" | "starter">("split");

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
                    代码 {p.part1_code_score}/{p.part1_max_score} · 设计 {p.part2_design_score}/{p.part2_max_score}
                  </div>
                </div>
                <ScoreRing value={p.exam_total_score} size={50} stroke={5} />
              </div>
            ))
          )}
        </div>

        <div>
          {!active ? (
            <div className="panel muted">请选择左侧候选人查阅电子试卷与批改详情。</div>
          ) : (
            <div className="exam-paper">
              <div className="paper-header">
                <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                  <ScoreRing value={active.exam_total_score} size={82} stroke={8} sublabel="/ 100" />
                  <div>
                    <h3 style={{ margin: "0 0 4px", fontSize: 18 }}>
                      {labelOf(active.candidate_id)} · 18 分钟实战笔试卷
                    </h3>
                    <div className="chip-row" style={{ marginTop: 6 }}>
                      <span className="chip">代码修复 {active.part1_code_score}/60</span>
                      <span className="chip">工程短设计 {active.part2_design_score}/40</span>
                      <span className="chip">切屏 {String(active.basic_telemetry.blur_count ?? 0)} 次</span>
                      <span className="chip">最大粘贴 {String(active.basic_telemetry.max_paste_chars ?? 0)} 字</span>
                      <span className="chip">试运行 {String(active.basic_telemetry.smoke_runs ?? 0)} 次</span>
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
                  <span>第一部分 · 代码修复题（agent_tool_runner.py）</span>
                  <span className="status-tag info">{active.part1_code_score} / 60 分</span>
                </div>
                <div className="stacked-bar" style={{ marginBottom: 14 }} aria-label="卷面得分构成">
                  <div style={{ width: `${Math.min(60, active.part1_code_score)}%`, background: "#2563eb" }} title={`代码 ${active.part1_code_score}`} />
                  <div style={{ width: `${Math.min(40, active.part2_design_score)}%`, background: "#059669" }} title={`设计 ${active.part2_design_score}`} />
                </div>

                {active.cases.length > 0 && (
                  <div className="test-matrix">
                    {active.cases.map((c) => (
                      <div key={c.case_id} className={`test-tile ${c.passed ? "pass" : "fail"}`}>
                        <div style={{ fontWeight: 700, display: "flex", justifyContent: "space-between", marginBottom: 2 }}>
                          <span>{c.case_id}</span>
                          <span style={{ color: c.passed ? "#059669" : "#dc2626" }}>
                            {c.passed ? "✓ 通过" : "✗ 失败"}
                          </span>
                        </div>
                        {c.title && <div style={{ color: "#0f172a", marginBottom: 2 }}>{c.title}</div>}
                        {c.detail && <div style={{ color: "#64748b", fontSize: 11 }}>{c.detail}</div>}
                      </div>
                    ))}
                  </div>
                )}

                <div className="sub-tablist" role="tablist" aria-label="代码对照模式">
                  <button type="button" role="tab" aria-selected={codeView === "split"} className="sub-tab" onClick={() => setCodeView("split")}>
                    并排对照
                  </button>
                  <button type="button" role="tab" aria-selected={codeView === "submitted"} className="sub-tab" onClick={() => setCodeView("submitted")}>
                    候选人提交代码
                  </button>
                  <button type="button" role="tab" aria-selected={codeView === "starter"} className="sub-tab" onClick={() => setCodeView("starter")}>
                    原始带缺陷题目
                  </button>
                </div>

                {codeView === "split" ? (
                  <div className="split-2">
                    <div>
                      <div className="muted" style={{ fontSize: 12, fontWeight: 600, marginBottom: 5 }}>原始带缺陷题目</div>
                      <pre className="code-block">{active.starter_code || "// 历史演示样本未保存原始代码"}</pre>
                    </div>
                    <div>
                      <div className="muted" style={{ fontSize: 12, fontWeight: 600, marginBottom: 5 }}>候选人提交代码</div>
                      <pre className="code-block">{active.submitted_code || "// 历史演示样本未保存提交代码"}</pre>
                    </div>
                  </div>
                ) : codeView === "submitted" ? (
                  <pre className="code-block">{active.submitted_code || "// 暂无提交代码"}</pre>
                ) : (
                  <pre className="code-block">{active.starter_code || "// 暂无题目代码"}</pre>
                )}
              </div>

              <div className="paper-section">
                <div className="paper-section-title">
                  <span>第二部分 · 工程短设计与阅卷批注</span>
                  <span className="status-tag pass">{active.part2_design_score} / 40 分</span>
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
                    <strong>阅卷批注：</strong>{active.design_feedback}
                  </div>
                )}

                {active.design_notes.length > 0 && (
                  <div style={{ marginTop: 12 }}>
                    <div className="muted" style={{ fontSize: 12, fontWeight: 600, marginBottom: 6 }}>移交给面试官（M7）的设计要点：</div>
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
