import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Leaderboard() {
  const [leaders, setLeaders] = useState(null)
  useEffect(() => { api.get('/leaderboard').then((d) => setLeaders(d.leaders)).catch(() => setLeaders([])) }, [])
  if (!leaders) return <div className="loader">🐍</div>

  const podium = [leaders[1], leaders[0], leaders[2]]
  return (
    <div className="leaderboard">
      <div className="page-title">
        <h1>🏆 Таблица лидеров</h1>
        <p className="muted">Набирай опыт, чтобы подняться выше!</p>
      </div>
      {leaders.length === 0 && <div className="card center">Пока никого нет — стань первым! 🚀</div>}
      {leaders.length > 0 && (
        <div className="podium">
          {podium.map((l, i) => l && (
            <div key={l.rank} className={`podium-place place-${l.rank} ${l.is_me ? 'me' : ''}`}>
              <div className="podium-avatar">{l.avatar}</div>
              <b>{l.username}</b>
              <span>{l.xp} XP</span>
              <div className="podium-block">{['🥈', '🥇', '🥉'][i]}</div>
            </div>
          ))}
        </div>
      )}
      {leaders.length > 3 && (
        <div className="card table">
          {leaders.slice(3).map((l) => (
            <div key={l.rank} className={`table-row ${l.is_me ? 'me' : ''}`}>
              <span className="rank">#{l.rank}</span>
              <span className="avatar small">{l.avatar}</span>
              <b className="grow">{l.username}</b>
              <span className="muted">Ур. {l.level}</span>
              <span>🔥 {l.streak}</span>
              <b>{l.xp} XP</b>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
