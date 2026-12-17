import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api'

function timeAgo(isoDate) {
  if (!isoDate) return 'ещё не заходил'
  const days = Math.round((Date.now() - new Date(isoDate).getTime()) / 86400000)
  if (days <= 0) return 'сегодня'
  if (days === 1) return 'вчера'
  return `${days} дн. назад`
}

function GroupDetail({ groupId }) {
  const [data, setData] = useState(null)
  useEffect(() => { setData(null); api.get(`/teacher/groups/${groupId}`).then(setData) }, [groupId])
  if (!data) return <div className="loader small">🐍</div>
  if (data.students.length === 0) {
    return <div className="card center muted">В группе пока нет студентов. Отправьте им код <b>{data.group.code}</b>.</div>
  }
  return (
    <div className="card table-scroll fade-in">
      <table className="grid-table">
        <thead>
          <tr>
            <th>Студент</th><th>Уровень</th><th>XP</th><th>Уроки</th><th>⭐</th><th>🔥</th><th>Был</th>
            {data.lessons.map((l) => <th key={l.slug} title={l.title} className="lesson-col">{l.icon}</th>)}
          </tr>
        </thead>
        <tbody>
          {data.students.map((s) => (
            <tr key={s.id}>
              <td><span className="avatar small inline">{s.avatar}</span> {s.username}</td>
              <td>{s.level.level}</td>
              <td><b>{s.level.xp}</b></td>
              <td>{s.completed_lessons}/{s.total_lessons}</td>
              <td>{s.stars}</td>
              <td>{s.streak}</td>
              <td className="muted small">{timeAgo(s.last_active)}</td>
              {s.lessons.map((l) => (
                <td key={l.slug} className={`cell cell-${l.status}`} title={`${l.stars} ★`}>
                  {l.status === 'completed' ? '★'.repeat(l.stars) : l.status === 'open' ? '…' : '·'}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted small legend">★ — звёзды за пройденный урок, … — урок открыт, но не пройден, · — урок ещё закрыт.</p>
    </div>
  )
}

export default function GroupsTab() {
  const [groups, setGroups] = useState(null)
  const [name, setName] = useState('')
  const [selected, setSelected] = useState(null)
  const [error, setError] = useState('')

  const load = useCallback(() => api.get('/teacher/groups').then((d) => {
    setGroups(d.groups)
    setSelected((cur) => cur ?? d.groups[0]?.id ?? null)
  }), [])
  useEffect(() => { load() }, [load])

  const create = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const { group } = await api.post('/teacher/groups', { name })
      setName('')
      setSelected(group.id)
      load()
    } catch (err) { setError(err.message) }
  }

  const remove = async (g) => {
    if (!window.confirm(`Удалить группу «${g.name}»? Студенты останутся, но выйдут из группы.`)) return
    await api.del(`/teacher/groups/${g.id}`)
    setSelected(null)
    load()
  }

  if (!groups) return <div className="loader">🐍</div>
  return (
    <div className="fade-in">
      <form className="card inline-form" onSubmit={create}>
        <b>Новая группа</b>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Например, ИС-41" required maxLength={60} />
        <button className="btn btn-primary btn-sm">+ Создать</button>
        {error && <div className="alert">{error}</div>}
      </form>

      {groups.length === 0 && <div className="card center muted">Создайте первую группу и раздайте студентам её код.</div>}
      <div className="group-list">
        {groups.map((g) => (
          <div key={g.id} className={`card group-item ${selected === g.id ? 'active' : ''}`} onClick={() => setSelected(g.id)}>
            <div className="grow">
              <b>{g.name}</b>
              <div className="muted small">{g.students} студ.</div>
            </div>
            <div className="group-code" title="Код для вступления в группу">{g.code}</div>
            <button className="btn btn-ghost btn-sm" title="Удалить группу"
                    onClick={(e) => { e.stopPropagation(); remove(g) }}>🗑</button>
          </div>
        ))}
      </div>
      {selected && <GroupDetail groupId={selected} />}
    </div>
  )
}
