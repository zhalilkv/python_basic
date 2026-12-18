import { Navigate, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import { useAuth } from './context/AuthContext'
import Home from './pages/Home'
import Auth from './pages/Auth'
import CourseMap from './pages/CourseMap'
import Lesson from './pages/Lesson'
import Playground from './pages/Playground'
import Leaderboard from './pages/Leaderboard'
import Profile from './pages/Profile'
import TeacherDashboard from './pages/teacher/TeacherDashboard'
import LessonEditor from './pages/teacher/LessonEditor'

function Private({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="loader">🐍</div>
  return user ? children : <Navigate to="/login" replace />
}

function TeacherOnly({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="loader">🐍</div>
  if (!user) return <Navigate to="/login" replace />
  return user.role === 'teacher' ? children : <Navigate to="/map" replace />
}

export default function App() {
  return (
    <>
      <div className="bg-orbs" aria-hidden="true"><span /><span /><span /></div>
      <Navbar />
      <main className="container">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Auth mode="login" />} />
          <Route path="/register" element={<Auth mode="register" />} />
          <Route path="/map" element={<Private><CourseMap /></Private>} />
          <Route path="/lesson/:slug" element={<Private><Lesson /></Private>} />
          <Route path="/playground" element={<Playground />} />
          <Route path="/leaderboard" element={<Leaderboard />} />
          <Route path="/profile" element={<Private><Profile /></Private>} />
          <Route path="/teacher" element={<TeacherOnly><TeacherDashboard /></TeacherOnly>} />
          <Route path="/teacher/lessons/new" element={<TeacherOnly><LessonEditor /></TeacherOnly>} />
          <Route path="/teacher/lessons/:slug" element={<TeacherOnly><LessonEditor /></TeacherOnly>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <footer className="footer">Python Basics · учись программировать играя 🐍</footer>
    </>
  )
}
