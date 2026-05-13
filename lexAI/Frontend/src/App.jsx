import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard  from './pages/Dashboard'
import Documents  from './pages/Documents'
import DraftEditor from './pages/DraftEditor'
import Analytics  from './pages/Analytics'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/"           element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard"  element={<Dashboard />} />
        <Route path="/documents"  element={<Documents />} />
        <Route path="/drafts/:id" element={<DraftEditor />} />
        <Route path="/analytics"  element={<Analytics />} />
      </Routes>
    </Layout>
  )
}
