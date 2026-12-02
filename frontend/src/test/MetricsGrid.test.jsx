import { render, screen } from '@testing-library/react'
import MetricsGrid from '../components/MetricsGrid'
import { AAPL, NVDA } from './helpers'

describe('MetricsGrid', () => {
  it('shows all required metrics', () => {
    render(<MetricsGrid stock={NVDA} />)
    expect(screen.getByText('+140.00%')).toBeInTheDocument()
    expect(screen.getByText('50.00')).toBeInTheDocument()
    expect(screen.getByText('0.36')).toBeInTheDocument()
    expect(screen.getByText('2.80')).toBeInTheDocument()
    expect(screen.getByTestId('verdict')).toHaveTextContent('Passes Lynch test')
  })

  it('flags stocks whose P/E is above growth', () => {
    render(<MetricsGrid stock={AAPL} />)
    expect(screen.getByTestId('verdict')).toHaveTextContent('Fails Lynch test')
  })
})
