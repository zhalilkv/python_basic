import { useSearchParams } from 'react-router-dom'
import GroupsTab from '../../components/teacher/GroupsTab'
import StatsTab from '../../components/teacher/StatsTab'
import LessonsTab from '../../components/teacher/LessonsTab'

const TABS = [
  { id: 'groups', label: '👥 Группы и студенты' },
  { id: 'stats', label: '📊 Статистика' },
  { id: 'lessons', label: '📚 Уроки' },
]

export default function TeacherDashboard() {
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') || 'groups'

  return (
    <div className="teacher">
      <div className="page-title">
        <h1>👩‍🏫 Панель преподавателя</h1>
        <p className="muted">Следите за прогрессом групп, находите трудные темы и редактируйте курс.</p>
      </div>
      <div className="tabs">
        {TABS.map((t) => (
          <button key={t.id} className={`tab ${tab === t.id ? 'active' : ''}`}
                  onClick={() => setParams({ tab: t.id })}>{t.label}</button>
        ))}
      </div>
      {tab === 'groups' && <GroupsTab />}
      {tab === 'stats' && <StatsTab />}
      {tab === 'lessons' && <LessonsTab />}
    </div>
  )
}
