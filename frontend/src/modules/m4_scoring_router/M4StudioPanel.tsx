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

const DEFAULT_DEMO_DIMS = [
  { dim_id: "dim_system_design", title: "系统架构", effective_level: 3, effective_weight: 0.25, is_missing: false },
  { dim_id: "dim_repo_originality", title: "原创贡献", effective_level: 2, effective_weight: 0.20, is_missing: false },
  { dim_id: "dim_product_ux", title: "盲盒体验", effective_level: 2, effective_weight: 0.15, is_missing: false },
  { dim_id: "dim_agent_ops", title: "工程卫生", effective_level: 2, effective_weight: 0.15, is_missing: false },
  { dim_id: "dim_llm_forensics", title: "简历真实", effective_level: 3, effective_weight: 0.15, is_missing: false },
  { dim_id: "dim_growth_signal", title: "学习潜力", effective_level: 2, effective_weight: 0.10, is_missing: false },
];

export function M4StudioPanel() {
  const [routes, setRoutes] = useState<RouteEnv[]>([]);
  const [axis, setAxis] = useState<"auth_cap" | "total_auth">("auth_cap");

  useEffect(() => {
    fetch("/api/m4/routes")
      .then((r) => r.json())
      .then((d) => setRoutes(d.routes || []))
      .catch(() => {});
  }, []);

  const previewDims = routes[0]?.dimension_scores?.length ? routes[0].dimension_scores : DEFAULT_DEMO_DIMS;

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>M4 六维均衡打分与初筛分流</span>
        <span className="status-tag mounted">单维上限 ≤25% · 扣分递减 · 无仓平滑重归一</span>
      </h2>
      <div style={{ display: "grid", gridTemplateColumns: "300px 1fr", gap: 14, marginBottom: 14 }}>
        <div className="cell-card" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
          <h4 className="cell-title" style={{ width: "100%" }}>六维均衡雷达</h4>
          <SixDimRadar dims={previewDims} />
          <div className="muted">权重封顶核验：{previewDims.every((d) => d.effective_weight <= 0.2501) ? "全部 ≤25%" : "超限"}</div>
        </div>
        <div className="cell-card">
          <div className="step-head" style={{ marginBottom: 10 }}>
            <span>切轴分布与分流清单（{routes.length}）</span>
            <select className="text-input" style={{ flex: "0 0 auto" }} value={axis} onChange={(e) => setAxis(e.target.value as "auth_cap" | "total_auth")}>
              <option value="auth_cap">横轴：能力分 / 纵轴：真实度</option>
              <option value="total_auth">横轴：总均衡分 / 纵轴：真实度</option>
            </select>
          </div>
          {routes.length === 0 ? (
            <div className="muted">暂无已评分候选人，下方演示剧本可直接验证假引证降档与六维防偏科数学护栏。</div>
          ) : (
            routes.map((r) => (
              <div key={r.candidate_id} className="step-row">
                <div className="step-head">
                  <span>{r.candidate_id}（覆盖 {r.coverage_ratio}）</span>
                  <span className={`status-tag ${r.route_decision === "EXAM_ELIGIBLE" ? "pass" : r.route_decision === "HARD_REJECTED" ? "blocked" : "warn"}`}>
                    {r.route_decision}
                  </span>
                </div>
                <div className="step-detail">
                  {axis === "auth_cap" ? `能力 ${r.capability_score} / 真实度 ${r.authenticity_confidence}` : `总分 ${r.total_balanced_score} / 真实度 ${r.authenticity_confidence}`} ｜ {r.routing_reason}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
      <ModuleDemoBar moduleId="M4" apiBase="/api/m4" />
    </section>
  );
}
