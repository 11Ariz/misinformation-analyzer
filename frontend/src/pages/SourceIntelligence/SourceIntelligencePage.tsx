import { useEffect, useState } from 'react'
import { Globe, Search, ExternalLink } from 'lucide-react'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'

export default function SourceIntelligencePage() {
  const [sources, setSources] = useState<any[]>([])
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .get('/analytics/sources')
      .then(r => setSources(r.data.sources || []))
      .finally(() => setLoading(false))
  }, [])

  const filtered = sources.filter(
    s =>
      s.name?.toLowerCase().includes(query.toLowerCase()) ||
      s.domain?.toLowerCase().includes(query.toLowerCase()) ||
      s.type?.toLowerCase().includes(query.toLowerCase())
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Source Intelligence</h1>
          <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>Observed domains & external references linked to analyzed claims</p>
        </div>
        <div className="flex items-center gap-2 px-3 py-2 rounded-lg" style={{ background: '#151F32', border: '1px solid rgba(56,189,248,0.2)' }}>
          <Search size={16} style={{ color: '#94A3B8' }} />
          <input
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Filter domain or type..."
            className="bg-transparent text-sm outline-none"
            style={{ color: '#F8FAFC' }}
          />
        </div>
      </div>

      <div className="p-3 rounded-lg text-sm" style={{ background: 'rgba(245,158,11,0.08)', border: '1px solid rgba(245,158,11,0.2)', color: '#F59E0B' }}>
        Source activity data reflects observed references in analyzed claims. Activity volume alone does not assign source credibility.
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : filtered.length === 0 ? (
        <div className="card text-center py-12" style={{ color: '#94A3B8' }}>
          No sources observed yet. Analyze claims or URLs to populate real source records.
        </div>
      ) : (
        <div className="grid gap-4">
          {filtered.map(s => (
            <div key={s.domain} className="card flex items-center justify-between hover:border-accent transition-colors">
              <div className="flex items-center gap-4">
                <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: 'rgba(56,189,248,0.1)' }}>
                  <Globe size={20} style={{ color: '#38BDF8' }} />
                </div>
                <div>
                  <div className="font-medium flex items-center gap-2">
                    {s.name}
                    {s.url && (
                      <a href={s.url} target="_blank" rel="noopener noreferrer" style={{ color: '#38BDF8' }}>
                        <ExternalLink size={13} />
                      </a>
                    )}
                  </div>
                  <div className="text-sm" style={{ color: '#94A3B8' }}>{s.domain} · {s.type?.replace('_', ' ')}</div>
                </div>
              </div>
              <div className="flex items-center gap-6">
                <div className="text-center">
                  <div className="text-lg font-bold" style={{ color: '#38BDF8' }}>{s.claim_count}</div>
                  <div className="text-xs" style={{ color: '#94A3B8' }}>References</div>
                </div>
                <span
                  className="text-xs px-2.5 py-1 rounded capitalize"
                  style={{
                    background: s.status === 'verified_ref' ? 'rgba(34,197,94,0.1)' : 'rgba(56,189,248,0.1)',
                    color: s.status === 'verified_ref' ? '#22C55E' : '#38BDF8',
                  }}
                >
                  {s.status.replace('_', ' ')}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
