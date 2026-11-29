import { useEffect, useState } from 'react'
import { FileText, Download, Plus } from 'lucide-react'
import api from '../../services/api'
import toast from 'react-hot-toast'

export default function ReportsPage() {
  const [claimId, setClaimId] = useState('')
  const [format, setFormat] = useState('pdf')
  const [generating, setGenerating] = useState(false)
  const [reports, setReports] = useState<any[]>([])

  useEffect(() => {
    api.get('/reports').then(r => setReports(r.data)).catch(() => {})
  }, [])

  async function generate() {
    if (!claimId) {
      toast.error('Enter a claim ID')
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
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Reports</h1>
        <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>Generate and download investigation reports (PDF, CSV, JSON)</p>
      </div>
      <div className="card space-y-4">
        <h2 className="font-semibold">Generate New Report</h2>
        <div className="flex gap-3">
          <input
            value={claimId}
            onChange={e => setClaimId(e.target.value)}
            placeholder="Claim ID (UUID)"
            className="flex-1 px-4 py-2.5 rounded-lg text-sm outline-none"
            style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)', color: '#F8FAFC' }}
          />
          <select
            value={format}
            onChange={e => setFormat(e.target.value)}
            className="px-4 py-2.5 rounded-lg text-sm outline-none"
            style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)', color: '#F8FAFC' }}
          >
            <option value="pdf">PDF</option>
            <option value="json">JSON</option>
            <option value="csv">CSV</option>
          </select>
          <button onClick={generate} disabled={generating} className="btn-primary flex items-center gap-2 px-5">
            <Plus size={16} /> {generating ? 'Generating...' : 'Generate'}
          </button>
        </div>
      </div>
      {reports.length > 0 && (
        <div className="space-y-3">
          {reports.map(r => (
            <div key={r.report_id} className="card flex items-center justify-between">
              <div className="flex items-center gap-3">
                <FileText size={20} style={{ color: '#38BDF8' }} />
                <div>
                  <div className="text-sm font-medium">{r.report_id.slice(0, 16)}...</div>
                  <div className="text-xs" style={{ color: '#94A3B8' }}>
                    {r.format.toUpperCase()} · {new Date(r.created_at).toLocaleString()}
                  </div>
                </div>
              </div>
              <button onClick={() => download(r.report_id, r.format)} className="btn-outline flex items-center gap-2 text-sm px-4 py-2">
                <Download size={16} /> Download
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
