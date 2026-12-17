import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { fireConfetti, useReward } from '../context/RewardContext'
import CodeEditor from './CodeEditor'
import Output from './Output'

const BOSSES = ['👾', '🐛', '🦖', '🐙', '🐉', '🤖', '👹', '🧙‍♂️']

export default function BossFight({ lesson, onFinished }) {
  const ex = lesson.exercise
  const boss = BOSSES[((lesson.number || 1) - 1) % BOSSES.length]
  const [code, setCode] = useState(lesson.progress.saved_code || ex.starter)
  const [result, setResult] = useState(null)
  const [running, setRunning] = useState(false)
  const [showHint, setShowHint] = useState(false)
  const [hit, setHit] = useState(false)
  const [defeated, setDefeated] = useState(lesson.progress.exercise_passed)
  const { celebrate } = useReward()

  const maxHp = ex.tests_count
  const damage = result ? result.tests.filter((t) => t.passed).length : (defeated ? maxHp : 0)
  const hp = maxHp - damage

  const attack = async () => {
    setRunning(true)
    try {
      const r = await api.post(`/lessons/${lesson.slug}/exercise`, { code })
      setResult(r)
      if (r.tests.some((t) => t.passed)) { setHit(true); setTimeout(() => setHit(false), 600) }
      if (r.passed) { setDefeated(true); fireConfetti() }
      celebrate(r)
      onFinished?.()
    } catch (e) {
      setResult({ ok: false, stdout: '', stderr: e.message, tests: [] })
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="boss fade-in">
      <div className="card boss-arena">
        <div className={`boss-emoji ${hit ? 'hit' : ''} ${hp === 0 ? 'defeated' : 'idle'}`}>{hp === 0 ? '💥' : boss}</div>
        <div className="boss-info">
          <h2>Босс: {ex.title}</h2>
          <div className="hp">
            <div className="hp-track"><div className="hp-fill" style={{ width: `${(hp / maxHp) * 100}%` }} /></div>
            <span>❤️ {hp}/{maxHp}</span>
          </div>
          <p className="muted small">Каждый пройденный тест наносит боссу 1 урон. Победа: +50 XP.</p>
        </div>
      </div>

      <div className="boss-grid">
        <div className="card">
          <h3>📜 Задание</h3>
          <p dangerouslySetInnerHTML={{ __html: ex.description }} />
          <h4>Примеры</h4>
          {ex.examples.map((t, i) => <pre key={i} className="code-snippet">{t.call}  →  {t.expected}</pre>)}
          {showHint
            ? <div className="tip">💡 {ex.hint}</div>
            : <button className="btn btn-ghost btn-sm" onClick={() => setShowHint(true)}>💡 Подсказка</button>}
        </div>
        <div className="card">
          <CodeEditor value={code} onChange={setCode} onRun={attack} height="260px" />
          <div className="runnable-bar">
            <button className="btn btn-attack" onClick={attack} disabled={running}>
              {running ? '⏳ Атакуем…' : '⚔️ Атаковать (Ctrl+Enter)'}
            </button>
            <button className="btn btn-ghost btn-sm" onClick={() => setCode(ex.starter)}>↺ Сначала</button>
          </div>
        </div>
      </div>

      {result && (
        <div className="card fade-in">
          <h3>{result.passed ? '🏆 Босс повержен!' : '🧪 Результаты тестов'}</h3>
          <div className="tests">
            {result.tests.map((t, i) => (
              <div key={i} className={`test ${t.passed ? 'pass' : 'fail'}`}>
                <span>{t.passed ? '✅' : '❌'}</span>
                <code>{t.call}</code>
                <span className="muted">ожидалось</span><code>{t.expected}</code>
                {!t.passed && <><span className="muted">получено</span><code>{t.got}</code></>}
              </div>
            ))}
          </div>
          {(result.stdout || result.stderr) && <Output result={result} />}
          {result.passed && (
            <div className="row-center">
              {lesson.progress.quiz_best < Math.ceil(0.6 * lesson.quiz.length)
                ? <p className="muted">Чтобы открыть следующий уровень, пройди ещё и квиз ❓</p>
                : lesson.next_slug
                ? <Link className="btn btn-primary btn-lg" to={`/lesson/${lesson.next_slug}`}>Следующий уровень →</Link>
                : <Link className="btn btn-primary btn-lg" to="/profile">Курс пройден! Мои награды 👑</Link>}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
