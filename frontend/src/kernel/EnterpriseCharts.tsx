// TRACE: M0-FN-05 / M4-FN-04 / M8-FN-03 -> docs/modules/M0-kernel-studio/functional.md
import { useState } from "react";

const PALETTE = ["#2563eb", "#059669", "#d97706", "#7c3aed", "#0891b2", "#dc2626", "#64748b"];

function clamp(n: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, n));
}

/* ---------- 1. 环形得分仪表 ---------- */
export function ScoreRing({
  value,
  max = 100,
  size = 76,
  stroke = 7,
  label,
  sublabel,
  color,
}: {
  value: number;
  max?: number;
  size?: number;
  stroke?: number;
  label?: string;
  sublabel?: string;
  color?: string;
}) {
  const ratio = max > 0 ? clamp(value / max, 0, 1) : 0;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const offset = c * (1 - ratio);
  const autoColor =
    color ??
    (ratio >= 0.8 ? "#059669" : ratio >= 0.65 ? "#2563eb" : ratio >= 0.5 ? "#d97706" : "#dc2626");
  const displayVal = Number.isInteger(value) ? String(value) : value.toFixed(1);

  return (
    <div className="score-ring-wrap" style={{ width: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${label ?? "得分"} ${displayVal}/${max}`}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#e2e8f0" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={autoColor}
          strokeWidth={stroke}
          strokeDasharray={c}
          strokeDashoffset={offset}
          strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
          style={{ transition: "stroke-dashoffset 0.35s ease" }}
        />
        <text
          x={size / 2}
          y={sublabel ? size / 2 - 2 : size / 2 + 5}
          textAnchor="middle"
          fontSize={size >= 84 ? 19 : size >= 64 ? 15 : 12}
          fontWeight={800}
          fill="#0f172a"
          style={{ fontVariantNumeric: "tabular-nums" }}
        >
          {displayVal}
        </text>
        {sublabel && (
          <text x={size / 2} y={size / 2 + 13} textAnchor="middle" fontSize={10} fill="#64748b">
            {sublabel}
          </text>
        )}
      </svg>
      {label && <div className="score-ring-label">{label}</div>}
    </div>
  );
}

/* ---------- 2. 环形分布图（带图例） ---------- */
export interface DonutSegment {
  label: string;
  value: number;
  color?: string;
}

export function DonutChart({
  segments,
  size = 148,
  thickness = 22,
  centerValue,
  centerLabel,
}: {
  segments: DonutSegment[];
  size?: number;
  thickness?: number;
  centerValue?: string | number;
  centerLabel?: string;
}) {
  const clean = segments.filter((s) => s.value > 0);
  const total = clean.reduce((acc, s) => acc + s.value, 0);
  const r = (size - thickness) / 2;
  const c = 2 * Math.PI * r;
  let acc = 0;

  return (
    <div className="donut-layout">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={centerLabel ?? "占比分布"}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#f1f5f9" strokeWidth={thickness} />
        {total > 0 &&
          clean.map((seg, i) => {
            const frac = seg.value / total;
            const dash = Math.max(0, frac * c - 2);
            const offset = -acc * c;
            acc += frac;
            return (
              <circle
                key={`${seg.label}-${i}`}
                cx={size / 2}
                cy={size / 2}
                r={r}
                fill="none"
                stroke={seg.color || PALETTE[i % PALETTE.length]}
                strokeWidth={thickness}
                strokeDasharray={`${dash} ${c}`}
                strokeDashoffset={offset}
                transform={`rotate(-90 ${size / 2} ${size / 2})`}
              >
                <title>
                  {seg.label}: {seg.value} ({(frac * 100).toFixed(0)}%)
                </title>
              </circle>
            );
          })}
        <text x={size / 2} y={centerLabel ? size / 2 + 1 : size / 2 + 6} textAnchor="middle" fontSize={20} fontWeight={800} fill="#0f172a">
          {centerValue ?? total}
        </text>
        {centerLabel && (
          <text x={size / 2} y={size / 2 + 17} textAnchor="middle" fontSize={11} fill="#64748b">
            {centerLabel}
          </text>
        )}
      </svg>
      <div className="donut-legend">
        {segments.map((seg, i) => {
          const pct = total > 0 ? ((seg.value / total) * 100).toFixed(0) : "0";
          return (
            <div key={`${seg.label}-${i}`} className="donut-legend-row">
              <span className="legend-dot" style={{ background: seg.color || PALETTE[i % PALETTE.length] }} />
              <span className="legend-name">{seg.label}</span>
              <span className="legend-val">
                {seg.value % 1 === 0 ? seg.value : seg.value.toFixed(1)} ({pct}%)
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* ---------- 3. 梯形转化漏斗图 ---------- */
export function TrapezoidFunnelChart({
  stages,
}: {
  stages: Array<{ stage: string; label: string; count: number }>;
}) {
  if (!stages.length) return <div className="muted">暂无漏斗数据。</div>;
  const max = Math.max(1, ...stages.map((s) => s.count));
  const W = 400;
  const rowH = 38;
  const gap = 8;
  const H = stages.length * (rowH + gap) + 8;
  const cx = W / 2 - 44;
  const maxBarW = 240;
  const minBarW = 64;
  const colors = ["#1e40af", "#2563eb", "#0284c7", "#0891b2", "#0d9488", "#059669"];

  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ maxWidth: 440, display: "block" }} role="img" aria-label="招聘转化梯形漏斗">
      {stages.map((s, i) => {
        const curRatio = s.count > 0 ? s.count / max : 0;
        const nextCount = i + 1 < stages.length ? stages[i + 1].count : s.count * 0.85;
        const nextRatio = nextCount > 0 ? nextCount / max : curRatio * 0.7;
        const w1 = Math.max(minBarW, curRatio * maxBarW);
        const w2 = Math.max(minBarW * 0.82, Math.min(w1, nextRatio * maxBarW));
        const y = i * (rowH + gap) + 4;
        const pts = `${cx - w1 / 2},${y} ${cx + w1 / 2},${y} ${cx + w2 / 2},${y + rowH} ${cx - w2 / 2},${y + rowH}`;
        const prev = i > 0 ? stages[i - 1].count : s.count;
        const conv = prev > 0 ? Math.round((s.count / prev) * 100) : 0;

        return (
          <g key={s.stage}>
            <polygon points={pts} fill={colors[i % colors.length]} opacity={s.count > 0 ? 0.92 : 0.25} rx={4} />
            <text x={cx} y={y + rowH / 2 + 5} textAnchor="middle" fontSize={12.5} fontWeight={700} fill="#ffffff">
              {s.label} · {s.count}
            </text>
            <text x={cx + maxBarW / 2 + 16} y={y + rowH / 2 + 4} fontSize={11.5} fontWeight={600} fill="#475569">
              {i === 0 ? "入口基数" : `转化 ${conv}%`}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

/* ---------- 4. 挤水分哑铃图（初筛分 vs 核验分） ---------- */
export interface DumbbellItem {
  id: string;
  label: string;
  claimed: number;
  verified: number;
}

export function DumbbellWaterChart({
  items,
  selectedId,
  onSelect,
}: {
  items: DumbbellItem[];
  selectedId?: string;
  onSelect?: (id: string) => void;
}) {
  if (!items.length) return <div className="muted">暂无终审对比数据。</div>;
  const W = 410;
  const left = 84;
  const right = 352;
  const rowH = 44;
  const H = items.length * rowH + 34;
  const xPos = (v: number) => left + (clamp(v, 0, 100) / 100) * (right - left);

  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ display: "block" }} role="img" aria-label="初筛分与核验分落差对比">
      {[0, 25, 50, 75, 100].map((tick) => {
        const x = xPos(tick);
        return (
          <g key={tick}>
            <line x1={x} y1={16} x2={x} y2={H - 18} stroke="#e2e8f0" strokeDasharray="3 3" />
            <text x={x} y={12} textAnchor="middle" fontSize={10} fill="#64748b">
              {tick}
            </text>
          </g>
        );
      })}
      {items.map((it, i) => {
        const y = 30 + i * rowH;
        const x1 = xPos(it.claimed);
        const x2 = xPos(it.verified);
        const delta = it.claimed - it.verified;
        const lineColor = delta >= 12 ? "#dc2626" : delta <= 0 ? "#059669" : "#d97706";
        const isSel = selectedId === it.id;

        return (
          <g
            key={it.id}
            onClick={() => onSelect?.(it.id)}
            style={{ cursor: onSelect ? "pointer" : "default" }}
          >
            {isSel && <rect x={2} y={y - 17} width={W - 4} height={34} rx={8} fill="#eff6ff" stroke="#bfdbfe" />}
            <text x={10} y={y + 4} fontSize={12} fontWeight={isSel ? 700 : 600} fill="#0f172a">
              {it.label}
            </text>
            <line x1={x1} y1={y} x2={x2} y2={y} stroke={lineColor} strokeWidth={4} strokeLinecap="round" opacity={0.85} />
            <circle cx={x1} cy={y} r={6} fill="#94a3b8" stroke="#fff" strokeWidth={2}>
              <title>初筛分 {it.claimed}</title>
            </circle>
            <circle cx={x2} cy={y} r={6.5} fill={lineColor} stroke="#fff" strokeWidth={2}>
              <title>核验分 {it.verified}</title>
            </circle>
            <text x={right + 10} y={y + 4} fontSize={11.5} fontWeight={700} fill={lineColor}>
              {delta > 0 ? `-${delta.toFixed(1)}` : `+${Math.abs(delta).toFixed(1)}`}
            </text>
          </g>
        );
      })}
      <g transform={`translate(${left}, ${H - 6})`}>
        <circle cx={0} cy={-4} r={4} fill="#94a3b8" />
        <text x={8} y={0} fontSize={10.5} fill="#64748b">初筛均衡分</text>
        <circle cx={96} cy={-4} r={4} fill="#059669" />
        <text x={104} y={0} fontSize={10.5} fill="#64748b">实测上升</text>
        <circle cx={180} cy={-4} r={4} fill="#dc2626" />
        <text x={188} y={0} fontSize={10.5} fill="#64748b">挤水分下降</text>
      </g>
    </svg>
  );
}

/* ---------- 5. 四象限散点图（可点击联动） ---------- */
export interface ScatterPoint {
  id: string;
  label: string;
  x: number;
  y: number;
  route: string;
}

export function QuadrantScatterChart({
  points,
  xLabel = "能力分",
  yLabel = "真实度",
  xThreshold = 65,
  yThreshold = 60,
  selectedId,
  onSelect,
}: {
  points: ScatterPoint[];
  xLabel?: string;
  yLabel?: string;
  xThreshold?: number;
  yThreshold?: number;
  selectedId?: string;
  onSelect?: (id: string) => void;
}) {
  const [hoverId, setHoverId] = useState<string | null>(null);
  const W = 440;
  const H = 290;
  const padL = 44;
  const padR = 20;
  const padT = 20;
  const padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const sx = (v: number) => padL + (clamp(v, 0, 100) / 100) * plotW;
  const sy = (v: number) => padT + (1 - clamp(v, 0, 100) / 100) * plotH;
  const tx = sx(xThreshold);
  const ty = sy(yThreshold);

  const dotColor = (route: string) =>
    route === "EXAM_ELIGIBLE"
      ? "#059669"
      : route === "PAUSED_GRAY_REVIEW"
        ? "#d97706"
        : route === "HARD_REJECTED"
          ? "#dc2626"
          : "#64748b";

  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ display: "block" }} role="img" aria-label="能力与真实度四象限分布">
      {/* 四象限底色 */}
      <rect x={tx} y={padT} width={padL + plotW - tx} height={ty - padT} fill="#ecfdf5" opacity={0.65} />
      <rect x={padL} y={padT} width={tx - padL} height={ty - padT} fill="#eff6ff" opacity={0.45} />
      <rect x={tx} y={ty} width={padL + plotW - tx} height={padT + plotH - ty} fill="#fffbeb" opacity={0.65} />
      <rect x={padL} y={ty} width={tx - padL} height={padT + plotH - ty} fill="#fef2f2" opacity={0.5} />

      <text x={padL + plotW - 6} y={padT + 14} textAnchor="end" fontSize={10.5} fontWeight={600} fill="#047857">高能高真 · 推荐笔试</text>
      <text x={padL + 6} y={padT + 14} fontSize={10.5} fontWeight={600} fill="#1d4ed8">稳健潜力</text>
      <text x={padL + plotW - 6} y={padT + plotH - 8} textAnchor="end" fontSize={10.5} fontWeight={600} fill="#b45309">高能低真 · 灰区复核</text>
      <text x={padL + 6} y={padT + plotH - 8} fontSize={10.5} fontWeight={600} fill="#b91c1c">风险/低匹配</text>

      {/* 边框与阈值虚线 */}
      <rect x={padL} y={padT} width={plotW} height={plotH} fill="none" stroke="#cbd5e1" />
      <line x1={tx} y1={padT} x2={tx} y2={padT + plotH} stroke="#64748b" strokeDasharray="4 4" />
      <line x1={padL} y1={ty} x2={padL + plotW} y2={ty} stroke="#64748b" strokeDasharray="4 4" />

      {/* 刻度 */}
      {[0, 50, 100].map((v) => (
        <g key={v}>
          <text x={sx(v)} y={padT + plotH + 14} textAnchor="middle" fontSize={10} fill="#64748b">{v}</text>
          <text x={padL - 8} y={sy(v) + 4} textAnchor="end" fontSize={10} fill="#64748b">{v}</text>
        </g>
      ))}
      <text x={padL + plotW / 2} y={H - 5} textAnchor="middle" fontSize={11.5} fontWeight={600} fill="#334155">{xLabel}</text>
      <text x={14} y={padT + plotH / 2} textAnchor="middle" fontSize={11.5} fontWeight={600} fill="#334155" transform={`rotate(-90 14 ${padT + plotH / 2})`}>{yLabel}</text>

      {/* 散点 */}
      {points.map((p) => {
        const cx = sx(p.x);
        const cy = sy(p.y);
        const active = selectedId === p.id || hoverId === p.id;
        return (
          <g
            key={p.id}
            style={{ cursor: onSelect ? "pointer" : "default" }}
            onMouseEnter={() => setHoverId(p.id)}
            onMouseLeave={() => setHoverId(null)}
            onClick={() => onSelect?.(p.id)}
          >
            {active && <circle cx={cx} cy={cy} r={13} fill={dotColor(p.route)} opacity={0.2} />}
            <circle cx={cx} cy={cy} r={active ? 8 : 6.5} fill={dotColor(p.route)} stroke="#fff" strokeWidth={2}>
              <title>{`${p.label}：${xLabel} ${p.x} / ${yLabel} ${p.y}`}</title>
            </circle>
            <text
              x={cx > padL + plotW - 76 ? cx - 10 : cx + 10}
              y={cy + 4}
              textAnchor={cx > padL + plotW - 76 ? "end" : "start"}
              fontSize={11}
              fontWeight={active ? 800 : 600}
              fill="#0f172a"
            >
              {p.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

/* ---------- 6. 通用多轴雷达图（3/5/6 轴） ---------- */
export interface RadarAxis {
  label: string;
  value: number; // 0..max
  max?: number;
}

export function RadarChart({
  axes,
  size = 250,
  color = "#2563eb",
  fillOpacity = 0.2,
  ariaLabel = "多维能力雷达图",
}: {
  axes: RadarAxis[];
  size?: number;
  color?: string;
  fillOpacity?: number;
  ariaLabel?: string;
}) {
  if (axes.length < 3) return <div className="muted">维度不足。</div>;
  const cx = size / 2;
  const cy = size / 2;
  const rMax = size * 0.31;
  const n = axes.length;

  const pt = (idx: number, ratio: number) => {
    const angle = (Math.PI * 2 * idx) / n - Math.PI / 2;
    return [cx + Math.cos(angle) * rMax * ratio, cy + Math.sin(angle) * rMax * ratio] as const;
  };

  const rings = [0.25, 0.5, 0.75, 1.0];
  const poly = axes
    .map((a, i) => {
      const m = a.max ?? 100;
      const [x, y] = pt(i, m > 0 ? clamp(a.value / m, 0.04, 1) : 0.04);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <svg viewBox={`0 0 ${size} ${size}`} width={size} height={size} style={{ maxWidth: "100%", display: "block", margin: "0 auto" }} role="img" aria-label={ariaLabel}>
      {rings.map((lvl) => (
        <polygon
          key={lvl}
          points={axes.map((_, i) => pt(i, lvl).join(",")).join(" ")}
          fill="none"
          stroke={lvl === 1 ? "#cbd5e1" : "#e2e8f0"}
          strokeWidth={1}
        />
      ))}
      {axes.map((a, i) => {
        const [x, y] = pt(i, 1);
        const [lx, ly] = pt(i, 1.29);
        const anchor = Math.abs(lx - cx) < 10 ? "middle" : lx > cx ? "start" : "end";
        const displayScore = Number.isInteger(a.value) ? a.value : a.value.toFixed(1);
        return (
          <g key={`${a.label}-${i}`}>
            <line x1={cx} y1={cy} x2={x} y2={y} stroke="#e2e8f0" strokeWidth={1} />
            <text x={lx} y={ly - 2} textAnchor={anchor} fontSize={11} fontWeight={600} fill="#334155">
              {a.label}
            </text>
            <text x={lx} y={ly + 11} textAnchor={anchor} fontSize={10.5} fontWeight={700} fill={color}>
              {displayScore}
            </text>
          </g>
        );
      })}
      <polygon points={poly} fill={color} fillOpacity={fillOpacity} stroke={color} strokeWidth={2.2} />
      {axes.map((a, i) => {
        const m = a.max ?? 100;
        const [x, y] = pt(i, m > 0 ? clamp(a.value / m, 0.04, 1) : 0.04);
        return <circle key={i} cx={x} cy={y} r={3.6} fill={color} stroke="#fff" strokeWidth={1.5} />;
      })}
    </svg>
  );
}

/* ---------- 7. 面试逐轮得分走势折线图 ---------- */
export interface TrajectoryPoint {
  label: string;
  capability: number;
  authenticity: number;
}

export function TrajectoryLineChart({
  points,
}: {
  points: TrajectoryPoint[];
}) {
  if (!points.length) return <div className="muted">暂无走势记录。</div>;
  const W = 380;
  const H = 190;
  const padL = 34;
  const padR = 16;
  const padT = 18;
  const padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const xAt = (i: number) => (points.length === 1 ? padL + plotW / 2 : padL + (i / (points.length - 1)) * plotW);
  const yAt = (v: number) => padT + (1 - clamp(v, 0, 100) / 100) * plotH;

  const capLine = points.map((p, i) => `${xAt(i).toFixed(1)},${yAt(p.capability).toFixed(1)}`).join(" ");
  const authLine = points.map((p, i) => `${xAt(i).toFixed(1)},${yAt(p.authenticity).toFixed(1)}`).join(" ");

  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ display: "block" }} role="img" aria-label="面试逐轮能力与真实度走势">
      {[20, 40, 60, 80, 100].map((tick) => (
        <g key={tick}>
          <line x1={padL} y1={yAt(tick)} x2={W - padR} y2={yAt(tick)} stroke="#e2e8f0" strokeDasharray="3 3" />
          <text x={padL - 6} y={yAt(tick) + 3.5} textAnchor="end" fontSize={9.5} fill="#64748b">{tick}</text>
        </g>
      ))}
      <polyline points={capLine} fill="none" stroke="#2563eb" strokeWidth={2.5} strokeLinejoin="round" />
      <polyline points={authLine} fill="none" stroke="#059669" strokeWidth={2.2} strokeDasharray="5 3" strokeLinejoin="round" />
      {points.map((p, i) => (
        <g key={`${p.label}-${i}`}>
          <circle cx={xAt(i)} cy={yAt(p.capability)} r={3.5} fill="#2563eb" stroke="#fff" strokeWidth={1.2}>
            <title>{`${p.label} 能力 ${p.capability}`}</title>
          </circle>
          <circle cx={xAt(i)} cy={yAt(p.authenticity)} r={3.2} fill="#059669" stroke="#fff" strokeWidth={1.2}>
            <title>{`${p.label} 真实度 ${p.authenticity}`}</title>
          </circle>
          <text x={xAt(i)} y={padT + plotH + 14} textAnchor="middle" fontSize={9.5} fill="#64748b">
            {p.label}
          </text>
        </g>
      ))}
      <g transform={`translate(${padL}, ${H - 5})`}>
        <line x1={0} y1={-4} x2={14} y2={-4} stroke="#2563eb" strokeWidth={2.5} />
        <text x={18} y={0} fontSize={10} fill="#475569">能力分</text>
        <line x1={74} y1={-4} x2={88} y2={-4} stroke="#059669" strokeWidth={2.2} strokeDasharray="4 2" />
        <text x={92} y={0} fontSize={10} fill="#475569">真实度</text>
      </g>
    </svg>
  );
}
