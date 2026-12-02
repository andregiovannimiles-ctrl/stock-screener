import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import ErrorModal from '../components/ErrorModal'
import MetricsGrid from '../components/MetricsGrid'
import NewsList from '../components/NewsList'
import PriceChart from '../components/PriceChart'
import useFavoriteSymbols from '../hooks/useFavoriteSymbols'
import { fmtDate, fmtLarge, fmtMoney, fmtNumber, fmtPercent } from '../utils/format'

export default function StockDetailPage() {
  const { symbol } = useParams()
  // key resets all state when navigating between tickers (e.g. clicking a peer)
  return <StockDetail key={symbol} symbol={symbol.toUpperCase()} />
}

function StockDetail({ symbol }) {
  const [stock, setStock] = useState(null)
  const [error, setError] = useState(null)
  const favs = useFavoriteSymbols()

  useEffect(() => {
    api.getDetail(symbol).then(setStock).catch((e) => setError(e.message))
  }, [symbol])

  if (error) return (
    <main className="page">
      <Link to="/">← Back to search</Link>
      <ErrorModal title="Couldn't load stock" message={error} onClose={() => setError(null)} />
    </main>
  )
  if (!stock) return <main className="page"><p className="muted">Loading {symbol}…</p></main>

  const a = stock.analyst || {}
  const upside = a.target_mean && stock.price ? ((a.target_mean - stock.price) / stock.price) * 100 : null
  const isFav = favs.symbols.has(stock.symbol)

  return (
    <main className="page detail">
      <Link to="/">← Back to search</Link>
      <header className="page-head">
        <div>
          <h1>{stock.symbol} <span className="price">{fmtMoney(stock.price, stock.currency)}</span></h1>
          <p className="muted">{stock.name} · {stock.sector} · <span className="chip">{stock.industry}</span></p>
        </div>
        <button className="btn primary" onClick={() => favs.toggle(stock.symbol)} disabled={favs.busy === stock.symbol}>
          {isFav ? '★ Favorited' : '☆ Add to favorites'}
        </button>
      </header>

      <section className="card"><MetricsGrid stock={stock} /></section>

      <div className="two-col">
        <section className="card">
          <h2>Price (1 year)</h2>
          <PriceChart points={stock.price_history} />
        </section>
        <section className="card">
          <h2>Key stats</h2>
          <dl className="stats">
            <dt>Market cap</dt><dd>{fmtLarge(stock.market_cap)}</dd>
            <dt>52-week range</dt><dd>{fmtMoney(stock.fifty_two_week_low)} – {fmtMoney(stock.fifty_two_week_high)}</dd>
            <dt>Forward P/E</dt><dd>{fmtNumber(stock.forward_pe)}</dd>
            <dt>Beta</dt><dd>{fmtNumber(stock.beta)}</dd>
            <dt>Next earnings</dt><dd>{fmtDate(stock.next_earnings)}</dd>
            <dt>Net income (prior yr)</dt><dd>{fmtLarge(stock.net_income_beginning)}</dd>
            <dt>Net income (latest yr)</dt><dd>{fmtLarge(stock.net_income_ending)}</dd>
          </dl>
        </section>
      </div>

      <div className="two-col">
        <section className="card">
          <h2>Analyst targets</h2>
          {a.target_mean ? (
            <dl className="stats">
              <dt>Consensus</dt><dd className="cap">{a.recommendation?.replace('_', ' ') || '—'}</dd>
              <dt>Mean target</dt><dd>{fmtMoney(a.target_mean)} <span className={upside >= 0 ? 'good' : 'bad'}>({fmtPercent(upside)})</span></dd>
              <dt>Range</dt><dd>{fmtMoney(a.target_low)} – {fmtMoney(a.target_high)}</dd>
              <dt># Analysts</dt><dd>{a.num_analysts ?? '—'}</dd>
            </dl>
          ) : <p className="muted">No analyst coverage.</p>}
        </section>
        <section className="card">
          <h2>Peers</h2>
          {stock.peers?.length ? (
            <ul className="peers">
              {stock.peers.map((p) => <li key={p.symbol}><Link to={`/stock/${p.symbol}`}>{p.symbol}</Link> <span className="muted">{p.name}</span></li>)}
            </ul>
          ) : <p className="muted">No peer data.</p>}
        </section>
      </div>

      {stock.description && <section className="card"><h2>About</h2><p className="about">{stock.description}</p></section>}

      <section className="card">
        <h2>Latest news</h2>
        <NewsList key={stock.symbol} symbol={stock.symbol} />
      </section>

      <ErrorModal title="Couldn't update favorites" message={favs.error} onClose={favs.clearError} />
    </main>
  )
}
