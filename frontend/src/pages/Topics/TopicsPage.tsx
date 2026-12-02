import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import { BlurText, GradientText, SpotlightCard, CountUp, AnimatedContent } from '../../components/reactbits'

export default function TopicsPage() {
  const [topics, setTopics] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/analytics/topics').then(r => setTopics(r.data.topics || [])).finally(() => setLoading(false))
  }, [])

  return (
    <div className="space-y-6">
      <AnimatedContent>
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-extrabold text-white">
            <BlurText text="Topic" as="span" />{' '}
            <GradientText>Explorer</GradientText>
          </h1>
          <p className="text-sm mt-1 text-slate-400">Discover and analyze trending topics and content clusters</p>
        </div>
      </AnimatedContent>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <AnimatedContent delay={0.08}>
            <SpotlightCard className="h-full">
              <h2 className="font-display font-semibold mb-4 text-white">Topic Frequency</h2>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={topics} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(168,85,247,0.10)" />
                  <XAxis type="number" tick={{ fill: '#9CA3AF', fontSize: 11 }} />
                  <YAxis dataKey="topic" type="category" tick={{ fill: '#9CA3AF', fontSize: 11 }} width={160} />
                  <Tooltip contentStyle={{ background: '#120F24', border: '1px solid rgba(168,85,247,0.35)', borderRadius: 10, color: '#F8FAFC' }} />
                  <Bar dataKey="count" fill="#EC4899" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </SpotlightCard>
          </AnimatedContent>

          <AnimatedContent delay={0.14}>
            <SpotlightCard className="h-full">
              <h2 className="font-display font-semibold mb-4 text-white">Topic Trends</h2>
              <div className="space-y-3.5">
                {topics.map((t: any) => (
                  <div key={t.topic} className="flex items-center gap-3">
                    <div className="flex-1">
                      <div className="flex justify-between mb-1.5">
                        <span className="text-sm text-slate-100 font-medium">{t.topic}</span>
                        <span
                          className="text-xs capitalize font-medium"
                          style={{ color: t.trend === 'rising' ? '#10B981' : t.trend === 'falling' ? '#F43F5E' : '#9CA3AF' }}
                        >
                          {t.trend === 'rising' ? '↑' : t.trend === 'falling' ? '↓' : '→'} {t.trend}
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-purple-950/60 overflow-hidden">
                        <div
                          className="h-2 rounded-full transition-all duration-700"
                          style={{ width: `${Math.min(100, t.count * 10)}%`, background: 'linear-gradient(90deg,#EC4899,#A855F7,#F59E0B)' }}
                        />
                      </div>
                    </div>
                    <span className="text-sm font-bold font-mono w-8 text-right text-pink-400">
                      <CountUp to={Number(t.count || 0)} />
                    </span>
                  </div>
                ))}
              </div>
            </SpotlightCard>
          </AnimatedContent>
        </div>
      )}
    </div>
  )
}
