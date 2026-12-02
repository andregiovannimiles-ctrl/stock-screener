import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import SearchPage from '../pages/SearchPage'
import { AAPL, mockFetch, renderWithProviders } from './helpers'

describe('SearchPage', () => {
  it('shows metrics for a valid ticker', async () => {
    mockFetch({
      'GET /api/favorites/symbols': [200, { symbols: [] }],
      'GET /api/stocks/AAPL': [200, AAPL],
    })
    renderWithProviders(<SearchPage />)
    await userEvent.type(screen.getByLabelText('Ticker symbol'), 'aapl')
    await userEvent.click(screen.getByRole('button', { name: 'Search' }))
    expect(await screen.findByText('Apple Inc.')).toBeInTheDocument()
    expect(screen.getByText('+19.15%')).toBeInTheDocument()
  })

  it('pops up an error when the ticker is not found', async () => {
    mockFetch({
      'GET /api/favorites/symbols': [200, { symbols: [] }],
      'GET /api/stocks/ZZZZZ': [404, { error: "Ticker 'ZZZZZ' was not found" }],
    })
    renderWithProviders(<SearchPage />)
    await userEvent.type(screen.getByLabelText('Ticker symbol'), 'zzzzz{enter}')
    const dialog = await screen.findByRole('alertdialog')
    expect(dialog).toHaveTextContent('Ticker not found')
    expect(dialog).toHaveTextContent('ZZZZZ')
    await userEvent.click(screen.getByRole('button', { name: 'OK' }))
    expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument()
  })

  it('favorites a stock', async () => {
    const fetch = mockFetch({
      'GET /api/favorites/symbols': [200, { symbols: [] }],
      'GET /api/stocks/AAPL': [200, AAPL],
      'POST /api/favorites': [201, { symbol: 'AAPL' }],
    })
    renderWithProviders(<SearchPage />)
    await userEvent.type(screen.getByLabelText('Ticker symbol'), 'AAPL{enter}')
    await userEvent.click(await screen.findByRole('button', { name: 'Add AAPL to favorites' }))
    expect(await screen.findByRole('button', { name: 'Remove AAPL from favorites' })).toHaveAttribute('aria-pressed', 'true')
    const post = fetch.mock.calls.find(([, o]) => o?.method === 'POST')
    expect(JSON.parse(post[1].body)).toEqual({ symbol: 'AAPL' })
    expect(post[1].headers.Authorization).toBe('Bearer tok')
  })
})
