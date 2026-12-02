import { useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'

/** Tracks which symbols the current user has favorited and toggles them. */
export default function useFavoriteSymbols() {
  const [symbols, setSymbols] = useState(new Set())
  const [busy, setBusy] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api.getFavoriteSymbols()
      .then((r) => setSymbols(new Set(r.symbols)))
      .catch(() => {})
  }, [])

  const toggle = useCallback(async (symbol) => {
    setBusy(symbol)
    try {
      if (symbols.has(symbol)) {
        await api.removeFavorite(symbol)
        setSymbols((s) => { const n = new Set(s); n.delete(symbol); return n })
      } else {
        await api.addFavorite(symbol)
        setSymbols((s) => new Set(s).add(symbol))
      }
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(null)
    }
  }, [symbols])

  return { symbols, toggle, busy, error, clearError: () => setError(null) }
}
