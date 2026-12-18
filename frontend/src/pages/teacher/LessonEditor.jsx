import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../../api'
import CodeEditor from '../../components/CodeEditor'

const EMPTY_LESSON = {
  slug: '',
  title: '',
  icon: '📘',
  summary: '',
  published: false,
  theory: [{ type: 'text', html: '<p>Объяснение темы…</p>' }, { type: 'code', code: 'print("Пример")\n' }],
  quiz: [{ question: '', code: '', options: ['', ''], answer: 0, explanation: '' }],
  exercise: {
    title: '',
    description: '',
    starter: 'def solve(x):\n    pass\n',
    hint: '',
    solution: '',
    tests: [{ call: 'solve(1)', expected: '' }],
  },
}

// Small helpers for immutable list editing.
const replaceAt = (list, i, item) => list.map((x, j) => (j === i ? item : x))
const removeAt = (list, i) => list.filter((_, j) => j !== i)
const moveItem = (list, i, delta) => {
  const copy = [...list]
  const [item] = copy.splice(i, 1)
  copy.splice(i + delta, 0, item)
  return copy
}

function ItemTools({ index, count, onChange }) {
  return (
    <div className="item-tools">
      <button type="button" className="btn btn-ghost btn-sm" disabled={index === 0} onClick={() => onChange('up')}>↑</button>
      <button type="button" className="btn btn-ghost btn-sm" disabled={index === count - 1} onClick={() => onChange('down')}>↓</button>
      <button type="button" className="btn btn-ghost btn-sm" disabled={count === 1} onClick={() => onChange('remove')}>🗑</button>
    </div>
  )
}

function editList(list, i, action) {
  if (action === 'up') return moveItem(list, i, -1)
  if (action === 'down') return moveItem(list, i, 1)
  return removeAt(list, i)
}

export default function LessonEditor() {
  const { slug } = useParams()
  const creating = !slug
  const navigate = useNavigate()
  const [lesson, setLesson] = useState(creating ? EMPTY_LESSON : null)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [check, setCheck] = useState(null)

  useEffect(() => {
    if (!creating) {
      api.get(`/teacher/lessons/${slug}`)
        .then((d) => setLesson({ ...d.lesson, quiz: d.lesson.quiz.map((q) => ({ ...q, code: q.code || '' })) }))
        .catch((e) => setError(e.message))
    }
  }, [creating, slug])

  if (!lesson) return error ? <div className="alert">{error}</div> : <div className="loader">🐍</div>

  const set = (patch) => { setLesson((l) => ({ ...l, ...patch })); setSaved(false) }
  const setEx = (patch) => set({ exercise: { ...lesson.exercise, ...patch } })
  const setQuestion = (i, patch) => set({ quiz: replaceAt(lesson.quiz, i, { ...lesson.quiz[i], ...patch }) })

  const save = async (e) => {
    e.preventDefault()
    setError('')
    setSaving(true)
    try {
      if (creating) {
        const d = await api.post('/teacher/lessons', lesson)
        navigate(`/teacher/lessons/${d.lesson.slug}`, { replace: true })
      } else {
        const d = await api.put(`/teacher/lessons/${slug}`, lesson)
        setLesson({ ...d.lesson, quiz: d.lesson.quiz.map((q) => ({ ...q, code: q.code || '' })) })
        setSaved(true)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const runCheck = async () => {
    setCheck({ running: true })
    try {
      setCheck(await api.post('/teacher/check-solution', { solution: lesson.exercise.solution, tests: lesson.exercise.tests }))
    } catch (err) {
      setCheck({ error: err.message })
    }
  }

  return (
    <form className="editor-page" onSubmit={save}>
      <div className="lesson-head">
        <Link to="/teacher?tab=lessons" className="btn btn-ghost btn-sm">← Уроки</Link>
        <h1 className="grow">{creating ? 'Новый урок' : `✏️ ${lesson.title}`}</h1>
        {!creating && <Link to={`/lesson/${slug}`} className="btn btn-ghost btn-sm">👁 Как видит студент</Link>}
      </div>

      {/* --- main info --- */}
      <section className="card form-section">
        <h2>1. Основное</h2>
        <div className="form-grid">
          <label>Название
            <input value={lesson.title} onChange={(e) => set({ title: e.target.value })} required maxLength={100} />
          </label>
          <label>Значок (эмодзи)
            <input value={lesson.icon} onChange={(e) => set({ icon: e.target.value })} maxLength={8} />
          </label>
          {creating && (
            <label>Адрес урока (латиница и дефис)
              <input value={lesson.slug} onChange={(e) => set({ slug: e.target.value.toLowerCase() })}
                     placeholder="try-except" required pattern="[a-z0-9]+(-[a-z0-9]+)*" />
            </label>
          )}
          <label className="span-2">Краткое описание
            <input value={lesson.summary} onChange={(e) => set({ summary: e.target.value })} maxLength={300} />
          </label>
        </div>
        <label className="checkbox">
          <input type="checkbox" checked={lesson.published} onChange={(e) => set({ published: e.target.checked })} />
          Опубликован (студенты видят урок на карте)
        </label>
      </section>

      {/* --- theory --- */}
      <section className="card form-section">
        <h2>2. Теория</h2>
        <p className="muted small">В тексте можно использовать теги &lt;p&gt;, &lt;b&gt;, &lt;i&gt;, &lt;code&gt;, &lt;ul&gt;&lt;li&gt;, &lt;br&gt;. Остальные теги будут удалены.</p>
        {lesson.theory.map((block, i) => (
          <div key={i} className="form-item">
            <div className="item-head">
              <b>{block.type === 'code' ? '💻 Пример кода' : block.type === 'tip' ? '💡 Подсказка' : '📝 Текст'}</b>
              <ItemTools index={i} count={lesson.theory.length}
                         onChange={(a) => set({ theory: editList(lesson.theory, i, a) })} />
            </div>
            {block.type === 'code'
              ? <CodeEditor value={block.code} height="140px"
                            onChange={(code) => set({ theory: replaceAt(lesson.theory, i, { ...block, code }) })} />
              : <textarea rows={block.type === 'tip' ? 2 : 4} value={block.html}
                          onChange={(e) => set({ theory: replaceAt(lesson.theory, i, { ...block, html: e.target.value }) })} />}
          </div>
        ))}
        <div className="row-center left">
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => set({ theory: [...lesson.theory, { type: 'text', html: '' }] })}>+ Текст</button>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => set({ theory: [...lesson.theory, { type: 'code', code: '' }] })}>+ Код</button>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => set({ theory: [...lesson.theory, { type: 'tip', html: '' }] })}>+ Подсказка</button>
        </div>
      </section>

      {/* --- quiz --- */}
      <section className="card form-section">
        <h2>3. Квиз</h2>
        <p className="muted small">Отметьте кружком правильный вариант. Для прохождения нужно 60 % верных ответов.</p>
        {lesson.quiz.map((q, i) => (
          <div key={q.id ?? `new-${i}`} className="form-item">
            <div className="item-head">
              <b>Вопрос {i + 1}</b>
              <ItemTools index={i} count={lesson.quiz.length} onChange={(a) => set({ quiz: editList(lesson.quiz, i, a) })} />
            </div>
            <input value={q.question} onChange={(e) => setQuestion(i, { question: e.target.value })} placeholder="Текст вопроса" required />
            <textarea className="mono" rows={2} value={q.code} onChange={(e) => setQuestion(i, { code: e.target.value })}
                      placeholder="Код к вопросу (необязательно)" />
            {q.options.map((opt, j) => (
              <div key={j} className="option-row">
                <input type="radio" name={`answer-${i}`} checked={q.answer === j} onChange={() => setQuestion(i, { answer: j })}
                       title="Правильный ответ" />
                <input value={opt} required placeholder={`Вариант ${j + 1}`}
                       onChange={(e) => setQuestion(i, { options: replaceAt(q.options, j, e.target.value) })} />
                <button type="button" className="btn btn-ghost btn-sm" disabled={q.options.length <= 2}
                        onClick={() => setQuestion(i, {
                          options: removeAt(q.options, j),
                          answer: q.answer === j ? 0 : q.answer > j ? q.answer - 1 : q.answer,
                        })}>✕</button>
              </div>
            ))}
            {q.options.length < 6 && (
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setQuestion(i, { options: [...q.options, ''] })}>+ Вариант</button>
            )}
            <input value={q.explanation} onChange={(e) => setQuestion(i, { explanation: e.target.value })}
                   placeholder="Объяснение (показывается после ответа)" />
          </div>
        ))}
        <button type="button" className="btn btn-ghost btn-sm"
                onClick={() => set({ quiz: [...lesson.quiz, { question: '', code: '', options: ['', ''], answer: 0, explanation: '' }] })}>
          + Вопрос
        </button>
      </section>

      {/* --- exercise --- */}
      <section className="card form-section">
        <h2>4. Задача (битва с боссом)</h2>
        <div className="form-grid">
          <label>Название
            <input value={lesson.exercise.title} onChange={(e) => setEx({ title: e.target.value })} required />
          </label>
          <label>Подсказка
            <input value={lesson.exercise.hint} onChange={(e) => setEx({ hint: e.target.value })} />
          </label>
          <label className="span-2">Условие (можно использовать &lt;code&gt;)
            <textarea rows={3} value={lesson.exercise.description} onChange={(e) => setEx({ description: e.target.value })} required />
          </label>
        </div>
        <div className="form-grid">
          <div>
            <b>Заготовка кода для студента</b>
            <CodeEditor value={lesson.exercise.starter} height="160px" onChange={(starter) => setEx({ starter })} />
          </div>
          <div>
            <b>Эталонное решение</b> <span className="muted small">(студенты не видят)</span>
            <CodeEditor value={lesson.exercise.solution} height="160px" onChange={(solution) => setEx({ solution })} />
          </div>
        </div>

        <h3>Тесты</h3>
        <p className="muted small">Вызов функции и ожидаемый результат как значение Python: <code>42</code>, <code>'текст'</code>, <code>[1, 2]</code>, <code>True</code>. Первые два теста студент видит как примеры.</p>
        {lesson.exercise.tests.map((t, i) => (
          <div key={i} className="option-row">
            <input className="mono" value={t.call} placeholder="greet('Аня')" required
                   onChange={(e) => setEx({ tests: replaceAt(lesson.exercise.tests, i, { ...t, call: e.target.value }) })} />
            <span>→</span>
            <input className="mono" value={t.expected} placeholder="'Привет, Аня!'" required
                   onChange={(e) => setEx({ tests: replaceAt(lesson.exercise.tests, i, { ...t, expected: e.target.value }) })} />
            <button type="button" className="btn btn-ghost btn-sm" disabled={lesson.exercise.tests.length === 1}
                    onClick={() => setEx({ tests: removeAt(lesson.exercise.tests, i) })}>✕</button>
          </div>
        ))}
        <div className="row-center left">
          <button type="button" className="btn btn-ghost btn-sm"
                  onClick={() => setEx({ tests: [...lesson.exercise.tests, { call: '', expected: '' }] })}>+ Тест</button>
          <button type="button" className="btn btn-run btn-sm" onClick={runCheck} disabled={!lesson.exercise.solution.trim()}>
            ▶ Проверить эталонное решение
          </button>
        </div>
        {check && (
          <div className="fade-in">
            {check.running && <p className="muted">⏳ Проверяем…</p>}
            {check.error && <div className="alert">{check.error}</div>}
            {check.tests && (
              <div className="tests">
                {check.tests.map((t, i) => (
                  <div key={i} className={`test ${t.passed ? 'pass' : 'fail'}`}>
                    <span>{t.passed ? '✅' : '❌'}</span><code>{t.call}</code>
                    <span className="muted">ожидалось</span><code>{t.expected}</code>
                    {!t.passed && <><span className="muted">получено</span><code>{t.got}</code></>}
                  </div>
                ))}
                {check.stderr && <pre className="output output-error">{check.stderr}</pre>}
              </div>
            )}
          </div>
        )}
      </section>

      <div className="save-bar">
        {error && <div className="alert">{error}</div>}
        {saved && <span className="saved">✅ Сохранено</span>}
        <button className="btn btn-primary btn-lg" disabled={saving}>{saving ? 'Сохраняем…' : '💾 Сохранить урок'}</button>
      </div>
    </form>
  )
}
