import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import FavoritesPage from '../pages/FavoritesPage'
import { AAPL, NVDA, mockFetch, renderWithProviders } from './helpers'

const industries = ['Consumer Electronics', 'Semiconductors']

describe('FavoritesPage', () => {
  it('lists favorites with metrics and filters by industry', async () => {
    const fetch = mockFetch({
      'GET /api/favorites': [200, { favorites: [AAPL, NVDA], industries }],
      'GET /api/favorites?industry=Semiconductors': [200, { favorites: [NVDA], industries }],
    })
    renderWithProviders(<FavoritesPage />, { route: '/favorites' })
    expect(await screen.findByText('Apple Inc.')).toBeInTheDocument()
    expect(screen.getByText('NVIDIA')).toBeInTheDocument()
    expect(screen.getByText('1 of 2 pass the Lynch test')).toBeInTheDocument()

    await userEvent.selectOptions(screen.getByLabelText('Filter by industry'), 'Semiconductors')
    await waitFor(() => expect(screen.queryByText('Apple Inc.')).not.toBeInTheDocument())
    expect(screen.getByText('NVIDIA')).toBeInTheDocument()
    expect(fetch).toHaveBeenCalledWith('/api/favorites?industry=Semiconductors', expect.anything())
  })

  it('shows an empty state', async () => {
    mockFetch({ 'GET /api/favorites': [200, { favorites: [], industries: [] }] })
    renderWithProviders(<FavoritesPage />, { route: '/favorites' })
    expect(await screen.findByText('No favorites yet.')).toBeInTheDocument()
  })
})
