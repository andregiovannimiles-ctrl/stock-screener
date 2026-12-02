import { NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function NavBar() {
  const { user, logout } = useAuth()
  return (
    <nav className="nav">
      <NavLink to="/" className="brand">Lynch<span>Screener</span></NavLink>
      {user && (
        <div className="nav-links">
          <NavLink to="/" end>Search</NavLink>
          <NavLink to="/favorites">My Favorites</NavLink>
          <span className="muted user">@{user}</span>
          <button className="btn ghost" onClick={logout}>Log out</button>
        </div>
      )}
    </nav>
  )
}
