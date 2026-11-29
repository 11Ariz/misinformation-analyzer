import { useEffect, useState } from 'react'
import { Users, Settings, Shield } from 'lucide-react'
import { Navigate } from 'react-router-dom'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import { useAuth } from '../../context/AuthContext'

export default function AdminPage() {
  const { user } = useAuth()
  const [stats, setStats] = useState<any>(null)
  const [users, setUsers] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (user?.role !== 'admin') return
    Promise.all([api.get('/admin/dashboard'), api.get('/admin/users')])
      .then(([s, u]) => {
        setStats(s.data)
        setUsers(u.data)
      })
      .finally(() => setLoading(false))
  }, [user?.role])

  if (user?.role !== 'admin') return <Navigate to="/app/dashboard" replace />
  if (loading) return <LoadingSpinner />

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Admin Dashboard</h1>
        <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>Platform management and system overview</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          { label: 'Total Users', value: stats?.total_users, icon: <Users size={20} />, color: '#38BDF8' },
          { label: 'Active Users', value: stats?.active_users, icon: <Shield size={20} />, color: '#22C55E' },
          { label: 'Total Claims', value: stats?.total_claims, icon: <Settings size={20} />, color: '#6366F1' },
        ].map(s => (
          <div key={s.label} className="card flex items-center gap-4">
            <div className="p-3 rounded-xl" style={{ background: `${s.color}18` }}>
              <div style={{ color: s.color }}>{s.icon}</div>
            </div>
            <div>
              <div className="text-2xl font-bold" style={{ color: s.color }}>{s.value ?? '—'}</div>
              <div className="text-sm" style={{ color: '#94A3B8' }}>{s.label}</div>
            </div>
          </div>
        ))}
      </div>
      <div className="card">
        <h2 className="font-semibold mb-4">User Management</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b" style={{ borderColor: 'rgba(56,189,248,0.1)' }}>
                {['Name', 'Email', 'Role', 'Verified', 'Active'].map(h => (
                  <th key={h} className="text-left py-2 px-3 font-medium" style={{ color: '#94A3B8' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {users.map((u: any) => (
                <tr key={u.user_id} className="border-b hover:bg-bg-secondary transition-colors" style={{ borderColor: 'rgba(56,189,248,0.05)' }}>
                  <td className="py-2.5 px-3">{u.full_name}</td>
                  <td className="py-2.5 px-3" style={{ color: '#94A3B8' }}>{u.email}</td>
                  <td className="py-2.5 px-3 capitalize">{u.role?.replace('_', ' ')}</td>
                  <td className="py-2.5 px-3">
                    <span style={{ color: u.is_verified ? '#22C55E' : '#EF4444' }}>{u.is_verified ? '✓' : '✗'}</span>
                  </td>
                  <td className="py-2.5 px-3">
                    <span style={{ color: u.is_active ? '#22C55E' : '#EF4444' }}>{u.is_active ? '✓' : '✗'}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
