import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'

export default function TopicsPage() {
  const [topics, setTopics] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/analytics/topics').then(r => setTopics(r.data.topics || [])).finally(() => setLoading(false))
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Topic Explorer</h1>
        <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>Discover and analyze trending topics and content clusters</p>
      </div>
      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <div className="card">
            <h2 className="font-semibold mb-4">Topic Frequency</h2>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={topics} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(56,189,248,0.08)" />
                <XAxis type="number" tick={{ fill: '#94A3B8', fontSize: 11 }} />
                <YAxis dataKey="topic" type="category" tick={{ fill: '#94A3B8', fontSize: 11 }} width={160} />
                <Tooltip contentStyle={{ background: '#1E293B', border: 'none', borderRadius: 8, color: '#F8FAFC' }} />
                <Bar dataKey="count" fill="#6366F1" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="card">
            <h2 className="font-semibold mb-4">Topic Trends</h2>
            <div className="space-y-3">
              {topics.map((t: any) => (
                <div key={t.topic} className="flex items-center gap-3">
                  <div className="flex-1">
                    <div className="flex justify-between mb-1">
                      <span className="text-sm">{t.topic}</span>
                      <span
                        className="text-xs capitalize"
                        style={{ color: t.trend === 'rising' ? '#22C55E' : t.trend === 'falling' ? '#EF4444' : '#94A3B8' }}
                      >
                        {t.trend === 'rising' ? '↑' : t.trend === 'falling' ? '↓' : '→'} {t.trend}
                      </span>
                    </div>
                    <div className="h-2 rounded-full" style={{ background: '#1E293B' }}>
                      <div className="h-2 rounded-full" style={{ width: `${Math.min(100, t.count)}%`, background: 'linear-gradient(90deg,#38BDF8,#6366F1)' }} />
                    </div>
                  </div>
                  <span className="text-sm font-bold w-8 text-right">{t.count}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
