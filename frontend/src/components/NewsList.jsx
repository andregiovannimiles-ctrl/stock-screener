import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { fmtDate } from '../utils/format'

// Parent renders this with key={symbol}, so state resets when the ticker changes.
export default function NewsList({ symbol }) {
  const [state, setState] = useState({ loading: true, items: [], error: null })

  useEffect(() => {
    let alive = true
    api.getNews(symbol)
      .then((items) => alive && setState({ loading: false, items, error: null }))
      .catch((e) => alive && setState({ loading: false, items: [], error: e.message }))
    return () => { alive = false }
  }, [symbol])

  if (state.loading) return <p className="muted">Loading news…</p>
  if (state.error) return <p className="muted">Couldn't load news: {state.error}</p>
  if (!state.items.length) return <p className="muted">No recent news for {symbol}.</p>
  return (
    <ul className="news">
      {state.items.map((n) => (
        <li key={n.url}>
          <a href={n.url} target="_blank" rel="noopener noreferrer">{n.title}</a>
          <span className="muted">{[n.publisher, fmtDate(n.published)].filter(Boolean).join(' · ')}</span>
          {n.summary && <p>{n.summary}</p>}
        </li>
      ))}
    </ul>
  )
}
