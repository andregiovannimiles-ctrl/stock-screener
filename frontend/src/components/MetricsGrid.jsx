import { fmtNumber, fmtPercent, lynchVerdict } from '../utils/format'

/** The four required metrics + the Lynch verdict. */
export default function MetricsGrid({ stock }) {
  const verdict = lynchVerdict(stock)
  const g = stock.growth_rate
  return (
    <div className="metrics">
      <Metric label="1Y Growth (Net Income)" value={fmtPercent(g)} tone={g > 0 ? 'good' : g < 0 ? 'bad' : ''}
        hint="(Ending − Beginning) ÷ Beginning × 100 using the last two annual net income figures" />
      <Metric label="P/E Ratio" value={fmtNumber(stock.pe_ratio)} hint="Price ÷ trailing 12-month EPS" />
      <Metric label="PEG (P/E ÷ Growth)" value={fmtNumber(stock.peg_ratio)}
        tone={stock.peg_ratio == null ? '' : stock.peg_ratio < 1 ? 'good' : 'bad'}
        hint="Lynch wants this below 1" />
      <Metric label="Growth ÷ P/E" value={fmtNumber(stock.growth_to_pe)}
        tone={stock.growth_to_pe == null ? '' : stock.growth_to_pe > 1 ? 'good' : 'bad'}
        hint="Lynch wants this above 1 (growth higher than P/E)" />
      <div className={`verdict ${verdict.tone}`} data-testid="verdict">{verdict.label}</div>
    </div>
  )
}

function Metric({ label, value, hint, tone = '' }) {
  return (
    <div className="metric" title={hint}>
      <span className="metric-label">{label}</span>
      <span className={`metric-value ${tone}`}>{value}</span>
    </div>
  )
}
