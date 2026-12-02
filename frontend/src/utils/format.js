const isNum = (v) => typeof v === 'number' && Number.isFinite(v)

export const fmtNumber = (v, digits = 2) => (isNum(v) ? v.toFixed(digits) : '—')

export const fmtPercent = (v) => (isNum(v) ? `${v > 0 ? '+' : ''}${v.toFixed(2)}%` : '—')

export const fmtMoney = (v, currency = 'USD') =>
  isNum(v) ? new Intl.NumberFormat('en-US', { style: 'currency', currency }).format(v) : '—'

export function fmtLarge(v) {
  if (!isNum(v)) return '—'
  const abs = Math.abs(v)
  const sign = v < 0 ? '-' : ''
  if (abs >= 1e12) return `${sign}$${(abs / 1e12).toFixed(2)}T`
  if (abs >= 1e9) return `${sign}$${(abs / 1e9).toFixed(2)}B`
  if (abs >= 1e6) return `${sign}$${(abs / 1e6).toFixed(2)}M`
  return `${sign}$${abs.toLocaleString('en-US')}`
}

export const fmtDate = (iso) => {
  if (!iso) return '—'
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

/** Label + tone for the Lynch check (growth rate vs P/E). */
export function lynchVerdict(stock) {
  if (stock?.lynch_pass === true) return { label: 'Passes Lynch test', tone: 'good' }
  if (stock?.lynch_pass === false) return { label: 'Fails Lynch test', tone: 'bad' }
  return { label: 'Not enough data', tone: 'neutral' }
}
