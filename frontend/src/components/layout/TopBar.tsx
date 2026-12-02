import { useState, useEffect, useRef } from 'react'
import { Bell, Search, LogOut, HelpCircle, X, FileText, Globe, Tag } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { useNavigate } from 'react-router-dom'
import api from '../../services/api'
import toast from 'react-hot-toast'

interface SearchHit {
  kind: 'claim' | 'source' | 'topic'
  id: string
  label: string
  sub: string
  to: string
}

export default function TopBar() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<SearchHit[]>([])
  const [open, setOpen] = useState(false)
  const [searching, setSearching] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function handleOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false)
      }
    }
    document.addEventListener('mousedown', handleOutside)
    return () => document.removeEventListener('mousedown', handleOutside)
  }, [])

  useEffect(() => {
    const q = query.trim().toLowerCase()
    if (q.length < 2) {
      setResults([])
      setOpen(false)
      return
    }
    const timer = setTimeout(async () => {
      setSearching(true)
      try {
        const [claimsRes, sourcesRes, topicsRes] = await Promise.allSettled([
          api.get('/claims?limit=50'),
          api.get('/analytics/sources'),
          api.get('/analytics/topics'),
        ])
        const hits: SearchHit[] = []
        if (claimsRes.status === 'fulfilled' && Array.isArray(claimsRes.value.data)) {
          for (const c of claimsRes.value.data) {
            if ((c.claim_text || '').toLowerCase().includes(q)) {
              hits.push({
                kind: 'claim',
                id: c.claim_id,
                label: c.claim_text,
                sub: `Claim · ${String(c.verification_status || '').replace(/_/g, ' ')}`,
                to: `/app/claims?claimId=${c.claim_id}`,
              })
            }
          }
        }
        if (sourcesRes.status === 'fulfilled' && Array.isArray(sourcesRes.value.data)) {
          for (const s of sourcesRes.value.data) {
            const name = s.domain || s.source_name || ''
            if (name.toLowerCase().includes(q)) {
              hits.push({
                kind: 'source',
                id: name,
                label: name,
                sub: `Source · ${s.claim_count ?? s.count ?? 0} references`,
                to: '/app/sources',
              })
            }
          }
        }
        if (topicsRes.status === 'fulfilled' && Array.isArray(topicsRes.value.data)) {
          for (const t of topicsRes.value.data) {
            const topic = t.topic || t.name || ''
            if (topic.toLowerCase().includes(q)) {
              hits.push({
                kind: 'topic',
                id: topic,
                label: topic,
                sub: `Topic · ${t.count ?? 0} claims`,
                to: '/app/topics',
              })
            }
          }
        }
        setResults(hits.slice(0, 8))
        setOpen(true)
      } catch {
        // ignore
      } finally {
        setSearching(false)
      }
    }, 250)
    return () => clearTimeout(timer)
  }, [query])

  function handleKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter' && query.trim()) {
      if (results.length > 0) {
        navigate(results[0].to)
        setOpen(false)
      } else {
        navigate(`/app/claims?q=${encodeURIComponent(query.trim())}`)
        setOpen(false)
      }
    } else if (e.key === 'Escape') {
      setOpen(false)
    }
  }

  async function handleLogout() {
    await logout()
    navigate('/login')
    toast.success('Logged out')
  }

  const iconFor = (kind: SearchHit['kind']) => {
    if (kind === 'claim') return <FileText size={14} style={{ color: '#38BDF8' }} />
    if (kind === 'source') return <Globe size={14} style={{ color: '#22C55E' }} />
    return <Tag size={14} style={{ color: '#F59E0B' }} />
  }

  return (
    <header
      className="h-16 flex items-center justify-between px-6 flex-shrink-0 relative z-30"
      style={{ background: '#111827', borderBottom: '1px solid rgba(56,189,248,0.1)' }}
    >
      <div ref={containerRef} className="relative flex items-center gap-3 flex-1 max-w-md">
        <Search size={16} style={{ color: '#94A3B8' }} />
        <input
          type="text"
          value={query}
          onChange={e => setQuery(e.target.value)}
          onFocus={() => { if (results.length > 0) setOpen(true) }}
          onKeyDown={handleKeyDown}
          placeholder="Search claims, sources, topics..."
          className="bg-transparent text-sm outline-none flex-1"
          style={{ color: '#F8FAFC' }}
        />
        {query && (
          <button
            onClick={() => { setQuery(''); setResults([]); setOpen(false) }}
            className="p-1 rounded hover:bg-bg-secondary"
            title="Clear search"
          >
            <X size={14} style={{ color: '#94A3B8' }} />
          </button>
        )}

        {open && (
          <div
            className="absolute left-0 right-0 top-10 rounded-lg shadow-xl overflow-hidden border z-50"
            style={{ background: '#0F172A', borderColor: 'rgba(56,189,248,0.25)' }}
          >
            {searching ? (
              <div className="px-4 py-3 text-xs" style={{ color: '#94A3B8' }}>Searching...</div>
            ) : results.length === 0 ? (
              <button
                onClick={() => { navigate(`/app/claims?q=${encodeURIComponent(query.trim())}`); setOpen(false) }}
                className="w-full text-left px-4 py-3 text-xs hover:bg-slate-800/70 transition-colors"
                style={{ color: '#94A3B8' }}
              >
                No existing match — press Enter to analyze &ldquo;{query.trim()}&rdquo;
              </button>
            ) : (
              <div className="max-h-72 overflow-y-auto divide-y divide-slate-800">
                {results.map((hit, idx) => (
                  <button
                    key={`${hit.kind}-${hit.id}-${idx}`}
                    onClick={() => { navigate(hit.to); setOpen(false) }}
                    className="w-full text-left px-3.5 py-2.5 flex items-start gap-2.5 hover:bg-slate-800/70 transition-colors"
                  >
                    <span className="mt-0.5 flex-shrink-0">{iconFor(hit.kind)}</span>
                    <div className="min-w-0 flex-1">
                      <div className="text-xs font-medium text-white truncate">{hit.label}</div>
                      <div className="text-[11px] capitalize" style={{ color: '#94A3B8' }}>{hit.sub}</div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      <div className="flex items-center gap-4">
        <button onClick={() => navigate('/app/alerts')} className="relative p-2 rounded-lg hover:bg-bg-secondary transition-colors" title="Alerts">
          <Bell size={18} style={{ color: '#94A3B8' }} />
          <span className="absolute top-1 right-1 w-2 h-2 bg-danger rounded-full" />
        </button>
        <button onClick={() => navigate('/app/investigations')} className="p-2 rounded-lg hover:bg-bg-secondary transition-colors" title="Investigations">
          <HelpCircle size={18} style={{ color: '#94A3B8' }} />
        </button>
        <button onClick={handleLogout} className="p-2 rounded-lg hover:bg-bg-secondary transition-colors" title="Logout">
          <LogOut size={18} style={{ color: '#94A3B8' }} />
        </button>
      </div>
    </header>
  )
}
