import { useEffect, useState } from 'react'
import { Search, AlertTriangle, TrendingUp, FileText, Activity } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar } from 'recharts'
import KPICard from '../../components/common/KPICard'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import api from '../../services/api'

const CHART_COLORS = ['#EF4444', '#F59E0B', '#94A3B8', '#22C55E']

export default function DashboardPage() {
  const [overview, setOverview] = useState<any>(null)
  const [topics, setTopics] = useState<any[]>([])
  const [anomalies, setAnomalies] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      api.get('/analytics/overview'),
      api.get('/analytics/topics'),
      api.get('/analytics/anomalies'),
    ])
      .then(([ov, tp, an]) => {
        setOverview(ov.data)
        setTopics(tp.data.topics || [])
        setAnomalies(an.data.anomalies || [])
      })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />

  const kpis = [
    { title: 'Total Claims Analyzed', value: overview?.total_claims ?? 0, icon: <Search size={22} />, color: '#38BDF8' },
    { title: 'Fact-Checked False', value: overview?.false_claims ?? 0, icon: <AlertTriangle size={22} />, color: '#EF4444' },
    { title: 'Unverified Claims', value: overview?.unverified_claims ?? 0, icon: <Activity size={22} />, color: '#F59E0B' },
    { title: 'Active Investigations', value: overview?.active_investigations ?? 0, icon: <FileText size={22} />, color: '#22C55E' },
    { title: 'Detected Anomalies', value: overview?.detected_anomalies ?? 0, icon: <TrendingUp size={22} />, color: '#6366F1' },
  ]

  const trendData = overview?.claim_trend || []
  const pieData = [
    { name: 'False', value: overview?.false_claims || 0 },
    { name: 'Disputed', value: overview?.disputed_claims || 0 },
    { name: 'Unverified', value: overview?.unverified_claims || 0 },
    { name: 'Supported', value: overview?.supported_claims || 0 },
  ].filter(d => d.value > 0)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Intelligence Dashboard</h1>
        <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>Live overview computed from analyzed claims, evidence sources, and anomaly detection</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
        {kpis.map(k => <KPICard key={k.title} {...k} />)}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="card xl:col-span-2">
          <h2 className="font-semibold mb-4">Claim Submission Activity</h2>
          {trendData.length === 0 ? (
            <p className="text-sm py-16 text-center" style={{ color: '#94A3B8' }}>Submit claims to see activity timeline.</p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(56,189,248,0.08)" />
                <XAxis dataKey="date" tick={{ fill: '#94A3B8', fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: '#94A3B8', fontSize: 11 }} />
                <Tooltip contentStyle={{ background: '#1E293B', border: '1px solid rgba(56,189,248,0.2)', borderRadius: 8, color: '#F8FAFC' }} />
                <Line type="monotone" dataKey="count" stroke="#38BDF8" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="card">
          <h2 className="font-semibold mb-4">Verification Distribution</h2>
          {pieData.length === 0 ? (
            <p className="text-sm py-16 text-center" style={{ color: '#94A3B8' }}>No analyzed claims yet.</p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" outerRadius={70} dataKey="value" label={({ name, percent }: any) => `${name} ${((percent || 0) * 100).toFixed(0)}%`} labelLine={false} fontSize={10}>
                  {pieData.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
                </Pie>
                <Tooltip contentStyle={{ background: '#1E293B', border: 'none', borderRadius: 8, color: '#F8FAFC' }} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="card">
          <h2 className="font-semibold mb-4">Extracted Claim Topics</h2>
          {topics.length === 0 ? (
            <p className="text-sm py-12 text-center" style={{ color: '#94A3B8' }}>No topics extracted yet.</p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={topics} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(56,189,248,0.08)" />
                <XAxis type="number" allowDecimals={false} tick={{ fill: '#94A3B8', fontSize: 11 }} />
                <YAxis dataKey="topic" type="category" tick={{ fill: '#94A3B8', fontSize: 11 }} width={140} />
                <Tooltip contentStyle={{ background: '#1E293B', border: 'none', borderRadius: 8, color: '#F8FAFC' }} />
                <Bar dataKey="count" fill="#6366F1" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="card">
          <h2 className="font-semibold mb-4">Statistical Anomaly Alerts</h2>
          {anomalies.length === 0 ? (
            <p className="text-sm py-12 text-center" style={{ color: '#94A3B8' }}>No unusual propagation spikes detected.</p>
          ) : (
            <div className="space-y-3">
              {anomalies.slice(0, 5).map((a: any, i: number) => (
                <div key={i} className="flex items-start gap-3 p-3 rounded-lg" style={{ background: '#0B1120' }}>
                  <div className="w-2 h-2 rounded-full mt-1.5 flex-shrink-0" style={{ background: a.severity === 'high' ? '#EF4444' : a.severity === 'medium' ? '#F59E0B' : '#22C55E' }} />
                  <div className="flex-1">
                    <p className="text-sm">{a.description}</p>
                    <p className="text-xs mt-0.5" style={{ color: '#94A3B8' }}>{a.detected_at}</p>
                  </div>
                  <span className="text-xs capitalize px-2 py-0.5 rounded" style={{ background: 'rgba(56,189,248,0.1)', color: '#38BDF8' }}>{a.severity}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
