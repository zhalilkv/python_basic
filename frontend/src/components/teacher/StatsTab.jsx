import { useEffect, useState } from 'react'
import { api } from '../../api'

const pct = (x) => `${Math.round(x * 100)}%`

function Bar({ value, danger }) {
  return (
    <div className="bar"><div className={`bar-fill ${danger ? 'danger' : ''}`} style={{ width: pct(value) }} /></div>
  )
}

export default function StatsTab() {
  const [groups, setGroups] = useState([])
  const [groupId, setGroupId] = useState('')
  const [stats, setStats] = useState(null)

  useEffect(() => { api.get('/teacher/groups').then((d) => setGroups(d.groups)) }, [])
  useEffect(() => {
    setStats(null)
    api.get(`/teacher/stats${groupId ? `?group_id=${groupId}` : ''}`).then(setStats)
  }, [groupId])

  return (
    <div className="fade-in">
      <div className="card inline-form">
        <b>Группа:</b>
        <select value={groupId} onChange={(e) => setGroupId(e.target.value)}>
          <option value="">Все мои группы</option>
          {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
      </div>

      {!stats ? <div className="loader">🐍</div> : (
        <>
          <section className="stats-grid">
            <div className="card stat-card"><span>👥</span><b>{stats.summary.students}</b><small>студентов</small></div>
            <div className="card stat-card"><span>📚</span><b>{stats.summary.avg_completed}</b><small>уроков в среднем</small></div>
            <div className="card stat-card"><span>✍️</span><b>{stats.summary.answers}</b><small>ответов в квизах</small></div>
            <div className="card stat-card"><span>✅</span><b>{pct(stats.summary.correct_rate)}</b><small>верных ответов</small></div>
            <div className="card stat-card"><span>⚔️</span><b>{stats.summary.exercise_attempts}</b><small>попыток решить задачи</small></div>
          </section>

          <h2>❓ Самые трудные вопросы</h2>
          {stats.questions.length === 0 ? (
            <div className="card center muted">Пока никто из студентов не проходил квизы.</div>
          ) : (
            <div className="card table-scroll">
              <table className="grid-table">
                <thead><tr><th>Урок</th><th>Вопрос</th><th>Ошибок</th><th className="bar-col"></th><th>Частый неверный ответ</th><th>Правильный</th></tr></thead>
                <tbody>
                  {stats.questions.slice(0, 15).map((q) => (
                    <tr key={q.id}>
                      <td>{q.icon} {q.lesson}</td>
                      <td>{q.question}</td>
                      <td><b>{pct(q.wrong_rate)}</b> <span className="muted small">({q.wrong}/{q.attempts})</span></td>
                      <td><Bar value={q.wrong_rate} danger={q.wrong_rate >= 0.5} /></td>
                      <td className="wrong-answer">{q.common_wrong || '—'}</td>
                      <td className="right-answer">{q.correct_answer}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <h2>🐉 Задачи: где застревают</h2>
          <div className="card table-scroll">
            <table className="grid-table">
              <thead><tr><th>Урок</th><th>Пробовали</th><th>Решили</th><th>Застряли</th><th>Успех</th><th className="bar-col"></th><th>Попыток на студента</th></tr></thead>
              <tbody>
                {stats.exercises.map((e) => (
                  <tr key={e.slug} className={e.stuck > 0 ? 'row-warn' : ''}>
                    <td>{e.icon} {e.title}</td>
                    <td>{e.tried}</td>
                    <td>{e.solved}</td>
                    <td>{e.stuck > 0 ? <b className="danger-text">{e.stuck}</b> : 0}</td>
                    <td>{e.tried ? pct(e.success_rate) : '—'}</td>
                    <td>{e.tried > 0 && <Bar value={e.success_rate} />}</td>
                    <td>{e.attempts_per_student || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
