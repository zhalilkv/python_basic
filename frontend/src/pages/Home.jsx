import { Link, Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const FEATURES = [
  { icon: '🗺️', title: 'Карта приключений', text: '8 уровней-уроков: открывай их по порядку, как в игре.' },
  { icon: '⚡', title: 'Опыт и уровни', text: 'Получай XP за ответы и задачи, повышай уровень и звание.' },
  { icon: '❤️', title: 'Квизы с жизнями', text: 'Отвечай на время, собирай комбо и береги три сердечка.' },
  { icon: '🐉', title: 'Битвы с боссами', text: 'Пиши настоящий код: каждый пройденный тест бьёт босса.' },
  { icon: '🏅', title: 'Значки и серии', text: 'Занимайся каждый день, поддерживай 🔥 серию и собирай награды.' },
  { icon: '🏆', title: 'Рейтинг', text: 'Соревнуйся с одногруппниками в таблице лидеров.' },
]

export default function Home() {
  const { user } = useAuth()
  if (user) return <Navigate to="/map" replace />

  return (
    <div className="home">
      <section className="hero">
        <div className="hero-text">
          <span className="pill">🎮 Учись играя</span>
          <h1>Освой <span className="gradient-text">Python</span> с нуля — как в настоящей игре</h1>
          <p>Короткие уроки, интерактивный код прямо в браузере, квизы, боссы, опыт и значки.
             Никакой установки — просто начни.</p>
          <div className="hero-actions">
            <Link to="/register" className="btn btn-primary btn-lg">🚀 Начать приключение</Link>
            <Link to="/playground" className="btn btn-ghost btn-lg">Попробовать код</Link>
          </div>
        </div>
        <div className="hero-card float">
          <div className="window-dots"><i /><i /><i /></div>
          <pre className="hero-code">
<span className="kw">def</span> <span className="fn">level_up</span>(hero):{'\n'}
{'    '}hero.xp += <span className="num">50</span>{'\n'}
{'    '}<span className="kw">return</span> <span className="str">"🎉 Новый уровень!"</span>{'\n\n'}
<span className="fn">print</span>(level_up(you))
          </pre>
          <div className="hero-badges"><span>🔥 7</span><span>⭐ 21</span><span>🏅 5</span></div>
        </div>
      </section>
      <section className="features">
        {FEATURES.map((f) => (
          <div className="card feature" key={f.title}>
            <div className="feature-icon">{f.icon}</div>
            <h3>{f.title}</h3>
            <p>{f.text}</p>
          </div>
        ))}
      </section>
    </div>
  )
}
