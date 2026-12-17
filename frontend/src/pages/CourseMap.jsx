import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../context/AuthContext'
import XpBar from '../components/XpBar'

function Stars({ count }) {
  return <div className="stars">{[0, 1, 2].map((i) => <span key={i} className={i < count ? 'on' : ''}>★</span>)}</div>
}

export default function CourseMap() {
  const { user } = useAuth()
  const [lessons, setLessons] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => { api.get('/lessons').then((d) => setLessons(d.lessons)).catch((e) => setError(e.message)) }, [])

  if (error) return <div className="alert">{error}</div>
  if (!lessons) return <div className="loader">🐍</div>

  const current = lessons.find((l) => l.status === 'open')
  return (
    <div className="map-page">
      <section className="card map-header">
        <div>
          <h1>Привет, {user.avatar} {user.username}!</h1>
          <p className="muted">
            {current ? <>Следующий уровень: <b>{current.icon} {current.title}</b></> : 'Все уровни пройдены — ты мастер Python! 👑'}
          </p>
        </div>
        <div className="map-stats">
          <div className="stat"><b>{user.completed_lessons}/{user.total_lessons}</b><span>уроков</span></div>
          <div className="stat"><b>⭐ {user.stars}</b><span>звёзд</span></div>
          <div className="stat"><b>🔥 {user.streak}</b><span>дней подряд</span></div>
        </div>
        <XpBar level={user.level} />
      </section>

      <div className="path">
        {lessons.map((l, i) => {
          const side = ['center', 'right', 'center', 'left'][i % 4]
          const locked = l.status === 'locked' && user.role !== 'teacher'
          const node = (
            <>
              <div className={`node node-${l.status} ${l === current ? 'pulse' : ''}`}>
                {l.status === 'locked' ? '🔒' : l.icon}
              </div>
              <div className="node-label">
                <small>Уровень {l.number}</small>
                <b>{l.title}</b>
                {l.status !== 'locked' && <Stars count={l.stars} />}
              </div>
            </>
          )
          return (
            <div key={l.slug} className={`path-step path-${side}`}>
              {locked
                ? <div className="node-wrap locked" title="Сначала пройди предыдущий урок">{node}</div>
                : <Link to={`/lesson/${l.slug}`} className="node-wrap" title={l.summary}>{node}</Link>}
            </div>
          )
        })}
        <div className="path-step path-center">
          <div className="node-wrap"><div className={`node node-trophy ${user.completed_lessons === lessons.length ? 'node-completed' : 'node-locked'}`}>🏆</div></div>
        </div>
      </div>
    </div>
  )
}
