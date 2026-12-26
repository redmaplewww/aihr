// TRACE: M4-FN-01..04 / M4-DEMO-01..03 -> docs/modules/M4-scoring-router/functional.md
import { useEffect, useState } from "react";
import { QuadrantScatterChart, RadarChart } from "../../kernel/EnterpriseCharts";
import { ModuleDemoDrawer } from "../../kernel/ModuleDemoDrawer";

interface RouteEnv {
  candidate_id: string;
  route_decision: string;
  capability_score: number;
  authenticity_confidence: number;
  total_balanced_score: number;
  coverage_ratio: string;
  weight_cap_verified: boolean;
  routing_reason: string;
  adjustments?: Array<{ code: string; delta: number; reason: string }>;
  dimension_scores: Array<{ dim_id: string; title: string; effective_level: number; effective_weight: number; is_missing: boolean }>;
}

const ROUTE_LABELS: Record<string, string> = {
  EXAM_ELIGIBLE: "可发笔试",
  PAUSED_GRAY_REVIEW: "灰区复核",
  HARD_REJECTED: "硬淘汰",
  ARCHIVED_LOW_FIT: "低分归档",
  QUARANTINE_RETRY: "待重试",
};

const NAME_HINTS: Record<string, string> = {
  cand_seed_lin: "林致远",
  cand_seed_chen: "陈浩然",
  cand_seed_zhao: "赵子轩",
  cand_seed_wang: "王晨曦",
  cand_seed_wu: "吴明",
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
    <div>
      <div className="split-2" style={{ marginBottom: 16 }}>
        <section className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">
            <span>初筛分流四象限（点击圆点切换）</span>
            <select
              className="text-input"
              style={{ flex: "0 0 auto", minWidth: 165, padding: "4px 8px", fontSize: 12 }}
              value={axis}
              onChange={(e) => setAxis(e.target.value as "auth_cap" | "total_auth")}
            >
              <option value="auth_cap">能力分 / 真实度</option>
              <option value="total_auth">均衡总分 / 真实度</option>
            </select>
          </h3>
          <QuadrantScatterChart
            xLabel={axis === "auth_cap" ? "能力分" : "均衡总分"}
            yLabel="真实度"
            points={routes.map((r) => ({
              id: r.candidate_id,
              label: NAME_HINTS[r.candidate_id] || r.candidate_id.replace(/^cand_/, ""),
              x: axis === "auth_cap" ? r.capability_score : r.total_balanced_score,
              y: r.authenticity_confidence,
              route: r.route_decision,
            }))}
            selectedId={active?.candidate_id}
            onSelect={(id) => setSelectedId(id)}
          />
        </section>

        <section className="panel" style={{ marginBottom: 0 }}>
          <h3 className="cell-title">
            <span>{active ? `${NAME_HINTS[active.candidate_id] || active.candidate_id} · 六维均衡雷达` : "六维均衡雷达"}</span>
            {active && <span className="status-tag info">维度覆盖 {active.coverage_ratio}</span>}
          </h3>
          {active && active.dimension_scores.length > 0 ? (
            <div className="split-2" style={{ alignItems: "center" }}>
              <RadarChart
                size={235}
                color="#2563eb"
                axes={active.dimension_scores.map((d) => ({
                  label: d.title.slice(0, 4),
                  value: d.is_missing ? 0 : d.effective_level,
                  max: 3,
                }))}
              />
              <div style={{ display: "grid", gap: 7 }}>
                {active.dimension_scores.map((d) => (
                  <div key={d.dim_id} style={{ display: "grid", gridTemplateColumns: "68px 1fr 40px", alignItems: "center", gap: 8, fontSize: 12 }}>
                    <span style={{ color: "var(--text-muted)" }}>{d.title.slice(0, 4)}</span>
                    <div className="bar-track">
                      <div className={`bar-fill ${d.is_missing ? "warn" : "ok"}`} style={{ width: d.is_missing ? 0 : `${Math.min(100, d.effective_weight * 400)}%` }} />
                    </div>
                    <span style={{ textAlign: "right", fontWeight: 700 }}>{d.is_missing ? "缺失" : `${(d.effective_weight * 100).toFixed(0)}%`}</span>
                  </div>
                ))}
                {(active.adjustments || []).map((adj, i) => (
                  <div key={i} className={`status-tag ${adj.delta >= 0 ? "pass" : "blocked"}`} style={{ justifyContent: "space-between", borderRadius: 6, padding: "4px 8px" }}>
                    <span>{adj.reason}</span>
                    <strong>{adj.delta >= 0 ? `+${adj.delta}` : adj.delta}</strong>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="muted">暂无维度数据。</div>
          )}
        </section>
      </div>

      <section className="panel">
        <h3 className="panel-heading"><span>初筛分流名单（{routes.length}）</span></h3>
        <div className="table-wrapper" tabIndex={0} role="region" aria-label="初筛分流名单">
          <table className="data-table">
            <thead>
              <tr><th>候选人</th><th>分流结果</th><th>能力分</th><th>真实度</th><th>均衡总分</th><th>覆盖度</th><th>判定说明</th></tr>
            </thead>
            <tbody>
              {routes.map((r) => (
                <tr
                  key={r.candidate_id}
                  onClick={() => setSelectedId(r.candidate_id)}
                  style={active?.candidate_id === r.candidate_id ? { background: "#eff6ff", cursor: "pointer" } : { cursor: "pointer" }}
                >
                  <th>{NAME_HINTS[r.candidate_id] || r.candidate_id}</th>
                  <td>
                    <span className={`status-tag ${r.route_decision === "EXAM_ELIGIBLE" ? "pass" : r.route_decision === "HARD_REJECTED" ? "blocked" : "warn"}`}>
                      {ROUTE_LABELS[r.route_decision] || r.route_decision}
                    </span>
                  </td>
                  <td>{r.capability_score}</td>
                  <td>{r.authenticity_confidence}</td>
                  <td><strong>{r.total_balanced_score}</strong></td>
                  <td>{r.coverage_ratio}</td>
                  <td className="muted">{r.routing_reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <ModuleDemoDrawer moduleId="M4" apiBase="/api/m4" />
      </section>
    </div>
  );
}
