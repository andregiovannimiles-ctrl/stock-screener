const BASE = import.meta.env.VITE_API_URL || '/api'
const TOKEN_KEY = 'stockapp_token'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

let onUnauthorized = () => {}
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn }

export async function request(path, { method = 'GET', body } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`

  let res
  try {
    res = await fetch(`${BASE}${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined })
  } catch {
    throw new ApiError('Cannot reach the server. Is the backend running?', 0)
  }

  if (res.status === 204) return null
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    if (res.status === 401 && token) onUnauthorized()
    throw new ApiError(data.error || `Request failed (${res.status})`, res.status)
  }
  return data
}

export const api = {
  register: (username, password) => request('/auth/register', { method: 'POST', body: { username, password } }),
  login: (username, password) => request('/auth/login', { method: 'POST', body: { username, password } }),
  getStock: (symbol) => request(`/stocks/${encodeURIComponent(symbol)}`),
  getDetail: (symbol) => request(`/stocks/${encodeURIComponent(symbol)}/detail`),
  getNews: (symbol) => request(`/stocks/${encodeURIComponent(symbol)}/news`),
  getFavorites: (industry) =>
    request(`/favorites${industry ? `?industry=${encodeURIComponent(industry)}` : ''}`),
  getFavoriteSymbols: () => request('/favorites/symbols'),
  addFavorite: (symbol) => request('/favorites', { method: 'POST', body: { symbol } }),
  removeFavorite: (symbol) => request(`/favorites/${encodeURIComponent(symbol)}`, { method: 'DELETE' }),
}
