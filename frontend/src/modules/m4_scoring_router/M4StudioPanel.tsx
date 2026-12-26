// TRACE: M4-FN-01..04 / M4-DEMO-01..03 -> docs/modules/M4-scoring-router/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";
import { SixDimRadar } from "./SixDimRadar";

interface RouteEnv {
  candidate_id: string;
  route_decision: string;
  capability_score: number;
  authenticity_confidence: number;
  total_balanced_score: number;
  coverage_ratio: string;
  weight_cap_verified: boolean;
  routing_reason: string;
  dimension_scores: Array<{ dim_id: string; title: string; effective_level: number; effective_weight: number; is_missing: boolean }>;
}

const ROUTE_LABELS: Record<string, string> = {
  EXAM_ELIGIBLE: "可发笔试",
  PAUSED_GRAY_REVIEW: "灰区复核",
  HARD_REJECTED: "硬淘汰",
  ARCHIVED_LOW_FIT: "低分归档",
  QUARANTINE_RETRY: "待重试",
};

export function M4StudioPanel() {
  const [routes, setRoutes] = useState<RouteEnv[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [axis, setAxis] = useState<"auth_cap" | "total_auth">("auth_cap");

  useEffect(() => {
    fetch("/api/m4/routes")
      .then((r) => r.json())
      .then((d) => {
        const list: RouteEnv[] = d.routes || [];
        setRoutes(list);
        if (list.length > 0) setSelectedId(list[0].candidate_id);
      })
      .catch(() => {});
  }, []);

  const active = routes.find((r) => r.candidate_id === selectedId) ?? routes[0] ?? null;

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>六维均衡打分与初筛分流</span>
        <select
          className="text-input"
          style={{ flex: "0 0 auto", minWidth: 220 }}
          value={axis}
          onChange={(e) => setAxis(e.target.value as "auth_cap" | "total_auth")}
        >
          <option value="auth_cap">展示：能力分 / 真实度</option>
          <option value="total_auth">展示：均衡总分 / 真实度</option>
        </select>
      </h2>
      <div className="split-radar">
        <div className="cell-card" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
          <h4 className="cell-title" style={{ width: "100%" }}>
            {active ? `${active.candidate_id} 维度分布` : "六维评分分布"}
          </h4>
          {active && active.dimension_scores.length > 0 ? (
            <>
              <SixDimRadar dims={active.dimension_scores} />
              <div style={{ width: "100%", marginTop: 8, display: "grid", gap: 5 }}>
                {active.dimension_scores.map((d) => (
                  <div key={d.dim_id} style={{ display: "grid", gridTemplateColumns: "92px 1fr 48px", alignItems: "center", gap: 8, fontSize: 12 }}>
                    <span style={{ color: "var(--text-muted)" }}>{d.title.slice(0, 5)}</span>
                    <div className="bar-track">
                      <div className="bar-fill" style={{ width: `${d.is_missing ? 0 : Math.min(100, d.effective_weight * 400)}%` }} />
                    </div>
                    <span style={{ textAlign: "right", fontWeight: 600 }}>
                      {d.is_missing ? "缺失" : `${(d.effective_weight * 100).toFixed(0)}%`}
                    </span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="muted">暂无评分数据。</div>
          )}
        </div>
        <div className="cell-card">
          <h4 className="cell-title">初筛分流清单（{routes.length}）</h4>
          {routes.length === 0 ? (
            <div className="muted">暂无已评分候选人。</div>
          ) : (
            routes.map((r) => (
              <div
                key={r.candidate_id}
                className={`step-row selectable ${active?.candidate_id === r.candidate_id ? "selected" : ""}`}
                onClick={() => setSelectedId(r.candidate_id)}
              >
                <div className="step-head">
                  <span>{r.candidate_id}</span>
                  <span className={`status-tag ${r.route_decision === "EXAM_ELIGIBLE" ? "pass" : r.route_decision === "HARD_REJECTED" ? "blocked" : "warn"}`}>
                    {ROUTE_LABELS[r.route_decision] || r.route_decision}
                  </span>
                </div>
                <div className="step-detail">
                  {axis === "auth_cap"
                    ? `能力 ${r.capability_score} · 真实度 ${r.authenticity_confidence}`
                    : `总分 ${r.total_balanced_score} · 真实度 ${r.authenticity_confidence}`}
                  {" ｜ "}维度覆盖 {r.coverage_ratio}
                </div>
                <div className="step-detail">{r.routing_reason}</div>
              </div>
            ))
          )}
        </div>
      </div>
      <ModuleDemoBar moduleId="M4" apiBase="/api/m4" />
    </section>
  );
}
