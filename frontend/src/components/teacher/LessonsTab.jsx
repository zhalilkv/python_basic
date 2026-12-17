import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api'

export default function LessonsTab() {
  const [lessons, setLessons] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => { api.get('/teacher/lessons').then((d) => setLessons(d.lessons)) }, [])

  const move = async (index, delta) => {
    const order = lessons.map((l) => l.slug)
    const [item] = order.splice(index, 1)
    order.splice(index + delta, 0, item)
    try {
      const d = await api.post('/teacher/lessons/reorder', { slugs: order })
      setLessons(d.lessons)
    } catch (e) { setError(e.message) }
  }

  const remove = async (l) => {
    if (!window.confirm(`Удалить урок «${l.title}»? Прогресс студентов по нему тоже удалится.`)) return
    await api.del(`/teacher/lessons/${l.slug}`)
    setLessons((ls) => ls.filter((x) => x.slug !== l.slug))
  }

  if (!lessons) return <div className="loader">🐍</div>
  return (
    <div className="fade-in">
      <div className="row-between">
        <p className="muted">Порядок здесь — это порядок уроков на карте. Черновики студенты не видят.</p>
        <Link to="/teacher/lessons/new" className="btn btn-primary">+ Новый урок</Link>
      </div>
      {error && <div className="alert">{error}</div>}
      <div className="card table">
        {lessons.map((l, i) => (
          <div key={l.slug} className="table-row">
            <span className="rank">{i + 1}</span>
            <span className="lesson-icon">{l.icon}</span>
            <div className="grow">
              <b>{l.title}</b>
              <div className="muted small">{l.summary}</div>
            </div>
            <span className={`status-pill ${l.published ? 'on' : ''}`}>{l.published ? 'Опубликован' : 'Черновик'}</span>
            <span className="muted small">{l.quiz_count} вопр.</span>
            <button className="btn btn-ghost btn-sm" disabled={i === 0} onClick={() => move(i, -1)} title="Выше">↑</button>
            <button className="btn btn-ghost btn-sm" disabled={i === lessons.length - 1} onClick={() => move(i, 1)} title="Ниже">↓</button>
            <Link to={`/lesson/${l.slug}`} className="btn btn-ghost btn-sm" title="Посмотреть глазами студента">👁</Link>
            <Link to={`/teacher/lessons/${l.slug}`} className="btn btn-ghost btn-sm">✏️ Изменить</Link>
            <button className="btn btn-ghost btn-sm" onClick={() => remove(l)} title="Удалить">🗑</button>
          </div>
        ))}
      </div>
    </div>
  )
}
