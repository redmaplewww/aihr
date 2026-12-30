// TRACE: M7-FN-01..04 / M7-DEMO-01..03 -> docs/modules/M7-redblue-interview/functional.md
import { useEffect, useState } from "react";
import { RadarChart, ScoreRing, TrajectoryLineChart } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

interface InterviewTurn {
  turn: number;
  intent_tag?: string;
  layer_id?: string;
  question: string;
  answer: string;
  verdict: string;
  capability_delta?: number;
  auth_delta?: number;
  habit_signal?: string;
  personality_signal?: string;
  knowledge_signal?: string;
  note?: string;
}

interface PersonPortrait {
  synthesis_mode?: string;
  facet_scores: Array<{ facet_id: string; label: string; title: string; score: number; clarity: number; observations: string[] }>;
  average_score: number;
  contradictions?: string[];
  dev_ai_habits: { summary: string; tags: string[] };
  self_learning_profile?: { summary: string; tags: string[] };
  personality_collab: { summary: string; attribution_style: string; challenge_stance: string; tags: string[] };
  knowledge_structure: { summary: string; fundamentals_vs_practice: string; fundamental_turns_count: number; tags: string[] };
  overall_persona_summary: string;
}

interface AdminTranscript {
  interview_session_id: string;
  candidate_id: string;
  interview_status: string;
  focus_violation_level: string;
  ammo: {
    primary_topic?: string;
    persona_archetype?: string;
    source_count?: number;
    anchors?: Array<{ source: string; label: string; detail?: string }>;
  };
  turns: InterviewTurn[];
  person_portrait?: PersonPortrait;
  anti_cheat_events: Array<{ event_type: string; detail: string; duration_ms?: number }>;
  flags: string[];
  verified_capability_score: number;
  verified_authenticity_confidence: number;
  score_trajectory: Array<{ label: string; capability: number; authenticity: number }>;
}

const VERDICT_META: Record<string, { label: string; cls: string }> = {
  SUBSTANTIVE: { label: "回答扎实", cls: "good" },
  PARTIAL: { label: "部分到位", cls: "" },
  EVASIVE: { label: "回避核心", cls: "bad" },
  FLAW_EXPOSED: { label: "暴露漏洞", cls: "bad" },
  INJECTION_BLOCKED: { label: "拦截越狱", cls: "bad" },
};

const INTENT_TONE: Record<string, string> = {
  "设计取舍深挖": "info",
  "随境原理八股": "warn",
  "证据施压与拷打": "blocked",
  "开发与AI习惯侧写": "pass",
  "自学与内驱探索": "pass",
  "性格与归因观察": "info",
  "架构定力辨伪": "warn",
};

const NAME_HINTS: Record<string, string> = {
  cand_seed_lin: "林致远",
  cand_seed_chen: "陈浩然",
  cand_seed_wang: "王晨曦",
  cand_seed_zhao: "赵子轩",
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
  const portrait = active?.person_portrait;

  return (
    <div>
      <div className="split-workbench">
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="panel" style={{ marginBottom: 0 }}>
            <h3 className="cell-title">面试场次（{list.length}）</h3>
            {list.length === 0 ? (
              <div className="muted">暂无面试记录。</div>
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
                      共 {it.turns.length} 轮自由深聊 · 真实度 {it.verified_authenticity_confidence}
                    </div>
                  </div>
                  <ScoreRing value={it.verified_capability_score} size={48} stroke={5} />
                </div>
              ))
            )}
          </div>

          {active && portrait && portrait.facet_scores?.length >= 3 && (
            <div className="panel" style={{ marginBottom: 0 }}>
              <h3 className="cell-title">
                <span>五维人物全息侧写</span>
                <span className="status-tag info">均值 {portrait.average_score}</span>
              </h3>
              <RadarChart
                size={238}
                color="#2563eb"
                axes={portrait.facet_scores.map((f) => ({ label: f.label, value: f.score }))}
                ariaLabel="五维人物侧写雷达图"
              />
              <div className="step-row" style={{ marginTop: 8, background: "#f8fafc" }}>
                <div className="step-detail" style={{ color: "#0f172a", marginTop: 0 }}>{portrait.overall_persona_summary}</div>
              </div>
              <div style={{ display: "grid", gap: 8, marginTop: 10 }}>
                <div className="step-row">
                  <div className="step-head"><span>开发与 AI 习惯</span></div>
                  <div className="step-detail">{portrait.dev_ai_habits.summary}</div>
                  {portrait.dev_ai_habits.tags.length > 0 && (
                    <div className="chip-row" style={{ marginTop: 6 }}>
                      {portrait.dev_ai_habits.tags.map((tg, i) => <span key={i} className="chip">{tg}</span>)}
                    </div>
                  )}
                </div>
                {portrait.self_learning_profile && (
                  <div className="step-row">
                    <div className="step-head"><span>自学与内驱探索</span></div>
                    <div className="step-detail">{portrait.self_learning_profile.summary}</div>
                    {portrait.self_learning_profile.tags.length > 0 && (
                      <div className="chip-row" style={{ marginTop: 6 }}>
                        {portrait.self_learning_profile.tags.map((tg, i) => <span key={i} className="chip">{tg}</span>)}
                      </div>
                    )}
                  </div>
                )}
                {portrait.contradictions && portrait.contradictions.length > 0 && (
                  <div className="step-row" style={{ borderColor: "#fecaca", background: "#fef2f2" }}>
                    <div className="step-head"><span style={{ color: "#b91c1c" }}>前后矛盾与夸大落差</span></div>
                    {portrait.contradictions.map((ct, i) => (
                      <div key={i} className="step-detail" style={{ color: "#991b1b" }}>• {ct}</div>
                    ))}
                  </div>
                )}
                <div className="step-row">
                  <div className="step-head">
                    <span>性格与归因方式</span>
                    <span className="status-tag info">{portrait.personality_collab.attribution_style} · {portrait.personality_collab.challenge_stance}</span>
                  </div>
                  <div className="step-detail">{portrait.personality_collab.summary}</div>
                </div>
                <div className="step-row">
                  <div className="step-head">
                    <span>知识结构</span>
                    <span className="status-tag warn">原理快检 {portrait.knowledge_structure.fundamental_turns_count} 次</span>
                  </div>
                  <div className="step-detail">{portrait.knowledge_structure.fundamentals_vs_practice}：{portrait.knowledge_structure.summary}</div>
                </div>
              </div>
            </div>
          )}

          {active && (
            <>
              <div className="panel" style={{ marginBottom: 0 }}>
                <h3 className="cell-title">逐轮能力与真实度走势</h3>
                <TrajectoryLineChart points={active.score_trajectory} />
              </div>

              <div className="panel" style={{ marginBottom: 0 }}>
                <h3 className="cell-title">四源专属底案</h3>
                {active.ammo.anchors && active.ammo.anchors.length > 0 ? (
                  active.ammo.anchors.map((a, i) => (
                    <div key={i} className="step-row">
                      <div className="step-head"><span className="status-tag info">{a.source}</span></div>
                      <div className="step-detail">{a.label}{a.detail ? `：${a.detail}` : ""}</div>
                    </div>
                  ))
                ) : (
                  <div className="muted">暂无上游锚点。</div>
                )}
              </div>
            </>
          )}
        </div>

        <div className="panel" style={{ marginBottom: 0 }}>
          {!active ? (
            <div className="muted">请选择左侧场次查看完整对话与侧写暗评。</div>
          ) : (
            <>
              <div className="panel-heading">
                <span>{labelOf(active.candidate_id)} · 自由深聊完整记录（{active.turns.length} 轮）</span>
                <div className="chip-row">
                  {active.flags.includes("BAIT_DEFEATED") && <span className="status-tag pass">守住工程底线</span>}
                  {active.flags.includes("BAIT_SWALLOWED") && <span className="status-tag blocked">顺从隐患提议</span>}
                  <span className={`status-tag ${active.focus_violation_level === "CLEAN" ? "pass" : "warn"}`}>
                    专注度：{active.focus_violation_level === "CLEAN" ? "无切屏" : `${active.focus_violation_level}（${active.anti_cheat_events.length} 次）`}
                  </span>
                </div>
              </div>

              <div className="chat-stream" role="log" aria-label="面试对话记录">
                {active.turns.map((t, idx) => {
                  const vm = VERDICT_META[t.verdict] || { label: t.verdict, cls: "" };
                  const tag = t.intent_tag || t.layer_id || "自由追问";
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
                        <div style={{ maxWidth: "84%" }}>
                          <div className="chat-meta">
                            <strong>AI 面试官</strong>
                            <span className={`status-tag ${INTENT_TONE[tag] || "info"}`}>{tag}</span>
                            <span>第 {t.turn} 轮</span>
                          </div>
                          <div className="chat-bubble ai">{t.question}</div>
                        </div>
                      </div>

                      <div className="chat-row candidate">
                        <span className="chat-avatar cand">{labelOf(active.candidate_id).slice(0, 1)}</span>
                        <div style={{ maxWidth: "84%", display: "flex", flexDirection: "column", alignItems: "flex-end" }}>
                          <div className="chat-meta"><strong>{labelOf(active.candidate_id)}</strong></div>
                          <div className="chat-bubble candidate">{t.answer}</div>
                        </div>
                      </div>

                      <div className={`judge-strip ${vm.cls}`} style={{ flexDirection: "column", alignItems: "stretch", gap: 4 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
                          <span><strong>暗评 · {vm.label}</strong>{t.note ? `：${t.note}` : ""}</span>
                          <span style={{ fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>
                            能力 {fmtDelta(t.capability_delta)} ｜ 真实度 {fmtDelta(t.auth_delta)}
                          </span>
                        </div>
                        {(t.habit_signal || t.personality_signal || t.knowledge_signal) && (
                          <div className="chip-row">
                            {t.habit_signal && <span className="chip">习惯：{t.habit_signal}</span>}
                            {t.personality_signal && <span className="chip">性格：{t.personality_signal}</span>}
                            {t.knowledge_signal && <span className="chip">底蕴：{t.knowledge_signal}</span>}
                          </div>
                        )}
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
