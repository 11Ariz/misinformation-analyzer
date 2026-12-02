import { useEffect, useState } from 'react'
import { AlertTriangle } from 'lucide-react'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import { BlurText, GradientText, SpotlightCard, AnimatedList, CountUp, AnimatedContent } from '../../components/reactbits'

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/analytics/anomalies').then(r => setAlerts(r.data.anomalies || [])).finally(() => setLoading(false))
  }, [])

  const severityColor = (s: string) => ({ high: '#F43F5E', medium: '#F59E0B', low: '#10B981' }[s] || '#9CA3AF')

  return (
    <div className="space-y-6">
      <AnimatedContent>
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-extrabold text-white">
            <BlurText text="Anomaly" as="span" />{' '}
            <GradientText>Alerts</GradientText>
          </h1>
          <p className="text-sm mt-1 text-slate-400">Detected unusual propagation patterns and statistical spikes</p>
        </div>
      </AnimatedContent>

      <div className="p-3.5 rounded-xl text-xs bg-purple-500/10 border border-purple-400/20 text-purple-200/80">
        Anomalies indicate unusual statistical deviations in claim activity. They do not automatically imply coordinated or malicious behavior.
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : alerts.length === 0 ? (
        <SpotlightCard className="text-center py-12 text-slate-400">
          No anomaly alerts detected yet.
        </SpotlightCard>
      ) : (
        <AnimatedList
          items={alerts}
          keyExtractor={(a: any, i: number) => `${a.detected_at}-${i}`}
          renderItem={(a: any) => {
            const col = severityColor(a.severity)
            return (
              <SpotlightCard spotlightColor={`${col}26`} className="border-l-4" style={{ borderLeftColor: col }}>
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <AlertTriangle size={20} style={{ color: col, flexShrink: 0, marginTop: 2 }} />
                    <div>
                      <div className="font-medium text-white">{a.description}</div>
                      <div className="text-xs mt-1 text-slate-400">{new Date(a.detected_at).toLocaleString()}</div>
                    </div>
                  </div>
                  <div className="flex items-center gap-4 flex-shrink-0">
                    <div className="text-right">
                      <div className="text-xl font-extrabold font-display" style={{ color: col }}>
                        <CountUp to={Math.round((a.anomaly_score || 0) * 100)} />
                      </div>
                      <div className="text-[11px] text-slate-400">Anomaly Score</div>
                    </div>
                    <span
                      className="text-xs capitalize px-2.5 py-1 rounded-full font-medium"
                      style={{ background: `${col}1F`, color: col }}
                    >
                      {a.severity}
                    </span>
                  </div>
                </div>
              </SpotlightCard>
            )
          }}
        />
      )}
    </div>
  )
}
