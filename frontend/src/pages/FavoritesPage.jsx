import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import ErrorModal from '../components/ErrorModal'
import StockCard from '../components/StockCard'

export default function FavoritesPage() {
  const [industry, setIndustry] = useState('')
  const [data, setData] = useState({ favorites: [], industries: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(null)

  useEffect(() => {
    let alive = true
    api.getFavorites(industry)
      .then((d) => alive && setData(d))
      .catch((e) => alive && setError(e.message))
      .finally(() => alive && setLoading(false))
    return () => { alive = false }
  }, [industry])

  const changeIndustry = (value) => {
    setLoading(true)
    setIndustry(value)
  }

  const remove = async (symbol) => {
    setBusy(symbol)
    try {
      await api.removeFavorite(symbol)
      const stillInIndustry = data.favorites.some((f) => f.symbol !== symbol && f.industry === industry)
      if (industry && !stillInIndustry) changeIndustry('')
      else {
        setData(await api.getFavorites(industry))
      }
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(null)
    }
  }

  const passing = data.favorites.filter((f) => f.lynch_pass).length

  return (
    <main className="page">
      <header className="page-head">
        <div>
          <h1>My Favorites</h1>
          {!loading && data.favorites.length > 0 && (
            <p className="muted">{passing} of {data.favorites.length} pass the Lynch test</p>
          )}
        </div>
        <label className="filter">
          Industry
          <select value={industry} onChange={(e) => changeIndustry(e.target.value)} aria-label="Filter by industry">
            <option value="">All industries</option>
            {data.industries.map((i) => <option key={i} value={i}>{i}</option>)}
          </select>
        </label>
      </header>

      {loading ? (
        <p className="muted">Loading your favorites…</p>
      ) : data.favorites.length === 0 ? (
        <div className="card empty">
          <p>No favorites yet{industry ? ` in ${industry}` : ''}.</p>
          <Link className="btn primary" to="/">Search for a stock</Link>
        </div>
      ) : (
        <div className="grid">
          {data.favorites.map((s) => (
            <StockCard key={s.symbol} stock={s} isFavorite busy={busy === s.symbol} onToggleFavorite={() => remove(s.symbol)} />
          ))}
        </div>
      )}

      <ErrorModal message={error} onClose={() => setError(null)} />
    </main>
  )
}
