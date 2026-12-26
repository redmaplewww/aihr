// TRACE: M6-FN-01..04 / M6-IMPL-01..04 -> docs/modules/M6-adversarial-exam/functional.md
import { useEffect, useRef, useState } from "react";

interface ExamStartResp {
  exam_session_id: string;
  cartridge_id: string;
  duration_minutes: number;
  remaining_seconds: number;
  starter_code: string;
  part2_questions: Array<{ qid: string; title: string; max_score: number; prompt: string }>;
  exam_status: string;
}

export function ExamPage({ token }: { token: string }) {
  const [session, setSession] = useState<ExamStartResp | null>(null);
  const [code, setCode] = useState("");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [remaining, setRemaining] = useState(18 * 60);
  const [smokeRes, setSmokeRes] = useState<string>("");
  const [graded, setGraded] = useState<{ exam_total_score: number; part1_code_score: number; part2_design_score: number; passed: boolean; exam_status: string } | null>(null);
  const [err, setErr] = useState("");
  const blurCount = useRef(0);
  const maxPaste = useRef(0);

  useEffect(() => {
    fetch(`/api/m6/sessions/${encodeURIComponent(token)}/start`, { method: "POST" })
      .then(async (r) => {
        const body = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(body.detail || `无法进入笔试（HTTP ${r.status}）`);
        return body as ExamStartResp;
      })
      .then((d) => {
        setSession(d);
        setCode(d.starter_code);
        setRemaining(d.remaining_seconds);
      })
      .catch((e: unknown) => setErr(e instanceof Error ? e.message : "加载笔试失败"));

    const onBlur = () => { blurCount.current += 1; };
    window.addEventListener("blur", onBlur);
    return () => window.removeEventListener("blur", onBlur);
  }, [token]);

  useEffect(() => {
    if (!session || graded) return;
    const id = window.setInterval(() => setRemaining((s) => Math.max(0, s - 1)), 1000);
    return () => window.clearInterval(id);
  }, [session, graded]);

  async function handleSmoke() {
    setErr("");
    setSmokeRes("正在安全沙箱运行公开自测...");
    const r = await fetch(`/api/m6/sessions/${encodeURIComponent(token)}/run-smoke`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code, blur_count: blurCount.current, max_paste_chars: maxPaste.current }),
    });
    const b = await r.json().catch(() => ({}));
    if (!r.ok) {
      setErr(b.detail || "运行自测失败");
      setSmokeRes("");
      return;
    }
    setSmokeRes(`公开自测得分：${b.score}/${b.max_score}${b.error ? `（${b.error}）` : ""}`);
  }

  async function handleSubmit() {
    setErr("");
    const r = await fetch(`/api/m6/sessions/${encodeURIComponent(token)}/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        code,
        design_answers: answers,
        blur_count: blurCount.current,
        max_paste_chars: maxPaste.current,
      }),
    });
    const b = await r.json().catch(() => ({}));
    if (!r.ok) {
      setErr(b.detail || "提交答卷失败");
      return;
    }
    setGraded(b);
  }

  const mm = String(Math.floor(remaining / 60)).padStart(2, "0");
  const ss = String(remaining % 60).padStart(2, "0");

  return (
    <div className="studio-shell" style={{ maxWidth: 1040 }}>
      <header className="studio-topbar">
        <h1 className="studio-brand">18 分钟轻量实战笔试</h1>
        <span className="status-tag pass">剩余时间 {mm}:{ss}</span>
      </header>
      {err && <div className="error-banner">{err}</div>}
      {graded ? (
        <section className="panel">
          <h2 className="panel-heading">
            <span>答卷已提交并完成评分</span>
            <span className={`status-tag ${graded.passed ? "pass" : "warn"}`}>{graded.exam_status}</span>
          </h2>
          <p>
            总分：<strong>{graded.exam_total_score} / 100</strong>（代码修复 {graded.part1_code_score}/60，工程短设计 {graded.part2_design_score}/40）。
          </p>
          <p className="muted">感谢完成！无需额外弹窗追问，我们会尽快通过邮件同步后续安排。</p>
        </section>
      ) : (
        session && (
          <>
            <section className="panel">
              <h2 className="panel-heading">
                <span>第 1 题：修复工具执行器 agent_tool_runner.py（60 分 · 建议 10 分钟）</span>
                <button type="button" className="btn-secondary" onClick={handleSmoke}>运行公开自测</button>
              </h2>
              <p className="muted" style={{ marginTop: 0 }}>
                请修复 3 处实际缺陷：① 成功结果按 idempotency_key 幂等缓存防重复调用；② TransientToolError 最多重试 max_retries 次，ValueError 立即返回 error 不重试；③ TimeoutError 标为 status=&quot;error&quot; 且不写入缓存。
              </p>
              <textarea
                className="code-block"
                style={{ width: "100%", minHeight: 320, maxHeight: 520, resize: "vertical" }}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                onPaste={(e) => {
                  const len = e.clipboardData.getData("text").length;
                  if (len > maxPaste.current) maxPaste.current = len;
                }}
              />
              {smokeRes && <div className="cell-card" style={{ marginTop: 10 }}>{smokeRes}</div>}
            </section>
            <section className="panel">
              <h2 className="panel-heading">
                <span>第 2 题：结合本人项目的工程短设计（40 分 · 建议 8 分钟）</span>
              </h2>
              {session.part2_questions.map((q) => (
                <div key={q.qid} className="cell-card" style={{ marginBottom: 10 }}>
                  <div className="step-head" style={{ marginBottom: 4 }}><span>{q.title}</span></div>
                  <p className="muted" style={{ margin: "0 0 8px" }}>{q.prompt}</p>
                  <textarea
                    className="text-input"
                    style={{ width: "100%", minHeight: 84 }}
                    value={answers[q.qid] || ""}
                    onChange={(e) => setAnswers((prev) => ({ ...prev, [q.qid]: e.target.value }))}
                    placeholder="请写 2～3 步具体做法、参数或验收指标（约 80～200 字）"
                  />
                </div>
              ))}
              <button type="button" className="btn-primary" onClick={handleSubmit}>提交答卷</button>
            </section>
          </>
        )
      )}
    </div>
  );
}
