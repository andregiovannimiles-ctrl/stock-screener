import { useState } from 'react'
import { api } from '../api/client'
import ErrorModal from '../components/ErrorModal'
import StockCard from '../components/StockCard'
import useFavoriteSymbols from '../hooks/useFavoriteSymbols'

const EXAMPLES = ['AAPL', 'NVDA', 'TSLA', 'NKE', 'PFE']

export default function SearchPage() {
  const [query, setQuery] = useState('')
  const [stock, setStock] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const favs = useFavoriteSymbols()

  const search = async (symbol) => {
    const s = symbol.trim().toUpperCase()
    if (!s) return
    setLoading(true)
    try {
      setStock(await api.getStock(s))
    } catch (e) {
      setStock(null)
      setError(e.status === 404 ? { title: 'Ticker not found', msg: `We couldn't find a stock with the symbol "${s}". Check the spelling and try again.` }
        : { title: 'Search failed', msg: e.message })
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="page">
      <section className="hero">
        <h1>Look up a stock</h1>
        <p className="muted">Lynch looked for companies growing faster than their P/E (PEG under 1).</p>
        <form className="search" onSubmit={(e) => { e.preventDefault(); search(query) }}>
          <input aria-label="Ticker symbol" placeholder="Ticker symbol, e.g. AAPL" value={query}
            onChange={(e) => setQuery(e.target.value)} maxLength={15} />
          <button className="btn primary" disabled={loading}>{loading ? 'Searching…' : 'Search'}</button>
        </form>
        <div className="examples">
          Try: {EXAMPLES.map((t) => (
            <button key={t} className="btn chip-btn" onClick={() => { setQuery(t); search(t) }}>{t}</button>
          ))}
        </div>
      </section>

      {stock && (
        <StockCard stock={stock} isFavorite={favs.symbols.has(stock.symbol)} busy={favs.busy === stock.symbol}
          onToggleFavorite={() => favs.toggle(stock.symbol)} />
      )}

      <ErrorModal title={error?.title} message={error?.msg} onClose={() => setError(null)} />
      <ErrorModal title="Couldn't update favorites" message={favs.error} onClose={favs.clearError} />
    </main>
  )
}
