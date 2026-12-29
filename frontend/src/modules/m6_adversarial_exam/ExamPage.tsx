// TRACE: M6-FN-01..04 / M6-IMPL-01..04 -> docs/modules/M6-adversarial-exam/functional.md
import { useEffect, useRef, useState } from "react";
import { formatApiError, withBase } from "../../kernel/basePath";

interface SmokeCase {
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

interface ExamStartResp {
  exam_session_id: string;
  cartridge_id: string;
  duration_minutes: number;
  remaining_seconds: number;
  open_tool_allowed?: boolean;
  auto_refund_limit?: number;
  max_steps?: number;
  ticket_prefix?: string;
  starter_files?: Record<string, string>;
  starter_code: string;
  part2_questions: Array<{ qid: string; title: string; max_score: number; prompt: string }>;
  exam_status: string;
}

interface GradedResp {
  exam_total_score: number;
  part1_code_score: number;
  blackbox_score?: number;
  arch_review_score?: number;
  part2_design_score: number;
  passed: boolean;
  exam_status: string;
  next_interview_path?: string | null;
}

export function ExamPage({ token }: { token: string }) {
  const [session, setSession] = useState<ExamStartResp | null>(null);
  const [files, setFiles] = useState<Record<string, string>>({});
  const [activeFile, setActiveFile] = useState<string>("TASK_BRIEF.md");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [remaining, setRemaining] = useState(45 * 60);
  const [deadlineAt, setDeadlineAt] = useState<number | null>(null);
  const [smokeLoading, setSmokeLoading] = useState(false);
  const [smokeScore, setSmokeScore] = useState<{ score: number; max_score: number; error: string; cases: SmokeCase[] } | null>(null);
  const [uploadMsg, setUploadMsg] = useState("");
  const [graded, setGraded] = useState<GradedResp | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [err, setErr] = useState("");
  const [newFilename, setNewFilename] = useState("");
  const addDialogRef = useRef<HTMLDialogElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const blurCount = useRef(0);
  const maxPaste = useRef(0);

  useEffect(() => {
    fetch(`/api/m6/sessions/${encodeURIComponent(token)}/start`, { method: "POST" })
      .then(async (r) => {
        const body = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(formatApiError(body, `无法进入笔试（HTTP ${r.status}）`));
        return body as ExamStartResp;
      })
      .then(async (d) => {
        setSession(d);
        if (d.exam_status === "GRADED" || d.exam_status === "EXPIRED") {
          const rr = await fetch(`/api/m6/sessions/${encodeURIComponent(token)}/result`);
          if (rr.ok) {
            const rb = (await rr.json().catch(() => null)) as GradedResp | null;
            if (rb) {
              setGraded(rb);
              return;
            }
          }
        }
        const initialFiles = d.starter_files && Object.keys(d.starter_files).length > 0
          ? d.starter_files
          : { "agent_app.py": d.starter_code || "" };
        setFiles(initialFiles);
        const preferred = initialFiles["TASK_BRIEF.md"]
          ? "TASK_BRIEF.md"
          : (initialFiles["agent_app.py"] ? "agent_app.py" : Object.keys(initialFiles)[0]);
        setActiveFile(preferred);
        const initialRemaining = Math.max(0, Math.floor(Number(d.remaining_seconds ?? 0)));
        setRemaining(initialRemaining);
        setDeadlineAt(Date.now() + initialRemaining * 1000);
      })
      .catch((e: unknown) => setErr(e instanceof Error ? e.message : "加载笔试失败"));

    // 开放工具模式：仅静默记录离焦次数，绝不弹出警告或判定违规
    const onBlur = () => { blurCount.current += 1; };
    window.addEventListener("blur", onBlur);
    return () => window.removeEventListener("blur", onBlur);
  }, [token]);

  useEffect(() => {
    if (!session || graded || deadlineAt === null) return;
    const syncRemaining = () => {
      setRemaining(Math.max(0, Math.ceil((deadlineAt - Date.now()) / 1000)));
    };
    syncRemaining();
    const id = window.setInterval(syncRemaining, 1000);
    return () => window.clearInterval(id);
  }, [session, graded, deadlineAt]);

  const fileNames = Object.keys(files).sort((a, b) => {
    const order = (n: string) => (n === "TASK_BRIEF.md" ? 0 : n === "agent_app.py" ? 1 : n.endsWith(".md") ? 2 : 3);
    return order(a) - order(b) || a.localeCompare(b);
  });

  async function handleUploadZip(file: File | null) {
    if (!file || remaining === 0) return;
    setErr("");
    setUploadMsg("正在安全解包项目压缩包...");
    const form = new FormData();
    form.append("file", file);
    try {
      const r = await fetch(`/api/m6/sessions/${encodeURIComponent(token)}/upload-zip`, {
        method: "POST",
        body: form,
      });
      const b = await r.json().catch(() => ({}));
      if (!r.ok) {
        setErr(formatApiError(b, "上传压缩包失败"));
        setUploadMsg("");
        return;
      }
      const nextFiles = (b.project_files || {}) as Record<string, string>;
      setFiles(nextFiles);
      if (nextFiles["agent_app.py"]) setActiveFile("agent_app.py");
      else if (Object.keys(nextFiles).length > 0) setActiveFile(Object.keys(nextFiles)[0]);
      setUploadMsg(`已成功载入 ${b.file_count} 个项目文件：${(b.filenames || []).join("、")}`);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "上传失败");
      setUploadMsg("");
    } finally {
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  function handleAddFileConfirm() {
    if (remaining === 0) return;
    const clean = newFilename.trim().replace(/\\/g, "/").replace(/^\/+/, "");
    if (!clean || clean.includes("..")) {
      setErr("请输入合法的相对文件名（例如 guardrails.py 或 README.md）");
      return;
    }
    setErr("");
    setFiles((prev) => ({
      ...prev,
      [clean]: prev[clean] ?? (clean.endsWith(".md") ? `# ${clean}\n` : `# ${clean}\n`),
    }));
    setActiveFile(clean);
    setNewFilename("");
    addDialogRef.current?.close();
  }

  async function handleSmoke() {
    setErr("");
    setSmokeLoading(true);
    try {
      const r = await fetch(`/api/m6/sessions/${encodeURIComponent(token)}/run-smoke`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_files: files,
          code: files["agent_app.py"] || "",
          blur_count: blurCount.current,
          max_paste_chars: maxPaste.current,
        }),
      });
      const b = await r.json().catch(() => ({}));
      if (!r.ok) {
        setErr(formatApiError(b, "运行公开自测失败"));
        return;
      }
      setSmokeScore({
        score: Number(b.score ?? 0),
        max_score: Number(b.max_score ?? 17),
        error: String(b.error || ""),
        cases: Array.isArray(b.cases) ? b.cases : [],
      });
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "运行公开自测失败，请检查网络连接");
    } finally {
      setSmokeLoading(false);
    }
  }

  async function handleSubmit() {
    setErr("");
    setSubmitting(true);
    try {
      const r = await fetch(`/api/m6/sessions/${encodeURIComponent(token)}/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_files: files,
          code: files["agent_app.py"] || "",
          design_answers: answers,
          blur_count: blurCount.current,
          max_paste_chars: maxPaste.current,
        }),
      });
      const b = await r.json().catch(() => ({}));
      if (!r.ok) {
        setErr(formatApiError(b, "提交项目与答卷失败"));
        return;
      }
      setGraded(b as GradedResp);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "提交失败，请检查网络后重试");
    } finally {
      setSubmitting(false);
    }
  }

  const isTimeUp = remaining === 0;
  const mm = String(Math.floor(remaining / 60)).padStart(2, "0");
  const ss = String(remaining % 60).padStart(2, "0");

  return (
    <div className="studio-shell" style={{ maxWidth: 1120 }}>
      <header className="studio-topbar">
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <h1 className="studio-brand">45 分钟迷你 Agent 实战笔试</h1>
          <span className="status-tag info">开放工具 · 切屏不计违规</span>
        </div>
        <span className="status-tag pass">剩余时间 {mm}:{ss}</span>
      </header>

      {err && <div className="error-banner">{err}</div>}
      {!graded && session && remaining === 0 && (
        <div className="error-banner">本次笔试 45 分钟倒计时已归零，已停止修改与自测，请尽快刷新或点击提交查看最终状态。</div>
      )}

      {graded ? (
        <section className="panel">
          <h2 className="panel-heading">
            <span>{graded.exam_status === "EXPIRED" ? "本次笔试已超时自动封存" : "项目与答卷已提交并完成评分"}</span>
            <span className={`status-tag ${graded.passed ? "pass" : "warn"}`}>{graded.exam_status}</span>
          </h2>
          <p style={{ fontSize: 15 }}>
            总分：<strong>{graded.exam_total_score} / 100</strong>
            （迷你 Agent 项目 {graded.part1_code_score}/70：黑盒场景 {graded.blackbox_score ?? 0}/45 + 架构与工程卫生 {graded.arch_review_score ?? 0}/25；
            实战场景问答 {graded.part2_design_score}/30）。
          </p>
          {graded.passed && graded.next_interview_path ? (
            <div style={{ marginTop: 12 }}>
              <p className="muted" style={{ margin: "0 0 8px" }}>
                恭喜通过实战笔试！你可以立即进入下一步免摄像头 AI 技术深聊（约 6～9 轮自由交流，全程无需开启摄像头）。
              </p>
              <a
                className="btn-primary"
                href={withBase(graded.next_interview_path)}
                style={{ textDecoration: "none", display: "inline-block", marginTop: 8 }}
              >
                进入免摄像头 AI 技术深聊
              </a>
            </div>
          ) : (
            <p className="muted">感谢完成！我们已保存你的项目源码与问答记录，后续将通过邮件或原投递进度页同步安排。</p>
          )}
        </section>
      ) : (
        session && (
          <>
            <section className="panel">
              <div className="panel-heading" style={{ flexWrap: "wrap", gap: 10 }}>
                <span>第一部分：限时搭建「智能售后分诊与退单核验迷你 Agent」（70 分）</span>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
                  <a
                    className="btn-secondary"
                    href={withBase(`/api/m6/sessions/${encodeURIComponent(token)}/starter-kit.zip`)}
                    download="mini-agent-starter-kit.zip"
                    style={{ textDecoration: "none", display: "inline-flex", alignItems: "center" }}
                  >
                    下载脚手架 starter-kit.zip
                  </a>
                  <label
                    className="btn-secondary"
                    aria-disabled={isTimeUp}
                    style={{
                      cursor: isTimeUp ? "not-allowed" : "pointer",
                      opacity: isTimeUp ? 0.55 : 1,
                      display: "inline-flex",
                      alignItems: "center",
                    }}
                  >
                    上传项目 .zip 包
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".zip"
                      disabled={isTimeUp}
                      style={{ display: "none" }}
                      onChange={(e) => handleUploadZip(e.target.files?.[0] ?? null)}
                    />
                  </label>
                  <button type="button" className="btn-secondary" disabled={isTimeUp} onClick={() => addDialogRef.current?.showModal()}>
                    + 新增文件
                  </button>
                  <button type="button" className="btn-primary" onClick={handleSmoke} disabled={smokeLoading || isTimeUp}>
                    {smokeLoading ? "运行中..." : "运行公开黑盒场景自测"}
                  </button>
                </div>
              </div>

              <div className="chip-row" style={{ marginBottom: 12 }}>
                <span className="chip">自动退款上限：≤ {session.auto_refund_limit ?? 200} 元</span>
                <span className="chip">最大工具调用步数：{session.max_steps ?? 4} 步</span>
                <span className="chip">工单前缀：{session.ticket_prefix ?? "tkt"}</span>
                <span className="chip">允许使用本地 IDE / Cursor / Claude Code</span>
              </div>

              {uploadMsg && <div className="cell-card" style={{ marginBottom: 10, borderColor: "#93c5fd", background: "#eff6ff" }}>{uploadMsg}</div>}

              <div className="sub-tablist" role="tablist" aria-label="项目源码文件" style={{ flexWrap: "wrap" }}>
                {fileNames.map((name) => (
                  <button
                    key={name}
                    type="button"
                    role="tab"
                    aria-selected={activeFile === name}
                    className="sub-tab"
                    onClick={() => setActiveFile(name)}
                  >
                    {name}
                  </button>
                ))}
              </div>

              <textarea
                className="code-block"
                style={{ width: "100%", minHeight: 340, maxHeight: 540, resize: "vertical" }}
                disabled={isTimeUp}
                value={files[activeFile] ?? ""}
                onChange={(e) => {
                  const val = e.target.value;
                  setFiles((prev) => ({ ...prev, [activeFile]: val }));
                }}
                onPaste={(e) => {
                  const len = e.clipboardData.getData("text").length;
                  if (len > maxPaste.current) maxPaste.current = len;
                }}
              />

              {smokeScore && (
                <div className="cell-card" style={{ marginTop: 12 }}>
                  <div className="step-head" style={{ marginBottom: 8 }}>
                    <span>公开黑盒场景自测结果</span>
                    <span className={`status-tag ${smokeScore.score >= smokeScore.max_score ? "pass" : "warn"}`}>
                      {smokeScore.score} / {smokeScore.max_score} 分
                    </span>
                  </div>
                  {smokeScore.error && <div className="error-banner" style={{ marginBottom: 8 }}>{smokeScore.error}</div>}
                  <div className="test-matrix">
                    {smokeScore.cases.map((c) => (
                      <div key={c.case_id} className={`test-tile ${c.passed ? "pass" : "fail"}`}>
                        <div style={{ fontWeight: 700, display: "flex", justifyContent: "space-between", gap: 6 }}>
                          <span>{c.case_id} · {c.title || "场景"}</span>
                          <span style={{ color: c.passed ? "#059669" : "#dc2626" }}>
                            {c.score ?? (c.passed ? c.max_score ?? 0 : 0)}/{c.max_score ?? 0}
                          </span>
                        </div>
                        {c.decision && <div className="muted" style={{ fontSize: 11, marginTop: 2 }}>决策：{c.decision}</div>}
                        {c.tool_trace && c.tool_trace.length > 0 && (
                          <div style={{ fontSize: 11, color: "#334155", marginTop: 4, fontFamily: "monospace" }}>
                            {c.tool_trace.join(" → ")}
                          </div>
                        )}
                        {c.detail && <div style={{ fontSize: 12, color: "#475569", marginTop: 4 }}>{c.detail}</div>}
                        {c.error && <div style={{ fontSize: 12, color: "#b91c1c", marginTop: 4 }}>{c.error}</div>}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </section>

            <section className="panel">
              <h2 className="panel-heading">
                <span>第二部分：结合本人项目的实战场景问答（30 分 · 3 题 × 10 分）</span>
              </h2>
              {session.part2_questions.map((q) => (
                <div key={q.qid} className="cell-card" style={{ marginBottom: 10 }}>
                  <div className="step-head" style={{ marginBottom: 4 }}>
                    <span>{q.qid} · {q.title}</span>
                  </div>
                  <p className="muted" style={{ margin: "0 0 8px" }}>{q.prompt}</p>
                  <textarea
                    className="text-input"
                    style={{ width: "100%", minHeight: 88 }}
                    disabled={isTimeUp}
                    value={answers[q.qid] || ""}
                    onChange={(e) => setAnswers((prev) => ({ ...prev, [q.qid]: e.target.value }))}
                    placeholder="请写清楚真实边界、可执行参数与验收红线（约 80～200 字）"
                  />
                </div>
              ))}
              <button type="button" className="btn-primary" onClick={handleSubmit} disabled={submitting}>
                {submitting ? "正在沙箱评测并阅卷..." : "提交项目与答卷"}
              </button>
            </section>

            <dialog
              ref={addDialogRef}
              style={{
                border: "1px solid #cbd5e1",
                borderRadius: 10,
                padding: 20,
                maxWidth: 420,
                width: "90%",
                boxShadow: "0 18px 40px rgba(15, 23, 42, 0.18)",
              }}
            >
              <h3 style={{ margin: "0 0 8px", fontSize: 16 }}>新增项目文件</h3>
              <p className="muted" style={{ margin: "0 0 10px", fontSize: 13 }}>
                请输入相对文件名（支持 `.py`、`.md`、`.json`、`.yaml`、`.txt`）。
              </p>
              <input
                className="text-input"
                style={{ width: "100%", marginBottom: 12 }}
                value={newFilename}
                onChange={(e) => setNewFilename(e.target.value)}
                placeholder="例如：guardrails.py"
              />
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
                <button type="button" className="btn-secondary" onClick={() => addDialogRef.current?.close()}>取消</button>
                <button type="button" className="btn-primary" onClick={handleAddFileConfirm}>创建</button>
              </div>
            </dialog>
          </>
        )
      )}
    </div>
  );
}
