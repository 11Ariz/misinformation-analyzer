import { useEffect, useState } from 'react'
import { Users, Settings, Shield } from 'lucide-react'
import { Navigate } from 'react-router-dom'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import { useAuth } from '../../context/AuthContext'
import { BlurText, GradientText, TiltedCard, SpotlightCard, CountUp, AnimatedContent } from '../../components/reactbits'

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
      <AnimatedContent>
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-extrabold text-white">
            <BlurText text="Admin" as="span" />{' '}
            <GradientText>Dashboard</GradientText>
          </h1>
          <p className="text-sm mt-1 text-slate-400">Platform management and system overview</p>
        </div>
      </AnimatedContent>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          { label: 'Total Users', value: stats?.total_users, icon: <Users size={20} />, color: '#EC4899' },
          { label: 'Active Users', value: stats?.active_users, icon: <Shield size={20} />, color: '#10B981' },
          { label: 'Total Claims', value: stats?.total_claims, icon: <Settings size={20} />, color: '#A855F7' },
        ].map((s, idx) => (
          <AnimatedContent key={s.label} delay={idx * 0.05}>
            <TiltedCard glareColor={`${s.color}2E`} className="p-5">
              <div className="flex items-center gap-4">
                <div className="p-3 rounded-xl" style={{ background: `${s.color}1F`, color: s.color }}>
                  {s.icon}
                </div>
                <div>
                  <div className="text-2xl font-extrabold font-display" style={{ color: s.color }}>
                    {typeof s.value === 'number' ? <CountUp to={s.value} /> : (s.value ?? '—')}
                  </div>
                  <div className="text-xs uppercase tracking-wider text-slate-400">{s.label}</div>
                </div>
              </div>
            </TiltedCard>
          </AnimatedContent>
        ))}
      </div>

      <AnimatedContent delay={0.15}>
        <SpotlightCard>
          <h2 className="font-display font-semibold mb-4 text-white">User Management</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-purple-400/15">
                  {['Name', 'Email', 'Role', 'Verified', 'Active'].map(h => (
                    <th key={h} className="text-left py-2.5 px-3 font-medium text-xs uppercase tracking-wider text-slate-400">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {users.map((u: any) => (
                  <tr key={u.user_id} className="border-b border-purple-400/5 hover:bg-pink-500/5 transition-colors">
                    <td className="py-3 px-3 text-white font-medium">{u.full_name}</td>
                    <td className="py-3 px-3 text-slate-400">{u.email}</td>
                    <td className="py-3 px-3 capitalize text-slate-200">{u.role?.replace('_', ' ')}</td>
                    <td className="py-3 px-3">
                      <span style={{ color: u.is_verified ? '#10B981' : '#F43F5E' }}>{u.is_verified ? '✓' : '✗'}</span>
                    </td>
                    <td className="py-3 px-3">
                      <span style={{ color: u.is_active ? '#10B981' : '#F43F5E' }}>{u.is_active ? '✓' : '✗'}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SpotlightCard>
      </AnimatedContent>
    </div>
  )
}
