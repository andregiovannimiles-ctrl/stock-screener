import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from '../App'
import { mockFetch, renderWithProviders } from './helpers'

describe('routing & auth', () => {
  it('redirects logged-out users to login', () => {
    renderWithProviders(<App />, { route: '/favorites', loggedIn: false })
    expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
  })

  it('logs in and lands on search', async () => {
    mockFetch({
      'POST /api/auth/login': [200, { token: 'abc', username: 'andre' }],
      'GET /api/favorites/symbols': [200, { symbols: [] }],
    })
    renderWithProviders(<App />, { route: '/login', loggedIn: false })
    await userEvent.type(screen.getByLabelText('Username'), 'andre')
    await userEvent.type(screen.getByLabelText('Password'), 'password123')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByRole('heading', { name: 'Look up a stock' })).toBeInTheDocument()
    expect(localStorage.getItem('stockapp_token')).toBe('abc')
  })

  it('shows login errors', async () => {
    mockFetch({ 'POST /api/auth/login': [401, { error: 'Invalid username or password' }] })
    renderWithProviders(<App />, { route: '/login', loggedIn: false })
    await userEvent.type(screen.getByLabelText('Username'), 'andre')
    await userEvent.type(screen.getByLabelText('Password'), 'wrongpass')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid username or password')
  })

  it('logs out', async () => {
    mockFetch({ 'GET /api/favorites/symbols': [200, { symbols: [] }] })
    renderWithProviders(<App />)
    await userEvent.click(screen.getByRole('button', { name: 'Log out' }))
    expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
  })
})
