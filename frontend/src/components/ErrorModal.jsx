import { useEffect, useRef } from 'react'

/** Pop-up error dialog (used when a ticker isn't found, etc). */
export default function ErrorModal({ title = 'Something went wrong', message, onClose }) {
  const btn = useRef(null)

  useEffect(() => {
    if (!message) return
    btn.current?.focus()
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [message, onClose])

  if (!message) return null
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="error-title"
        aria-describedby="error-msg"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-icon" aria-hidden="true">!</div>
        <h2 id="error-title">{title}</h2>
        <p id="error-msg">{message}</p>
        <button ref={btn} className="btn primary" onClick={onClose}>OK</button>
      </div>
    </div>
  )
}
