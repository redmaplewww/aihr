// TRACE: M7-FN-01..04 / M7-IMPL-01..04 -> docs/modules/M7-redblue-interview/functional.md
import { useEffect, useRef, useState } from "react";
import { formatApiError } from "../../kernel/basePath";
import { attachThreeInOneAntiCheat, type GuardReport } from "./AntiCheatGuard";
import { WatermarkedQuestionCanvas } from "./WatermarkedQuestionCanvas";

interface InterviewState {
  interview_session_id: string;
  interview_status: string;
  camera_required: boolean;
  current_question: string;
  turn_count: number;
  focus_violation_level: string;
  watermark_label: string;
  browser_boundary: { statement: string };
  turns: Array<{ turn: number; question: string; answer: string }>;
}

export function InterviewPage({ token }: { token: string }) {
  const [started, setStarted] = useState(false);
  const [starting, setStarting] = useState(false);
  const [state, setState] = useState<InterviewState | null>(null);
  const [answer, setAnswer] = useState("");
  const [sending, setSending] = useState(false);
  const [overlay, setOverlay] = useState<{ locked: boolean; reason: string }>({ locked: false, reason: "" });
  const [err, setErr] = useState("");
  const isComposingRef = useRef(false);

  async function refreshSession() {
    const r = await fetch(`/api/m7/sessions/${encodeURIComponent(token)}`);
    if (!r.ok) return null;
    const body = (await r.json().catch(() => null)) as InterviewState | null;
    if (body) {
      setState(body);
      if (body.interview_status === "COMPLETED") {
        setStarted(true);
        setOverlay({ locked: false, reason: "" });
      }
    }
    return body;
  }

  useEffect(() => {
    refreshSession().catch(() => {});
  }, [token]);

  async function reportEvent(ev: GuardReport) {
    const r = await fetch(`/api/m7/sessions/${encodeURIComponent(token)}/anti-cheat-event`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(ev),
    }).catch(() => null);
    if (!r || !r.ok) return;
    const body = await r.json().catch(() => null);
    if (body?.auto_submitted) {
      await refreshSession().catch(() => {});
    }
  }

  useEffect(() => {
    if (!started || state?.interview_status === "COMPLETED") return;
    return attachThreeInOneAntiCheat(
      (ev) => { reportEvent(ev); },
      (locked, reason) => setOverlay({ locked, reason })
    );
  }, [started, state?.interview_status, token]);

  useEffect(() => {
    if (state?.interview_status === "COMPLETED" && document.fullscreenElement) {
      document.exitFullscreen?.().catch(() => {});
    }
  }, [state?.interview_status]);

  async function handleStart() {
    if (starting) return;
    setStarting(true);
    setErr("");
    // 必须在点击事件同步调用栈内触发全屏，避免等待 5~15s 模型首题后手势激活过期
    const fsPromise = document.documentElement.requestFullscreen?.().catch(() => {});
    try {
      const r = await fetch(`/api/m7/sessions/${encodeURIComponent(token)}/start`, { method: "POST" });
      const body = await r.json().catch(() => ({}));
      if (!r.ok) {
        if (document.fullscreenElement) await document.exitFullscreen?.().catch(() => {});
        throw new Error(formatApiError(body, `无法开始面试（HTTP ${r.status}）`));
      }
      const next = body as InterviewState;
      setState(next);
      setStarted(true);
      await fsPromise;
      if (next.interview_status === "COMPLETED" && document.fullscreenElement) {
        await document.exitFullscreen?.().catch(() => {});
      }
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "启动面试失败");
    } finally {
      setStarting(false);
    }
  }

  async function handleSend() {
    if (!answer.trim() || sending) return;
    setSending(true);
    setErr("");
    try {
      const r = await fetch(`/api/m7/sessions/${encodeURIComponent(token)}/turn`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answer: answer.trim() }),
      });
      const body = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(formatApiError(body, "提交回答失败"));
      setState(body as InterviewState);
      setAnswer("");
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "提交失败");
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="studio-shell" style={{ maxWidth: 860 }}>
      <header className="studio-topbar">
        <h1 className="studio-brand">免摄像头技术深聊</h1>
        {state && (
          <span className="status-tag pass">
            {state.interview_status === "COMPLETED" ? "面试已完成" : `第 ${state.turn_count + 1} 轮`}
          </span>
        )}
      </header>
      {err && <div className="error-banner">{err}</div>}

      {!started && (
        <section className="panel">
          <h2 className="panel-heading"><span>开始前说明（全程无需开启摄像头）</span></h2>
          <p className="muted">
            本环节为免摄像头的自由技术与工程习惯交流（无需写代码或伪代码，约 6～9 轮对话）。进入后将自动切换全屏，禁用网页题面复制，并记录切屏或异常粘贴行为。
          </p>
          <p className="muted" style={{ fontSize: 12 }}>
            提示：受浏览器安全机制限制，纯网页端无法在操作系统层锁死 Alt+Tab，请自觉保持全屏专注。
          </p>
          <button type="button" className="btn-primary" disabled={starting} onClick={handleStart}>
            {starting
              ? "正在开启面试..."
              : state?.interview_status === "IN_PROGRESS" && state.turn_count > 0
                ? `恢复全屏继续面试（已完成 ${state.turn_count} 轮）`
                : "进入全屏并开始"}
          </button>
        </section>
      )}

      {started && state && (
        <>
          {state.turns.map((t) => (
            <div key={t.turn} className="panel" style={{ padding: 12 }}>
              <div className="muted" style={{ marginBottom: 4 }}>第 {t.turn} 轮提问：{t.question}</div>
              <div style={{ fontSize: 14 }}>你的回答：{t.answer}</div>
            </div>
          ))}
          <section className="panel">
            <WatermarkedQuestionCanvas text={state.current_question} watermarkLabel={state.watermark_label} />
            {state.interview_status !== "COMPLETED" && (
              <div style={{ marginTop: 12, display: "grid", gap: 10 }}>
                <textarea
                  className="text-input"
                  style={{ width: "100%", minHeight: 110 }}
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  onCompositionStart={() => { isComposingRef.current = true; }}
                  onCompositionEnd={() => { isComposingRef.current = false; }}
                  onBeforeInput={(e) => {
                    const ie = e.nativeEvent as InputEvent;
                    if (!isComposingRef.current && ie.data && ie.data.length >= 40) {
                      reportEvent({ event_type: "IME_ANOMALY", detail: `非拼写态单次注入 ${ie.data.length} 字` });
                    }
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && !e.nativeEvent.isComposing) {
                      handleSend();
                    }
                  }}
                  placeholder="自然聊聊你的设计思路、取舍原因或日常习惯（Ctrl+Enter 发送）"
                />
                <div style={{ display: "flex", gap: 10 }}>
                  <button type="button" className="btn-primary" disabled={sending} onClick={handleSend}>
                    {sending ? "发送中..." : "发送回答"}
                  </button>
                </div>
              </div>
            )}
          </section>
        </>
      )}

      {overlay.locked && state?.interview_status !== "COMPLETED" && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.92)",
            color: "#fff",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            gap: 16,
            zIndex: 9999,
            padding: 24,
            textAlign: "center",
          }}
        >
          <h2 style={{ margin: 0 }}>{overlay.reason}</h2>
          <button
            type="button"
            className="btn-primary"
            onClick={async () => {
              await document.documentElement.requestFullscreen?.().catch(() => {});
              setOverlay({ locked: false, reason: "" });
            }}
          >
            恢复全屏继续
          </button>
        </div>
      )}
    </div>
  );
}
