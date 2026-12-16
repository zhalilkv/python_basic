import { createContext, useCallback, useContext, useState } from 'react'
import confetti from 'canvas-confetti'
import { useAuth } from './AuthContext'

// Shows "+XP" toasts and celebration pop-ups for level-ups and new badges.
const RewardContext = createContext(null)

export function fireConfetti() {
  const colors = ['#8b5cf6', '#22d3ee', '#facc15', '#f472b6', '#4ade80']
  confetti({ particleCount: 120, spread: 80, origin: { y: 0.6 }, colors })
  setTimeout(() => confetti({ particleCount: 60, angle: 60, spread: 60, origin: { x: 0 }, colors }), 200)
  setTimeout(() => confetti({ particleCount: 60, angle: 120, spread: 60, origin: { x: 1 }, colors }), 350)
}

export function RewardProvider({ children }) {
  const { setUser } = useAuth()
  const [toasts, setToasts] = useState([])
  const [popups, setPopups] = useState([])

  const toast = useCallback((text, kind = 'xp') => {
    const id = Math.random().toString(36).slice(2)
    setToasts((t) => [...t, { id, text, kind }])
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 2600)
  }, [])

  // `result` is the reward bundle returned by the API.
  const celebrate = useCallback((result) => {
    if (!result) return
    if (result.user) setUser(result.user)
    if (result.xp_gained > 0) toast(`+${result.xp_gained} XP`)
    const items = []
    if (result.level_up && result.user) {
      items.push({
        icon: '⬆️',
        title: `Уровень ${result.user.level.level}!`,
        text: `Новое звание: «${result.user.level.title}». Так держать!`,
      })
    }
    for (const b of result.new_badges || []) {
      items.push({ icon: b.icon, title: `Новый значок: ${b.title}`, text: b.description })
    }
    if (items.length) {
      fireConfetti()
      setPopups((p) => [...p, ...items])
    }
  }, [setUser, toast])

  const closePopup = () => setPopups((p) => p.slice(1))
  const popup = popups[0]

  return (
    <RewardContext.Provider value={{ celebrate, toast }}>
      {children}
      <div className="toasts">
        {toasts.map((t) => <div key={t.id} className={`toast toast-${t.kind}`}>{t.text}</div>)}
      </div>
      {popup && (
        <div className="modal-backdrop" onClick={closePopup}>
          <div className="modal pop-in" onClick={(e) => e.stopPropagation()}>
            <div className="modal-icon bounce">{popup.icon}</div>
            <h2>{popup.title}</h2>
            <p>{popup.text}</p>
            <button className="btn btn-primary" onClick={closePopup}>Ура! 🎉</button>
          </div>
        </div>
      )}
    </RewardContext.Provider>
  )
}

export const useReward = () => useContext(RewardContext)
