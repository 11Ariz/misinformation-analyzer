import { useEffect, useState } from 'react'
import { AlertTriangle } from 'lucide-react'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/analytics/anomalies').then(r => setAlerts(r.data.anomalies || [])).finally(() => setLoading(false))
  }, [])

  const severityColor = (s: string) => ({ high: '#EF4444', medium: '#F59E0B', low: '#22C55E' }[s] || '#94A3B8')

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Anomaly Alerts</h1>
        <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>Detected unusual propagation patterns and spikes</p>
      </div>
      <div className="p-3 rounded-lg text-xs" style={{ background: 'rgba(56,189,248,0.05)', border: '1px solid rgba(56,189,248,0.1)', color: '#94A3B8' }}>
        Anomalies indicate unusual statistical deviations in claim activity. They do not automatically imply coordinated or malicious behavior.
      </div>
      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="space-y-4">
          {alerts.map((a: any, i: number) => (
            <div key={i} className="card border-l-4" style={{ borderLeftColor: severityColor(a.severity) }}>
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-3">
                  <AlertTriangle size={20} style={{ color: severityColor(a.severity), flexShrink: 0 }} />
                  <div>
                    <div className="font-medium">{a.description}</div>
                    <div className="text-sm mt-1" style={{ color: '#94A3B8' }}>{new Date(a.detected_at).toLocaleString()}</div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <div className="text-lg font-bold" style={{ color: severityColor(a.severity) }}>{(a.anomaly_score * 100).toFixed(0)}</div>
                    <div className="text-xs" style={{ color: '#94A3B8' }}>Anomaly Score</div>
                  </div>
                  <span
                    className="text-xs capitalize px-2 py-1 rounded"
                    style={{ background: `${severityColor(a.severity)}18`, color: severityColor(a.severity) }}
                  >
                    {a.severity}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
