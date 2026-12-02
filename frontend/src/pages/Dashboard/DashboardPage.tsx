import { useEffect, useState } from 'react'
import { Search, AlertTriangle, TrendingUp, FileText, Activity } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar } from 'recharts'
import KPICard from '../../components/common/KPICard'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import { BlurText, GradientText, SpotlightCard, AnimatedContent, AnimatedList } from '../../components/reactbits'
import api from '../../services/api'

const CHART_COLORS = ['#F43F5E', '#F59E0B', '#A855F7', '#10B981']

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
    { title: 'Total Claims Analyzed', value: overview?.total_claims ?? 0, icon: <Search size={20} />, color: '#EC4899' },
    { title: 'Fact-Checked False', value: overview?.false_claims ?? 0, icon: <AlertTriangle size={20} />, color: '#F43F5E' },
    { title: 'Unverified Claims', value: overview?.unverified_claims ?? 0, icon: <Activity size={20} />, color: '#F59E0B' },
    { title: 'Active Investigations', value: overview?.active_investigations ?? 0, icon: <FileText size={20} />, color: '#10B981' },
    { title: 'Detected Anomalies', value: overview?.detected_anomalies ?? 0, icon: <TrendingUp size={20} />, color: '#A855F7' },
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
      <AnimatedContent>
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-extrabold text-white">
            <BlurText text="Intelligence" as="span" />{' '}
            <GradientText>Dashboard</GradientText>
          </h1>
          <p className="text-sm mt-1 text-slate-400">
            Live overview computed from analyzed claims, evidence sources, and anomaly detection
          </p>
        </div>
      </AnimatedContent>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
        {kpis.map((k, idx) => (
          <AnimatedContent key={k.title} delay={idx * 0.05}>
            <KPICard {...k} />
          </AnimatedContent>
        ))}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <AnimatedContent delay={0.12} className="xl:col-span-2">
          <SpotlightCard spotlightColor="rgba(236,72,153,0.18)" className="h-full">
            <h2 className="font-display font-semibold mb-4 text-white">Claim Submission Activity</h2>
            {trendData.length === 0 ? (
              <p className="text-sm py-16 text-center text-slate-400">Submit claims to see activity timeline.</p>
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={trendData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(168,85,247,0.10)" />
                  <XAxis dataKey="date" tick={{ fill: '#9CA3AF', fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fill: '#9CA3AF', fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: '#120F24', border: '1px solid rgba(236,72,153,0.35)', borderRadius: 10, color: '#F8FAFC' }} />
                  <Line type="monotone" dataKey="count" stroke="#EC4899" strokeWidth={2.5} dot={{ r: 3.5, fill: '#A855F7' }} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </SpotlightCard>
        </AnimatedContent>

        <AnimatedContent delay={0.18}>
          <SpotlightCard spotlightColor="rgba(168,85,247,0.20)" className="h-full">
            <h2 className="font-display font-semibold mb-4 text-white">Verification Distribution</h2>
            {pieData.length === 0 ? (
              <p className="text-sm py-16 text-center text-slate-400">No analyzed claims yet.</p>
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    outerRadius={72}
                    innerRadius={38}
                    paddingAngle={4}
                    dataKey="value"
                    label={({ name, percent }: any) => `${name} ${((percent || 0) * 100).toFixed(0)}%`}
                    labelLine={false}
                    fontSize={10}
                  >
                    {pieData.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#120F24', border: '1px solid rgba(168,85,247,0.35)', borderRadius: 10, color: '#F8FAFC' }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </SpotlightCard>
        </AnimatedContent>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <AnimatedContent delay={0.22}>
          <SpotlightCard className="h-full">
            <h2 className="font-display font-semibold mb-4 text-white">Extracted Claim Topics</h2>
            {topics.length === 0 ? (
              <p className="text-sm py-12 text-center text-slate-400">No topics extracted yet.</p>
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={topics} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(168,85,247,0.10)" />
                  <XAxis type="number" allowDecimals={false} tick={{ fill: '#9CA3AF', fontSize: 11 }} />
                  <YAxis dataKey="topic" type="category" tick={{ fill: '#9CA3AF', fontSize: 11 }} width={140} />
                  <Tooltip contentStyle={{ background: '#120F24', border: '1px solid rgba(168,85,247,0.35)', borderRadius: 10, color: '#F8FAFC' }} />
                  <Bar dataKey="count" fill="#A855F7" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </SpotlightCard>
        </AnimatedContent>

        <AnimatedContent delay={0.26}>
          <SpotlightCard className="h-full">
            <h2 className="font-display font-semibold mb-4 text-white">Statistical Anomaly Alerts</h2>
            {anomalies.length === 0 ? (
              <p className="text-sm py-12 text-center text-slate-400">No unusual propagation spikes detected.</p>
            ) : (
              <AnimatedList
                items={anomalies.slice(0, 5)}
                keyExtractor={(a: any, i: number) => `${a.detected_at}-${i}`}
                renderItem={(a: any) => (
                  <div className="flex items-start gap-3 p-3.5 rounded-xl bg-black/40 border border-purple-400/15">
                    <div
                      className="w-2.5 h-2.5 rounded-full mt-1.5 flex-shrink-0"
                      style={{ background: a.severity === 'high' ? '#F43F5E' : a.severity === 'medium' ? '#F59E0B' : '#10B981' }}
                    />
                    <div className="flex-1">
                      <p className="text-sm text-slate-100">{a.description}</p>
                      <p className="text-xs mt-0.5 text-slate-400">{a.detected_at}</p>
                    </div>
                    <span className="text-xs capitalize px-2.5 py-0.5 rounded-full bg-purple-500/15 text-purple-300 border border-purple-400/25">
                      {a.severity}
                    </span>
                  </div>
                )}
              />
            )}
          </SpotlightCard>
        </AnimatedContent>
      </div>
    </div>
  )
}
