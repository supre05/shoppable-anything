/**
 * Pure-SVG animated donut chart — no chart library dependency.
 * Takes [{ item_type, cnt, pct, color }] and renders arc segments plus
 * a legend. Segments are stroke-dasharray arcs on a single circle, which
 * is enough for a handful of categories and keeps bundle size at zero.
 */
export default function DonutChart({ data, size = 180, thickness = 24 }) {
  if (!data?.length) return null;

  const radius = (size - thickness) / 2;
  const circumference = 2 * Math.PI * radius;
  const center = size / 2;

  let cumulativePct = 0;
  const segments = data.map((d) => {
    const dash = (d.pct / 100) * circumference;
    const gap = circumference - dash;
    const offset = circumference * (1 - cumulativePct / 100) + circumference * 0.25;
    cumulativePct += d.pct;
    return { ...d, dash, gap, offset };
  });

  return (
    <div className="flex items-center gap-5">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle
          cx={center}
          cy={center}
          r={radius}
          fill="none"
          stroke="rgba(255,255,255,0.12)"
          strokeWidth={thickness}
        />
        {segments.map((s) => (
          <circle
            key={s.item_type}
            cx={center}
            cy={center}
            r={radius}
            fill="none"
            stroke={s.color}
            strokeWidth={thickness}
            strokeDasharray={`${s.dash} ${s.gap}`}
            strokeDashoffset={s.offset}
            strokeLinecap="butt"
            transform={`rotate(-90 ${center} ${center})`}
          />
        ))}
        <text
          x={center}
          y={center - 4}
          textAnchor="middle"
          className="fill-white"
          style={{ fontSize: 22, fontWeight: 800 }}
        >
          {data[0]?.pct}%
        </text>
        <text
          x={center}
          y={center + 16}
          textAnchor="middle"
          className="fill-white/70"
          style={{ fontSize: 10, letterSpacing: 1 }}
        >
          {(data[0]?.item_type || "").toUpperCase()}
        </text>
      </svg>

      <div className="space-y-2">
        {data.map((d) => (
          <div key={d.item_type} className="flex items-center gap-2 text-sm">
            <span
              className="w-2.5 h-2.5 rounded-full inline-block flex-shrink-0"
              style={{ background: d.color }}
            />
            <span className="text-white/90 capitalize">{d.item_type}</span>
            <span className="text-white/50 text-xs">{d.pct}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}