import { useEffect, useState } from 'react'
import { Plus, FolderOpen } from 'lucide-react'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import toast from 'react-hot-toast'

export default function InvestigationsPage() {
  const [investigations, setInvestigations] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [showCreate, setShowCreate] = useState(false)
  const [claimId, setClaimId] = useState('')

  useEffect(() => {
    load()
  }, [])

  async function load() {
    try {
      const r = await api.get('/investigations')
      setInvestigations(r.data)
    } catch {
      // ignore
    }
    setLoading(false)
  }

  async function createInvestigation() {
    if (!claimId) {
      toast.error('Enter a claim ID')
      return
    }
    try {
      await api.post('/investigations', { claim_id: claimId, priority: 'medium' })
      toast.success('Investigation created')
      setShowCreate(false)
      setClaimId('')
      load()
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'Failed')
    }
  }

  const statusColor = (s: string) => ({ open: '#38BDF8', in_progress: '#F59E0B', closed: '#22C55E', archived: '#94A3B8' }[s] || '#94A3B8')
  const priorityColor = (p: string) => ({ high: '#EF4444', medium: '#F59E0B', low: '#22C55E' }[p] || '#94A3B8')

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Investigations</h1>
          <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>Manage and track active claim investigations</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="btn-primary flex items-center gap-2">
          <Plus size={18} /> New Investigation
        </button>
      </div>

      {showCreate && (
        <div className="card border" style={{ borderColor: '#38BDF8' }}>
          <h3 className="font-semibold mb-4">Create Investigation</h3>
          <div className="flex gap-3">
            <input
              value={claimId}
              onChange={e => setClaimId(e.target.value)}
              placeholder="Claim UUID"
              className="flex-1 px-4 py-2.5 rounded-lg text-sm outline-none"
              style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)', color: '#F8FAFC' }}
            />
            <button onClick={createInvestigation} className="btn-primary px-6">Create</button>
            <button onClick={() => setShowCreate(false)} className="btn-outline px-6">Cancel</button>
          </div>
        </div>
      )}

      {loading ? (
        <LoadingSpinner />
      ) : investigations.length === 0 ? (
        <div className="card text-center py-16">
          <FolderOpen size={48} className="mx-auto mb-4" style={{ color: '#94A3B8' }} />
          <p style={{ color: '#94A3B8' }}>No investigations yet. Submit a claim and create one.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {investigations.map((inv: any) => (
            <div key={inv.investigation_id} className="card flex items-center justify-between hover:border-accent transition-colors">
              <div>
                <div className="font-medium text-sm">{inv.investigation_id.slice(0, 8)}...</div>
                <div className="text-xs mt-1" style={{ color: '#94A3B8' }}>
                  Claim: {inv.claim_id.slice(0, 8)}... · {new Date(inv.created_at).toLocaleDateString()}
                </div>
              </div>
              <div className="flex items-center gap-3">
                <span className="text-xs capitalize px-2 py-1 rounded" style={{ background: `${priorityColor(inv.priority)}18`, color: priorityColor(inv.priority) }}>
                  {inv.priority}
                </span>
                <span className="text-xs capitalize px-2 py-1 rounded" style={{ background: `${statusColor(inv.status)}18`, color: statusColor(inv.status) }}>
                  {inv.status}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
