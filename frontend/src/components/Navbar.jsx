import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import XpBar from './XpBar'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <header className="navbar">
      <Link to={user ? '/map' : '/'} className="logo">
        <span className="logo-icon">🐍</span> Python<b>Basics</b>
      </Link>
      <nav className="nav-links">
        {user && <NavLink to="/map">🗺️ Карта</NavLink>}
        <NavLink to="/playground">🧪 Песочница</NavLink>
        <NavLink to="/leaderboard">🏆 Рейтинг</NavLink>
        {user?.role === 'teacher' && <NavLink to="/teacher">👩‍🏫 Преподаватель</NavLink>}
      </nav>
      {user ? (
        <div className="nav-user">
          <span className="streak" title="Дней подряд">🔥 {user.streak}</span>
          <XpBar level={user.level} compact />
          <Link to="/profile" className="avatar" title="Профиль">{user.avatar}</Link>
          <button className="btn btn-ghost btn-sm" onClick={async () => { await logout(); navigate('/') }}>
            Выйти
          </button>
        </div>
      ) : (
        <div className="nav-user">
          <Link to="/login" className="btn btn-ghost btn-sm">Войти</Link>
          <Link to="/register" className="btn btn-primary btn-sm">Начать</Link>
        </div>
      )}
    </header>
  )
}
