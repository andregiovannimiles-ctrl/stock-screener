/** Lightweight SVG line chart of weekly closes (no chart library needed). */
export default function PriceChart({ points = [] }) {
  if (points.length < 2) return <p className="muted">No price history available.</p>
  const W = 640, H = 180, P = 8
  const closes = points.map((p) => p.close)
  const min = Math.min(...closes), max = Math.max(...closes)
  const span = max - min || 1
  const x = (i) => P + (i / (points.length - 1)) * (W - 2 * P)
  const y = (v) => H - P - ((v - min) / span) * (H - 2 * P)
  const d = points.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.close).toFixed(1)}`).join(' ')
  const up = closes.at(-1) >= closes[0]
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`1 year price chart, from ${closes[0]} to ${closes.at(-1)}`}>
        <path d={`${d} L${x(points.length - 1)},${H - P} L${x(0)},${H - P} Z`} className={`area ${up ? 'good' : 'bad'}`} />
        <path d={d} className={`line ${up ? 'good' : 'bad'}`} />
      </svg>
      <figcaption className="muted">
        1 year · low ${min.toFixed(2)} · high ${max.toFixed(2)}
      </figcaption>
    </figure>
  )
}
