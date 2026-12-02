import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ErrorModal from '../components/ErrorModal'

describe('ErrorModal', () => {
  it('renders nothing without a message', () => {
    const { container } = render(<ErrorModal message={null} onClose={() => {}} />)
    expect(container).toBeEmptyDOMElement()
  })

  it('shows the message and closes on OK and Escape', async () => {
    const onClose = vi.fn()
    render(<ErrorModal title="Ticker not found" message="Nope" onClose={onClose} />)
    expect(screen.getByRole('alertdialog')).toHaveTextContent('Ticker not found')
    await userEvent.click(screen.getByRole('button', { name: 'OK' }))
    await userEvent.keyboard('{Escape}')
    expect(onClose).toHaveBeenCalledTimes(2)
  })
})
