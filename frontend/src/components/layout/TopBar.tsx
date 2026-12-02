import { useState, useEffect, useRef } from 'react'
import { Bell, Search, LogOut, FolderOpen, X, FileText, Globe, Tag } from 'lucide-react'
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
        if (sourcesRes.status === 'fulfilled') {
          const list = Array.isArray(sourcesRes.value.data) ? sourcesRes.value.data : sourcesRes.value.data?.sources || []
          for (const s of list) {
            const name = s.domain || s.name || s.source_name || ''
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
        if (topicsRes.status === 'fulfilled') {
          const list = Array.isArray(topicsRes.value.data) ? topicsRes.value.data : topicsRes.value.data?.topics || []
          for (const t of list) {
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
    if (kind === 'claim') return <FileText size={14} className="text-pink-400" />
    if (kind === 'source') return <Globe size={14} className="text-emerald-400" />
    return <Tag size={14} className="text-amber-400" />
  }

  return (
    <header
      className="h-16 flex items-center justify-between px-6 flex-shrink-0 relative z-30 backdrop-blur-xl"
      style={{
        background: 'rgba(12, 10, 24, 0.80)',
        borderBottom: '1px solid rgba(168, 85, 247, 0.14)',
      }}
    >
      <div
        ref={containerRef}
        className="relative flex items-center gap-2.5 flex-1 max-w-md px-3.5 py-2 rounded-xl bg-purple-950/30 border border-purple-400/20 focus-within:border-pink-400/60 transition-colors"
      >
        <Search size={15} className="text-purple-300/70 flex-shrink-0" />
        <input
          type="text"
          value={query}
          onChange={e => setQuery(e.target.value)}
          onFocus={() => { if (results.length > 0) setOpen(true) }}
          onKeyDown={handleKeyDown}
          placeholder="Search claims, sources, topics..."
          className="bg-transparent text-sm outline-none flex-1 text-slate-100 placeholder:text-slate-500"
        />
        {query && (
          <button
            onClick={() => { setQuery(''); setResults([]); setOpen(false) }}
            className="p-0.5 rounded hover:bg-purple-900/50 text-slate-400"
            title="Clear search"
          >
            <X size={14} />
          </button>
        )}

        {open && (
          <div
            className="absolute left-0 right-0 top-12 rounded-xl shadow-2xl overflow-hidden border border-purple-400/30 z-50 backdrop-blur-2xl"
            style={{ background: 'rgba(13, 11, 26, 0.97)' }}
          >
            {searching ? (
              <div className="px-4 py-3 text-xs text-slate-400">Searching...</div>
            ) : results.length === 0 ? (
              <button
                onClick={() => { navigate(`/app/claims?q=${encodeURIComponent(query.trim())}`); setOpen(false) }}
                className="w-full text-left px-4 py-3 text-xs text-slate-300 hover:bg-purple-500/15 transition-colors"
              >
                No existing match — press Enter to analyze &ldquo;{query.trim()}&rdquo;
              </button>
            ) : (
              <div className="max-h-72 overflow-y-auto divide-y divide-purple-900/40">
                {results.map((hit, idx) => (
                  <button
                    key={`${hit.kind}-${hit.id}-${idx}`}
                    onClick={() => { navigate(hit.to); setOpen(false) }}
                    className="w-full text-left px-3.5 py-2.5 flex items-start gap-2.5 hover:bg-pink-500/10 transition-colors"
                  >
                    <span className="mt-0.5 flex-shrink-0">{iconFor(hit.kind)}</span>
                    <div className="min-w-0 flex-1">
                      <div className="text-xs font-medium text-white truncate">{hit.label}</div>
                      <div className="text-[11px] capitalize text-slate-400">{hit.sub}</div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      <div className="flex items-center gap-2">
        <button
          onClick={() => navigate('/app/alerts')}
          className="relative p-2.5 rounded-xl bg-purple-950/30 border border-purple-400/15 hover:border-pink-400/45 transition-colors"
          title="Anomaly Alerts"
        >
          <Bell size={17} className="text-purple-200" />
          <span className="absolute top-2 right-2 w-2 h-2 bg-pink-500 rounded-full animate-pulse" />
        </button>
        <button
          onClick={() => navigate('/app/investigations')}
          className="p-2.5 rounded-xl bg-purple-950/30 border border-purple-400/15 hover:border-purple-400/45 transition-colors"
          title="Investigations"
        >
          <FolderOpen size={17} className="text-purple-200" />
        </button>
        <button
          onClick={handleLogout}
          className="p-2.5 rounded-xl bg-purple-950/30 border border-purple-400/15 hover:border-rose-400/50 hover:text-rose-300 transition-colors text-purple-200"
          title="Logout"
        >
          <LogOut size={17} />
        </button>
      </div>
    </header>
  )
}
