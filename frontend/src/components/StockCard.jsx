import { Link } from 'react-router-dom'
import MetricsGrid from './MetricsGrid'
import { fmtMoney } from '../utils/format'

export default function StockCard({ stock, isFavorite, onToggleFavorite, busy }) {
  if (stock.error) {
    return (
      <article className="card stock-card">
        <header className="card-head">
          <h3>{stock.symbol}</h3>
          {onToggleFavorite && <FavButton on={isFavorite} busy={busy} onClick={onToggleFavorite} symbol={stock.symbol} />}
        </header>
        <p className="muted">Live data unavailable: {stock.error}</p>
      </article>
    )
  }
  return (
    <article className="card stock-card">
      <header className="card-head">
        <div>
          <h3>
            <Link to={`/stock/${stock.symbol}`}>{stock.symbol}</Link>
            <span className="price">{fmtMoney(stock.price, stock.currency)}</span>
          </h3>
          <p className="muted">{stock.name}</p>
          <span className="chip">{stock.industry}</span>
        </div>
        {onToggleFavorite && <FavButton on={isFavorite} busy={busy} onClick={onToggleFavorite} symbol={stock.symbol} />}
      </header>
      <MetricsGrid stock={stock} />
      <Link className="more" to={`/stock/${stock.symbol}`}>In-depth view, news &amp; analyst targets →</Link>
    </article>
  )
}

function FavButton({ on, busy, onClick, symbol }) {
  return (
    <button
      className={`fav ${on ? 'on' : ''}`}
      onClick={onClick}
      disabled={busy}
      aria-pressed={on}
      aria-label={on ? `Remove ${symbol} from favorites` : `Add ${symbol} to favorites`}
    >
      {on ? '★' : '☆'}
    </button>
  )
}
