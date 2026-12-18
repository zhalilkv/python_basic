import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import RunnableCode from '../components/RunnableCode'
import QuizGame from '../components/QuizGame'
import BossFight from '../components/BossFight'

const STAGES = [
  { id: 'theory', icon: '📜', label: 'Теория' },
  { id: 'quiz', icon: '❓', label: 'Квиз' },
  { id: 'boss', icon: '🐉', label: 'Босс' },
]

export default function Lesson() {
  const { slug } = useParams()
  const [lesson, setLesson] = useState(null)
  const [stage, setStage] = useState('theory')
  const [error, setError] = useState('')

  const load = useCallback(() => {
    api.get(`/lessons/${slug}`).then((d) => setLesson(d.lesson)).catch((e) => setError(e.message))
  }, [slug])

  useEffect(() => { setLesson(null); setStage('theory'); setError(''); load() }, [load])

  if (error) return <div className="card"><div className="alert">{error}</div><Link to="/map" className="btn btn-ghost">← К карте</Link></div>
  if (!lesson) return <div className="loader">🐍</div>

  const p = lesson.progress
  const done = { theory: true, quiz: p.quiz_best > 0 && p.quiz_best >= Math.ceil(0.6 * lesson.quiz.length), boss: p.exercise_passed }

  return (
    <div className="lesson">
      <div className="lesson-head">
        <Link to="/map" className="btn btn-ghost btn-sm">← Карта</Link>
        <div>
          <small className="muted">{lesson.number ? `Уровень ${lesson.number}` : '📝 Черновик — студенты его не видят'}</small>
          <h1>{lesson.icon} {lesson.title}</h1>
        </div>
        <div className="stars big">{[0, 1, 2].map((i) => <span key={i} className={i < p.stars ? 'on' : ''}>★</span>)}</div>
      </div>

      <div className="stepper">
        {STAGES.map((s, i) => (
          <button key={s.id} className={`step ${stage === s.id ? 'active' : ''} ${done[s.id] && s.id !== 'theory' ? 'done' : ''}`}
                  onClick={() => setStage(s.id)}>
            <span className="step-num">{done[s.id] && s.id !== 'theory' ? '✓' : i + 1}</span>
            {s.icon} {s.label}
          </button>
        ))}
      </div>

      {stage === 'theory' && (
        <div className="card theory fade-in">
          {lesson.theory.map((block, i) => {
            if (block.type === 'code') return <RunnableCode key={i} initial={block.code} />
            if (block.type === 'tip') return <div key={i} className="tip">💡 <span dangerouslySetInnerHTML={{ __html: block.html }} /></div>
            return <div key={i} dangerouslySetInnerHTML={{ __html: block.html }} />
          })}
          <div className="center">
            <button className="btn btn-primary btn-lg" onClick={() => setStage('quiz')}>Я готов к квизу! ❓</button>
          </div>
        </div>
      )}

      {stage === 'quiz' && (
        <QuizGame lesson={lesson} onFinished={load} onNext={() => setStage('boss')} />
      )}

      {stage === 'boss' && (
        <BossFight lesson={lesson} onFinished={load} />
      )}
    </div>
  )
}
