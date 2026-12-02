import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider } from '../context/AuthContext'

export const AAPL = {
  symbol: 'AAPL', name: 'Apple Inc.', price: 200, currency: 'USD', industry: 'Consumer Electronics',
  pe_ratio: 30, growth_rate: 19.15, peg_ratio: 1.57, growth_to_pe: 0.64, lynch_pass: false,
}
export const NVDA = {
  symbol: 'NVDA', name: 'NVIDIA', price: 150, currency: 'USD', industry: 'Semiconductors',
  pe_ratio: 50, growth_rate: 140, peg_ratio: 0.36, growth_to_pe: 2.8, lynch_pass: true,
}

export function renderWithProviders(ui, { route = '/', loggedIn = true } = {}) {
  if (loggedIn) {
    localStorage.setItem('stockapp_token', 'tok')
    localStorage.setItem('stockapp_user', 'andre')
  }
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AuthProvider>{ui}</AuthProvider>
    </MemoryRouter>,
  )
}

/** Mock fetch with a router: { 'GET /api/stocks/AAPL': [200, body] } */
export function mockFetch(routes) {
  const fn = vi.fn(async (url, opts = {}) => {
    const key = `${opts.method || 'GET'} ${url}`
    const [status, body] = routes[key] ?? [404, { error: `no mock for ${key}` }]
    return { ok: status < 400, status, json: async () => body }
  })
  globalThis.fetch = fn
  return fn
}
