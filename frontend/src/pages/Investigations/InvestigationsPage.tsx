import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, FolderOpen, ExternalLink } from 'lucide-react'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import StatusBadge from '../../components/common/StatusBadge'
import { BlurText, GradientText, SpotlightCard, DecryptedText, AnimatedList, AnimatedContent, Magnet } from '../../components/reactbits'
import toast from 'react-hot-toast'

export default function InvestigationsPage() {
  const navigate = useNavigate()
  const [investigations, setInvestigations] = useState<any[]>([])
  const [claims, setClaims] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [showCreate, setShowCreate] = useState(false)
  const [claimId, setClaimId] = useState('')
  const [priority, setPriority] = useState<'low' | 'medium' | 'high'>('medium')
  const [notes, setNotes] = useState('')

  useEffect(() => {
    load()
  }, [])

  async function load() {
    try {
      const [invRes, claimsRes] = await Promise.all([
        api.get('/investigations'),
        api.get('/claims?limit=50'),
      ])
      setInvestigations(invRes.data)
      setClaims(claimsRes.data)
      if (!claimId && claimsRes.data.length > 0) {
        setClaimId(claimsRes.data[0].claim_id)
      }
    } catch {
      // ignore
    }
    setLoading(false)
  }

  async function createInvestigation() {
    if (!claimId) {
      toast.error('Select a claim to investigate')
      return
    }
    try {
      await api.post('/investigations', {
        claim_id: claimId,
        priority,
        notes: notes.trim() || undefined,
      })
      toast.success('Investigation case opened')
      setShowCreate(false)
      setNotes('')
      load()
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'Failed to create investigation')
    }
  }

  async function updateStatus(invId: string, status: string) {
    try {
      await api.patch(`/investigations/${invId}`, { status })
      toast.success(`Status updated to ${status.replace('_', ' ')}`)
      setInvestigations(prev =>
        prev.map(inv => (inv.investigation_id === invId ? { ...inv, status } : inv))
      )
    } catch {
      toast.error('Failed to update status')
    }
  }

  const priorityColor = (p: string) =>
    ({ high: '#F43F5E', medium: '#F59E0B', low: '#10B981' }[p] || '#9CA3AF')

  return (
    <div className="space-y-6">
      <AnimatedContent>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-display text-2xl md:text-3xl font-extrabold text-white">
              <BlurText text="Case" as="span" />{' '}
              <GradientText>Investigations</GradientText>
            </h1>
            <p className="text-sm mt-1 text-slate-400">
              Track and triage active claim verification cases
            </p>
          </div>
          <Magnet>
            <button onClick={() => setShowCreate(true)} className="btn-primary flex items-center gap-2">
              <Plus size={18} /> New Investigation
            </button>
          </Magnet>
        </div>
      </AnimatedContent>

      {showCreate && (
        <AnimatedContent>
          <SpotlightCard className="border-pink-400/40 space-y-4">
            <h3 className="font-display font-semibold text-white">Open New Investigation Case</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div className="md:col-span-2">
                <label className="block text-xs mb-1 text-slate-400">Select Claim</label>
                <select
                  value={claimId}
                  onChange={e => setClaimId(e.target.value)}
                  className="input-dark w-full px-3 py-2.5 text-sm"
                >
                  {claims.length === 0 ? (
                    <option value="">No claims submitted yet</option>
                  ) : (
                    claims.map((c: any) => (
                      <option key={c.claim_id} value={c.claim_id}>
                        {c.claim_text.length > 85 ? `${c.claim_text.slice(0, 85)}...` : c.claim_text} ({c.verification_status.replace(/_/g, ' ')})
                      </option>
                    ))
                  )}
                </select>
              </div>
              <div>
                <label className="block text-xs mb-1 text-slate-400">Priority</label>
                <select
                  value={priority}
                  onChange={e => setPriority(e.target.value as 'low' | 'medium' | 'high')}
                  className="input-dark w-full px-3 py-2.5 text-sm"
                >
                  <option value="high">High Priority</option>
                  <option value="medium">Medium Priority</option>
                  <option value="low">Low Priority</option>
                </select>
              </div>
            </div>
            <div>
              <label className="block text-xs mb-1 text-slate-400">Analyst Notes (optional)</label>
              <input
                value={notes}
                onChange={e => setNotes(e.target.value)}
                placeholder="e.g., Check primary wire sources and publication timestamps..."
                className="input-dark w-full px-3 py-2.5 text-sm"
              />
            </div>
            <div className="flex gap-3 justify-end pt-2">
              <button onClick={() => setShowCreate(false)} className="btn-outline px-5">Cancel</button>
              <button onClick={createInvestigation} className="btn-primary px-6">Create Case</button>
            </div>
          </SpotlightCard>
        </AnimatedContent>
      )}

      {loading ? (
        <LoadingSpinner />
      ) : investigations.length === 0 ? (
        <SpotlightCard className="text-center py-16">
          <FolderOpen size={48} className="mx-auto mb-4 text-purple-400" />
          <p className="text-slate-400">No investigations yet. Submit a claim and click New Investigation.</p>
        </SpotlightCard>
      ) : (
        <AnimatedList
          items={investigations}
          keyExtractor={(inv: any) => inv.investigation_id}
          renderItem={(inv: any) => {
            const caseCode = inv.case_code || `CASE-${inv.investigation_id.slice(0, 6).toUpperCase()}`
            return (
              <SpotlightCard className="p-5">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 flex-wrap mb-1.5">
                      <span className="text-xs font-mono font-semibold px-2.5 py-0.5 rounded-full bg-pink-500/15 text-pink-300 border border-pink-400/25">
                        <DecryptedText text={caseCode} speed={20} />
                      </span>
                      {inv.verification_status && <StatusBadge status={inv.verification_status} />}
                      <span className="text-xs text-slate-400">
                        Opened {new Date(inv.created_at).toLocaleDateString()}
                      </span>
                    </div>
                    <div className="font-medium text-sm text-white truncate" title={inv.claim_text}>
                      {inv.claim_text || `Claim ${inv.claim_id.slice(0, 8)}`}
                    </div>
                    {inv.notes && (
                      <div className="text-xs mt-1 truncate text-slate-400">
                        Notes: {inv.notes}
                      </div>
                    )}
                  </div>

                  <div className="flex items-center gap-3 flex-shrink-0">
                    <span
                      className="text-xs capitalize px-2.5 py-1 rounded-full font-medium"
                      style={{ background: `${priorityColor(inv.priority)}18`, color: priorityColor(inv.priority) }}
                    >
                      {inv.priority}
                    </span>
                    <select
                      value={inv.status}
                      onChange={e => updateStatus(inv.investigation_id, e.target.value)}
                      className="input-dark text-xs px-2.5 py-1.5 cursor-pointer"
                    >
                      <option value="open">Open</option>
                      <option value="in_progress">In Progress</option>
                      <option value="closed">Closed</option>
                      <option value="archived">Archived</option>
                    </select>
                    <button
                      onClick={() => navigate(`/app/claims?claimId=${inv.claim_id}`)}
                      className="btn-outline text-xs px-3 py-1.5 flex items-center gap-1"
                      title="Open claim analysis"
                    >
                      Inspect <ExternalLink size={12} />
                    </button>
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
