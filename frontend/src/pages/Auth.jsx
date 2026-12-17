import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../context/AuthContext'

export default function Auth({ mode }) {
  const isLogin = mode === 'login'
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [avatars, setAvatars] = useState([])
  const [avatar, setAvatar] = useState('🐍')
  const [groupCode, setGroupCode] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isLogin) api.get('/auth/avatars').then((d) => setAvatars(d.avatars)).catch(() => {})
  }, [isLogin])

  if (user) return <Navigate to="/map" replace />

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      if (isLogin) await login(username, password)
      else await register(username, password, avatar, groupCode.trim())
      navigate('/map')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth">
      <form className="card auth-card pop-in" onSubmit={submit}>
        <div className="auth-icon">{isLogin ? '🔑' : avatar}</div>
        <h1>{isLogin ? 'С возвращением!' : 'Создай героя'}</h1>
        <p className="muted">{isLogin ? 'Продолжим приключение?' : 'Выбери аватар и имя — и вперёд!'}</p>

        {!isLogin && avatars.length > 0 && (
          <div className="avatar-picker">
            {avatars.map((a) => (
              <button type="button" key={a} className={`avatar-option ${a === avatar ? 'selected' : ''}`}
                      onClick={() => setAvatar(a)}>{a}</button>
            ))}
          </div>
        )}

        <label>Имя пользователя
          <input value={username} onChange={(e) => setUsername(e.target.value)}
                 placeholder="python_hero" autoComplete="username" required />
        </label>
        <label>Пароль
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                 placeholder="минимум 6 символов" autoComplete={isLogin ? 'current-password' : 'new-password'} required />
        </label>
        {!isLogin && (
          <label>Код группы <span className="muted small">(необязательно)</span>
            <input value={groupCode} onChange={(e) => setGroupCode(e.target.value.toUpperCase())}
                   placeholder="например, K7QX2M — выдаёт преподаватель" maxLength={6} />
          </label>
        )}
        {error && <div className="alert">{error}</div>}
        <button className="btn btn-primary btn-lg btn-block" disabled={busy}>
          {isLogin ? 'Войти' : 'Начать игру 🚀'}
        </button>
        <p className="muted small">
          {isLogin ? <>Нет аккаунта? <Link to="/register">Зарегистрируйся</Link></>
                   : <>Уже есть аккаунт? <Link to="/login">Войди</Link></>}
        </p>
      </form>
    </div>
  )
}
