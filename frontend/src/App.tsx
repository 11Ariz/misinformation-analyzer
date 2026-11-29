import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { AuthProvider } from './context/AuthContext'
import ProtectedRoute from './components/common/ProtectedRoute'
import AppLayout from './components/layout/AppLayout'

import LandingPage from './pages/Landing/LandingPage'
import LoginPage from './pages/Login/LoginPage'
import RegisterPage from './pages/Register/RegisterPage'
import DashboardPage from './pages/Dashboard/DashboardPage'
import ClaimAnalysisPage from './pages/ClaimAnalysis/ClaimAnalysisPage'
import PropagationPage from './pages/Propagation/PropagationPage'
import InvestigationsPage from './pages/Investigations/InvestigationsPage'
import SourceIntelligencePage from './pages/SourceIntelligence/SourceIntelligencePage'
import TopicsPage from './pages/Topics/TopicsPage'
import AlertsPage from './pages/Alerts/AlertsPage'
import ReportsPage from './pages/Reports/ReportsPage'
import AdminPage from './pages/Admin/AdminPage'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Toaster position="top-right" toastOptions={{ style: { background: '#1E293B', color: '#F8FAFC', border: '1px solid #38BDF8' } }} />
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/app" element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
            <Route index element={<Navigate to="/app/dashboard" replace />} />
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="claims" element={<ClaimAnalysisPage />} />
            <Route path="propagation" element={<PropagationPage />} />
            <Route path="investigations" element={<InvestigationsPage />} />
            <Route path="sources" element={<SourceIntelligencePage />} />
            <Route path="topics" element={<TopicsPage />} />
            <Route path="alerts" element={<AlertsPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="admin" element={<AdminPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
