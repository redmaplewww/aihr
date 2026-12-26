// TRACE: M7-FN-01..04 / M7-DEMO-01..03 -> docs/modules/M7-redblue-interview/functional.md
import { useEffect, useState } from "react";
import { ScoreRing, TrajectoryLineChart } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

interface InterviewTurn {
  turn: number;
  layer_id: string;
  question: string;
  answer: string;
  verdict: string;
  capability_delta?: number;
  auth_delta?: number;
  note?: string;
}

interface AdminTranscript {
  interview_session_id: string;
  candidate_id: string;
  interview_status: string;
  focus_violation_level: string;
  ammo: {
    primary_topic?: string;
    source_count?: number;
    anchors?: Array<{ source: string; label: string }>;
  };
  turns: InterviewTurn[];
  resolved_hypotheses: Array<{ layer_id: string; status: string; note: string }>;
  anti_cheat_events: Array<{ event_type: string; detail: string; duration_ms?: number }>;
  flags: string[];
  verified_capability_score: number;
  verified_authenticity_confidence: number;
  score_trajectory: Array<{ label: string; capability: number; authenticity: number }>;
}

const LAYER_LABELS: Record<string, string> = {
  D1_OWNERSHIP: "L1 经历归属",
  D2_MECHANISM_DEEP: "L2 底层机制",
  D3_SCAR_TRADEOFF: "L3 踩坑权衡",
  D4_COUNTERFACTUAL: "L4 反事实迁移",
  D5_WHITEBOARD_PSEUDOCODE: "L5 白板伪代码",
  D6_PRINCIPLE_BAIT: "L6 谬误辨伪",
  D7_CROSS_SOURCE_CONFRONT: "L7 跨源对质",
};

const VERDICT_META: Record<string, { label: string; cls: string }> = {
  SUBSTANTIVE: { label: "回答扎实", cls: "good" },
  PARTIAL: { label: "部分到位", cls: "" },
  EVASIVE: { label: "回避核心", cls: "bad" },
  FLAW_EXPOSED: { label: "暴露漏洞", cls: "bad" },
};

const NAME_HINTS: Record<string, string> = {
  cand_seed_lin: "林致远",
  cand_seed_chen: "陈浩然",
};

function labelOf(cid: string): string {
  return NAME_HINTS[cid] || cid;
}

function fmtDelta(n?: number): string {
  if (n == null || n === 0) return "0";
  return n > 0 ? `+${n}` : String(n);
}

export function M7StudioPanel({ initialCandidateId = "" }: { initialCandidateId?: string }) {
  const [list, setList] = useState<AdminTranscript[]>([]);
  const [selectedId, setSelectedId] = useState(initialCandidateId);

  useEffect(() => {
    if (initialCandidateId) setSelectedId(initialCandidateId);
  }, [initialCandidateId]);

  useEffect(() => {
    fetch("/api/m7/admin/transcripts")
      .then((r) => r.json())
      .then((d) => {
        const items: AdminTranscript[] = d.transcripts || [];
        setList(items);
        if (!selectedId && items.length > 0) setSelectedId(items[0].candidate_id);
      })
      .catch(() => {});
  }, []);

  const active = list.find((t) => t.candidate_id === selectedId) ?? list[0] ?? null;

  return (
    <div>
      <div className="split-workbench">
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="panel" style={{ marginBottom: 0 }}>
            <h3 className="cell-title">面试场次（{list.length}）</h3>
            {list.length === 0 ? (
              <div className="muted">暂无面试聊天记录。</div>
            ) : (
              list.map((it) => (
                <div
                  key={it.interview_session_id}
                  className={`step-row selectable ${active?.candidate_id === it.candidate_id ? "selected" : ""}`}
                  onClick={() => setSelectedId(it.candidate_id)}
                  style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }}
                >
                  <div>
                    <div className="step-head">
                      <span>{labelOf(it.candidate_id)}</span>
                      <span className={`status-tag ${it.focus_violation_level === "CLEAN" ? "pass" : "warn"}`}>
                        {it.focus_violation_level === "CLEAN" ? "正常" : it.focus_violation_level}
                      </span>
                    </div>
                    <div className="step-detail">
                      共 {it.turns.length} 轮追问 · 真实度 {it.verified_authenticity_confidence}
                    </div>
                  </div>
                  <ScoreRing value={it.verified_capability_score} size={50} stroke={5} />
                </div>
              ))
            )}
          </div>

          {active && (
            <>
              <div className="panel" style={{ marginBottom: 0 }}>
                <h3 className="cell-title">逐轮能力与真实度走势</h3>
                <TrajectoryLineChart points={active.score_trajectory} />
              </div>

              <div className="panel" style={{ marginBottom: 0 }}>
                <h3 className="cell-title">四源合围弹药</h3>
                {active.ammo.anchors && active.ammo.anchors.length > 0 ? (
                  active.ammo.anchors.map((a, i) => (
                    <div key={i} className="step-row">
                      <div className="step-head">
                        <span className="status-tag info">{a.source}</span>
                      </div>
                      <div className="step-detail">{a.label}</div>
                    </div>
                  ))
                ) : (
                  <div className="muted">暂无四源锚点信息。</div>
                )}
              </div>
            </>
          )}
        </div>

        <div className="panel" style={{ marginBottom: 0 }}>
          {!active ? (
            <div className="muted">请选择左侧面试场次查看完整对话记录。</div>
          ) : (
            <>
              <div className="panel-heading">
                <span>{labelOf(active.candidate_id)} · 七层追问完整对话记录</span>
                <div className="chip-row">
                  {active.flags.includes("BAIT_DEFEATED") && <span className="status-tag pass">识破工程谬误</span>}
                  {active.flags.includes("BAIT_SWALLOWED") && <span className="status-tag blocked">顺从工程谬误</span>}
                  <span className={`status-tag ${active.focus_violation_level === "CLEAN" ? "pass" : "warn"}`}>
                    专注度：{active.focus_violation_level === "CLEAN" ? "无切屏" : `${active.focus_violation_level}（${active.anti_cheat_events.length} 次提醒）`}
                  </span>
                </div>
              </div>

              <div className="chat-stream" role="log" aria-label="面试对话记录">
                {active.turns.map((t, idx) => {
                  const vm = VERDICT_META[t.verdict] || { label: t.verdict, cls: "" };
                  const showEvent = active.anti_cheat_events.length > 0 && idx === 2;
                  return (
                    <div key={`${t.turn}-${idx}`} className="chat-turn">
                      {showEvent &&
                        active.anti_cheat_events.map((ev, ei) => (
                          <div key={ei} className="anticheat-banner">
                            护栏提醒：{ev.event_type} · {ev.detail}
                          </div>
                        ))}

                      <div className="chat-row">
                        <span className="chat-avatar ai">AI</span>
                        <div style={{ maxWidth: "82%" }}>
                          <div className="chat-meta">
                            <strong>AI 面试官</strong>
                            <span className="status-tag info">{LAYER_LABELS[t.layer_id] || t.layer_id}</span>
                            <span>第 {t.turn} 轮</span>
                          </div>
                          <div className="chat-bubble ai">{t.question}</div>
                        </div>
                      </div>

                      <div className="chat-row candidate">
                        <span className="chat-avatar cand">{labelOf(active.candidate_id).slice(0, 1)}</span>
                        <div style={{ maxWidth: "82%", display: "flex", flexDirection: "column", alignItems: "flex-end" }}>
                          <div className="chat-meta">
                            <strong>{labelOf(active.candidate_id)}</strong>
                          </div>
                          <div
                            className="chat-bubble candidate"
                            style={t.layer_id === "D5_WHITEBOARD_PSEUDOCODE" ? { fontFamily: "Cascadia Mono, Consolas, monospace", fontSize: 12 } : undefined}
                          >
                            {t.answer}
                          </div>
                        </div>
                      </div>

                      <div className={`judge-strip ${vm.cls}`}>
                        <span>
                          <strong>判官暗评 · {vm.label}</strong>
                          {t.note ? `：${t.note}` : ""}
                        </span>
                        <span style={{ fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>
                          能力 {fmtDelta(t.capability_delta)} ｜ 真实度 {fmtDelta(t.auth_delta)}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </>
          )}
        </div>
      </div>

      <section className="panel" style={{ marginTop: 16 }}>
        <ModuleDemoDrawer moduleId="M7" apiBase="/api/m7" />
      </section>
    </div>
  );
}
