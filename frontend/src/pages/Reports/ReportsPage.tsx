import { useEffect, useState } from 'react'
import { FileText, Download, Plus } from 'lucide-react'
import api from '../../services/api'
import { BlurText, GradientText, SpotlightCard, AnimatedList, StarBorder, AnimatedContent, Magnet } from '../../components/reactbits'
import toast from 'react-hot-toast'

export default function ReportsPage() {
  const [claimId, setClaimId] = useState('')
  const [claims, setClaims] = useState<any[]>([])
  const [format, setFormat] = useState('pdf')
  const [generating, setGenerating] = useState(false)
  const [reports, setReports] = useState<any[]>([])

  useEffect(() => {
    Promise.all([api.get('/reports'), api.get('/claims?limit=50')])
      .then(([r, c]) => {
        setReports(r.data || [])
        setClaims(c.data || [])
        if (c.data?.length > 0) setClaimId(c.data[0].claim_id)
      })
      .catch(() => {})
  }, [])

  async function generate() {
    if (!claimId) {
      toast.error('Select a claim')
      return
    }
    setGenerating(true)
    try {
      const r = await api.post(`/reports?claim_id=${claimId}&format=${format}`)
      toast.success('Report generated!')
      setReports(prev => [{ report_id: r.data.report_id, format, created_at: new Date().toISOString() }, ...prev])
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'Failed')
    } finally {
      setGenerating(false)
    }
  }

  async function download(id: string, fmt: string) {
    try {
      const r = await api.get(`/reports/${id}/download?format=${fmt}`, { responseType: 'blob' })
      const url = URL.createObjectURL(r.data)
      const a = document.createElement('a')
      a.href = url
      a.download = `report_${id}.${fmt}`
      a.click()
    } catch {
      toast.error('Download failed')
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <AnimatedContent>
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-extrabold text-white">
            <BlurText text="Investigation" as="span" />{' '}
            <GradientText>Reports</GradientText>
          </h1>
          <p className="text-sm mt-1 text-slate-400">
            Generate and download formatted investigation reports (PDF, CSV, JSON)
          </p>
        </div>
      </AnimatedContent>

      <AnimatedContent delay={0.08}>
        <SpotlightCard className="space-y-4">
          <h2 className="font-display font-semibold text-white">Generate New Report</h2>
          <div className="flex flex-col sm:flex-row gap-3">
            <select
              value={claimId}
              onChange={e => setClaimId(e.target.value)}
              className="input-dark flex-1 px-3.5 py-2.5 text-sm"
            >
              {claims.length === 0 ? (
                <option value="">No claims available yet</option>
              ) : (
                claims.map((c: any) => (
                  <option key={c.claim_id} value={c.claim_id}>
                    {c.claim_text.length > 75 ? `${c.claim_text.slice(0, 75)}...` : c.claim_text} ({c.verification_status.replace(/_/g, ' ')})
                  </option>
                ))
              )}
            </select>
            <select
              value={format}
              onChange={e => setFormat(e.target.value)}
              className="input-dark px-4 py-2.5 text-sm"
            >
              <option value="pdf">PDF</option>
              <option value="json">JSON</option>
              <option value="csv">CSV</option>
            </select>
            <Magnet>
              <StarBorder color="#EC4899">
                <button onClick={generate} disabled={generating} className="btn-primary flex items-center justify-center gap-2 px-5 py-2.5">
                  <Plus size={16} /> {generating ? 'Generating...' : 'Generate'}
                </button>
              </StarBorder>
            </Magnet>
          </div>
        </SpotlightCard>
      </AnimatedContent>

      {reports.length > 0 && (
        <AnimatedList
          items={reports}
          keyExtractor={(r: any) => r.report_id}
          renderItem={(r: any) => (
            <SpotlightCard className="p-4">
              <div className="flex items-center justify-between gap-4">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="p-2.5 rounded-xl bg-pink-500/15 border border-pink-400/25">
                    <FileText size={18} className="text-pink-400" />
                  </div>
                  <div className="min-w-0">
                    <div className="text-sm font-mono font-medium text-white truncate">
                      RPT-{String(r.report_id).slice(0, 8).toUpperCase()}
                    </div>
                    <div className="text-xs text-slate-400">
                      {String(r.format || 'pdf').toUpperCase()} · {new Date(r.created_at).toLocaleString()}
                    </div>
                  </div>
                </div>
                <button
                  onClick={() => download(r.report_id, r.format)}
                  className="btn-outline flex items-center gap-2 text-xs px-4 py-2"
                >
                  <Download size={14} /> Download
                </button>
              </div>
            </SpotlightCard>
          )}
        />
      )}
    </div>
  )
}
