import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { fireConfetti, useReward } from '../context/RewardContext'

const SECONDS = 30
const MAX_HEARTS = 3

export default function QuizGame({ lesson, onFinished, onNext }) {
  const total = lesson.quiz.length
  const [phase, setPhase] = useState('intro') // intro | playing | result
  const [index, setIndex] = useState(0)
  const [answers, setAnswers] = useState([])
  const [feedback, setFeedback] = useState(null) // {choice, correct, answer, explanation}
  const [hearts, setHearts] = useState(MAX_HEARTS)
  const [combo, setCombo] = useState(0)
  const [bestCombo, setBestCombo] = useState(0)
  const [timeLeft, setTimeLeft] = useState(SECONDS)
  const [result, setResult] = useState(null)
  const { celebrate } = useReward()
  const timer = useRef(null)

  const question = lesson.quiz[index]

  // Countdown for the current question.
  useEffect(() => {
    if (phase !== 'playing' || feedback) return
    setTimeLeft(SECONDS)
    timer.current = setInterval(() => setTimeLeft((t) => t - 1), 1000)
    return () => clearInterval(timer.current)
  }, [phase, index, feedback])

  useEffect(() => {
    if (phase === 'playing' && !feedback && timeLeft <= 0) answer(-1)
  }, [timeLeft]) // eslint-disable-line react-hooks/exhaustive-deps

  const start = () => {
    setPhase('playing'); setIndex(0); setAnswers([]); setFeedback(null)
    setHearts(MAX_HEARTS); setCombo(0); setBestCombo(0); setResult(null)
  }

  const answer = async (choice) => {
    if (feedback) return
    clearInterval(timer.current)
    let fb
    try {
      fb = await api.post(`/lessons/${lesson.slug}/quiz/check`, { question: index, choice })
    } catch (e) {
      fb = { correct: false, answer: -1, explanation: e.message }
    }
    setFeedback({ ...fb, choice })
    setAnswers((a) => [...a, choice])
    if (fb.correct) {
      setCombo((c) => { const n = c + 1; setBestCombo((b) => Math.max(b, n)); return n })
    } else {
      setCombo(0)
      setHearts((h) => h - 1)
    }
  }

  const finish = async (finalAnswers) => {
    const padded = [...finalAnswers, ...Array(total - finalAnswers.length).fill(-1)]
    const r = await api.post(`/lessons/${lesson.slug}/quiz/submit`, { answers: padded })
    setResult(r)
    setPhase('result')
    if (r.passed) fireConfetti()
    celebrate(r)
    onFinished?.()
  }

  const next = () => {
    if (hearts <= 0 || index + 1 >= total) {
      finish(answers)
    } else {
      setIndex(index + 1)
      setFeedback(null)
    }
  }

  if (phase === 'intro') {
    return (
      <div className="card quiz-intro fade-in">
        <div className="big-emoji float">❓</div>
        <h2>Квиз: {lesson.title}</h2>
        <ul className="rules">
          <li>❤️ У тебя <b>{MAX_HEARTS} жизни</b> — каждая ошибка отнимает одну</li>
          <li>⏱️ На каждый вопрос — <b>{SECONDS} секунд</b></li>
          <li>⚡ Отвечай правильно подряд, чтобы собрать <b>комбо</b></li>
          <li>✅ Для прохождения нужно <b>{Math.ceil(total * 0.6)} из {total}</b>, +10 XP за каждый новый правильный ответ</li>
        </ul>
        {lesson.progress.quiz_best > 0 && <p className="muted">Твой рекорд: {lesson.progress.quiz_best}/{total}</p>}
        <button className="btn btn-primary btn-lg" onClick={start}>Начать! ▶</button>
      </div>
    )
  }

  if (phase === 'result') {
    const perfect = result.score === total
    return (
      <div className="card quiz-result pop-in">
        <div className="big-emoji">{perfect ? '🏆' : result.passed ? '🎉' : hearts <= 0 ? '💔' : '😅'}</div>
        <h2>{perfect ? 'Идеально!' : result.passed ? 'Квиз пройден!' : 'Почти получилось!'}</h2>
        <div className="result-stats">
          <div className="stat"><b>{result.score}/{total}</b><span>правильно</span></div>
          <div className="stat"><b>⚡ {bestCombo}</b><span>лучшее комбо</span></div>
          <div className="stat"><b>+{result.xp_gained}</b><span>XP</span></div>
        </div>
        {!result.passed && <p className="muted">Перечитай теорию и попробуй ещё раз — у тебя получится!</p>}
        <div className="row-center">
          <button className="btn btn-ghost" onClick={start}>↺ Ещё раз</button>
          {result.passed && <button className="btn btn-primary" onClick={onNext}>К боссу! 🐉</button>}
        </div>
      </div>
    )
  }

  const pct = (timeLeft / SECONDS) * 100
  return (
    <div className="card quiz fade-in" key={index}>
      <div className="quiz-top">
        <div className="hearts">
          {Array.from({ length: MAX_HEARTS }, (_, i) => <span key={i} className={i < hearts ? '' : 'lost'}>❤️</span>)}
        </div>
        <div className="quiz-progress">Вопрос {index + 1} / {total}</div>
        <div className={`combo ${combo >= 2 ? 'combo-on' : ''}`}>⚡ x{combo}</div>
      </div>
      <div className="timer"><div className={`timer-fill ${timeLeft <= 10 ? 'danger' : ''}`} style={{ width: `${pct}%` }} /></div>

      <h2 className="question">{question.question}</h2>
      {question.code && <pre className="code-snippet">{question.code}</pre>}

      <div className="options">
        {question.options.map((opt, i) => {
          let cls = ''
          if (feedback) {
            if (i === feedback.answer) cls = 'correct'
            else if (i === feedback.choice) cls = 'wrong shake'
            else cls = 'dim'
          }
          return (
            <button key={i} className={`option ${cls}`} disabled={!!feedback} onClick={() => answer(i)}>
              <span className="option-key">{'ABCD'[i]}</span> {opt}
            </button>
          )
        })}
      </div>

      {feedback && (
        <div className={`feedback ${feedback.correct ? 'ok' : 'bad'} fade-in`}>
          <b>{feedback.correct ? (combo >= 2 ? `Верно! Комбо x${combo} 🔥` : 'Верно! 🎉') : feedback.choice === -1 ? 'Время вышло ⏱️' : 'Неверно 😔'}</b>
          <p>{feedback.explanation}</p>
          <button className="btn btn-primary" onClick={next} autoFocus>
            {hearts <= 0 ? 'Жизни закончились — итоги' : index + 1 >= total ? 'Итоги 🏁' : 'Дальше →'}
          </button>
        </div>
      )}
    </div>
  )
}
