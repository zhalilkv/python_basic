import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../context/AuthContext'
import XpBar from '../components/XpBar'

function GroupCard({ user, onJoined }) {
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [open, setOpen] = useState(!user.group)

  const join = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const r = await api.post('/group/join', { code: code.trim() })
      onJoined(r.user)
      setCode('')
      setOpen(false)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className="card group-card">
      <div className="grow">
        <h3>👥 Учебная группа</h3>
        {user.group
          ? <p>Вы в группе <b>{user.group.name}</b>. Преподаватель видит ваш прогресс.</p>
          : <p className="muted">Вы пока не в группе. Введите код, который дал преподаватель.</p>}
      </div>
      {open ? (
        <form className="inline-form" onSubmit={join}>
          <input value={code} onChange={(e) => setCode(e.target.value.toUpperCase())}
                 placeholder="Код группы" maxLength={6} required />
          <button className="btn btn-primary btn-sm">Вступить</button>
          {error && <div className="alert">{error}</div>}
        </form>
      ) : (
        <button className="btn btn-ghost btn-sm" onClick={() => setOpen(true)}>Сменить группу</button>
      )}
    </section>
  )
}

export default function Profile() {
  const [data, setData] = useState(null)
  const { setUser } = useAuth()
  useEffect(() => { api.get('/profile').then(setData) }, [])
  if (!data) return <div className="loader">🐍</div>
  const { user, badges, lessons } = data
  const pct = Math.round((user.completed_lessons / user.total_lessons) * 100)

  return (
    <div className="profile">
      <section className="card profile-head">
        <div className="profile-avatar">{user.avatar}</div>
        <div className="grow">
          <h1>{user.username}</h1>
          <p className="pill">{user.level.title}</p>
          <XpBar level={user.level} />
        </div>
        <div className="ring" style={{ '--p': pct }}><span>{pct}%</span><small>курса</small></div>
      </section>

      {user.role === 'student' && (
        <GroupCard user={user} onJoined={(u) => { setUser(u); setData((d) => ({ ...d, user: u })) }} />
      )}

      <section className="stats-grid">
        <div className="card stat-card"><span>⚡</span><b>{user.level.xp}</b><small>всего XP</small></div>
        <div className="card stat-card"><span>📚</span><b>{user.completed_lessons}/{user.total_lessons}</b><small>уроков</small></div>
        <div className="card stat-card"><span>⭐</span><b>{user.stars}/{user.max_stars}</b><small>звёзд</small></div>
        <div className="card stat-card"><span>🔥</span><b>{user.streak}</b><small>дней подряд</small></div>
        <div className="card stat-card"><span>🧪</span><b>{user.runs}</b><small>запусков кода</small></div>
        <div className="card stat-card"><span>🏅</span><b>{user.badges_count}/{badges.length}</b><small>значков</small></div>
      </section>

      <h2>🏅 Значки</h2>
      <section className="badges">
        {badges.map((b) => (
          <div key={b.id} className={`card badge ${b.earned ? 'earned' : 'locked'}`} title={b.description}>
            <div className="badge-icon">{b.earned ? b.icon : '🔒'}</div>
            <b>{b.title}</b>
            <small>{b.description}</small>
          </div>
        ))}
      </section>

      <h2>📚 Прогресс по урокам</h2>
      <section className="card table">
        {lessons.map((l) => (
          <div key={l.slug} className="table-row">
            <span>{l.icon}</span>
            <b className="grow">{l.title}</b>
            <span className="stars">{[0, 1, 2].map((i) => <span key={i} className={i < l.stars ? 'on' : ''}>★</span>)}</span>
            {l.status === 'locked'
              ? <span className="muted">🔒 закрыт</span>
              : <Link to={`/lesson/${l.slug}`} className="btn btn-ghost btn-sm">{l.status === 'completed' ? 'Повторить' : 'Продолжить'}</Link>}
          </div>
        ))}
      </section>
    </div>
  )
}
