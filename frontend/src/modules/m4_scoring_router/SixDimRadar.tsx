// TRACE: M4-FN-04 / M4-IMPL-04 -> docs/modules/M4-scoring-router/functional.md
interface DimItem {
  dim_id: string;
  title: string;
  effective_level: number;
  effective_weight: number;
  is_missing: boolean;
}

export function SixDimRadar({ dims }: { dims: DimItem[] }) {
  const cx = 148;
  const cy = 128;
  const r = 82;
  const count = Math.max(dims.length, 1);

  const pointAt = (idx: number, scale: number) => {
    const angle = (Math.PI * 2 * idx) / count - Math.PI / 2;
    return [cx + Math.cos(angle) * r * scale, cy + Math.sin(angle) * r * scale] as const;
  };

  const dataPoly = dims
    .map((d, i) => {
      const val = d.is_missing ? 0.08 : d.effective_level / 3;
      const [x, y] = pointAt(i, Math.max(0.08, val));
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <svg width="296" height="256" viewBox="0 0 296 256" role="img" aria-label="六维均衡评分雷达图">
      {[0.33, 0.66, 1.0].map((lvl) => {
        const pts = dims.map((_, i) => pointAt(i, lvl).map((n) => n.toFixed(1)).join(",")).join(" ");
        return <polygon key={lvl} points={pts} fill={lvl === 1 ? "rgba(248,250,252,0.9)" : "none"} stroke="#cbd5e1" strokeWidth="1" />;
      })}
      {dims.map((d, i) => {
        const [x, y] = pointAt(i, 1.0);
        const [lx, ly] = pointAt(i, 1.24);
        const [px, py] = pointAt(i, Math.max(0.08, d.is_missing ? 0.08 : d.effective_level / 3));
        return (
          <g key={d.dim_id}>
            <line x1={cx} y1={cy} x2={x} y2={y} stroke="#e2e8f0" strokeWidth="1" />
            <circle cx={px} cy={py} r="3.5" fill={d.is_missing ? "#94a3b8" : "#2563eb"} />
            <text x={lx} y={ly} fontSize="11.5" fontWeight="600" textAnchor="middle" fill="#334155">
              {d.title.slice(0, 4)}
            </text>
          </g>
        );
      })}
      <polygon points={dataPoly} fill="rgba(37, 99, 235, 0.16)" stroke="#2563eb" strokeWidth="2" />
    </svg>
  );
}
