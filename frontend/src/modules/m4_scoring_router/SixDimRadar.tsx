// TRACE: M4-FN-04 / M4-IMPL-04 -> docs/modules/M4-scoring-router/functional.md
interface DimItem {
  dim_id: string;
  title: string;
  effective_level: number;
  effective_weight: number;
  is_missing: boolean;
}

export function SixDimRadar({ dims }: { dims: DimItem[] }) {
  const cx = 140;
  const cy = 125;
  const r = 82;
  const count = Math.max(dims.length, 1);

  const pointAt = (idx: number, scale: number) => {
    const angle = (Math.PI * 2 * idx) / count - Math.PI / 2;
    return [cx + Math.cos(angle) * r * scale, cy + Math.sin(angle) * r * scale] as const;
  };

  const dataPoly = dims
    .map((d, i) => {
      const val = d.is_missing ? 0.15 : d.effective_level / 3;
      const [x, y] = pointAt(i, Math.max(0.12, val));
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <svg width="280" height="250" viewBox="0 0 280 250" role="img" aria-label="六维均衡评分雷达图">
      {[0.33, 0.66, 1.0].map((lvl) => {
        const pts = dims.map((_, i) => pointAt(i, lvl).map((n) => n.toFixed(1)).join(",")).join(" ");
        return <polygon key={lvl} points={pts} fill="none" stroke="var(--border)" strokeWidth="1" />;
      })}
      {dims.map((d, i) => {
        const [x, y] = pointAt(i, 1.0);
        const [lx, ly] = pointAt(i, 1.24);
        return (
          <g key={d.dim_id}>
            <line x1={cx} y1={cy} x2={x} y2={y} stroke="var(--border)" strokeWidth="1" />
            <text x={lx} y={ly} fontSize="11" textAnchor="middle" fill="var(--text-muted)">
              {d.title.slice(0, 4)}
            </text>
          </g>
        );
      })}
      <polygon points={dataPoly} fill="rgba(15, 98, 254, 0.18)" stroke="var(--accent)" strokeWidth="2" />
    </svg>
  );
}
