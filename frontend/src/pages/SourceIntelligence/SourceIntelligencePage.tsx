import { useEffect, useState } from 'react'
import { Globe, Search, ExternalLink } from 'lucide-react'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import { BlurText, GradientText, SpotlightCard, AnimatedList, CountUp, AnimatedContent } from '../../components/reactbits'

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
      <AnimatedContent>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-display text-2xl md:text-3xl font-extrabold text-white">
              <BlurText text="Source" as="span" />{' '}
              <GradientText>Intelligence</GradientText>
            </h1>
            <p className="text-sm mt-1 text-slate-400">
              Observed domains & external references linked to analyzed claims
            </p>
          </div>
          <div className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-purple-950/30 border border-purple-400/20 focus-within:border-pink-400/60">
            <Search size={16} className="text-purple-300/70" />
            <input
              value={query}
              onChange={e => setQuery(e.target.value)}
              placeholder="Filter domain or type..."
              className="bg-transparent text-sm outline-none text-slate-100 placeholder:text-slate-500"
            />
          </div>
        </div>
      </AnimatedContent>

      <div className="p-3.5 rounded-xl text-sm bg-amber-500/10 border border-amber-400/25 text-amber-300">
        Source activity data reflects observed references in analyzed claims. Activity volume alone does not assign source credibility.
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : filtered.length === 0 ? (
        <SpotlightCard className="text-center py-12 text-slate-400">
          No sources observed yet. Analyze claims or URLs to populate real source records.
        </SpotlightCard>
      ) : (
        <AnimatedList
          items={filtered}
          keyExtractor={(s: any) => s.domain}
          renderItem={(s: any) => (
            <SpotlightCard className="p-5">
              <div className="flex items-center justify-between gap-4">
                <div className="flex items-center gap-4 min-w-0">
                  <div className="w-11 h-11 rounded-xl flex items-center justify-center bg-pink-500/15 border border-pink-400/25 flex-shrink-0">
                    <Globe size={20} className="text-pink-400" />
                  </div>
                  <div className="min-w-0">
                    <div className="font-medium text-white flex items-center gap-2 truncate">
                      {s.name}
                      {s.url && (
                        <a href={s.url} target="_blank" rel="noopener noreferrer" className="text-pink-400 hover:text-pink-300">
                          <ExternalLink size={13} />
                        </a>
                      )}
                    </div>
                    <div className="text-xs text-slate-400 truncate">
                      {s.domain} · {s.type?.replace('_', ' ')}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-6 flex-shrink-0">
                  <div className="text-center">
                    <div className="text-lg font-extrabold font-display text-pink-400">
                      <CountUp to={Number(s.claim_count || 0)} />
                    </div>
                    <div className="text-[11px] text-slate-400">References</div>
                  </div>
                  <span
                    className="text-xs px-3 py-1 rounded-full capitalize font-medium"
                    style={{
                      background: s.status === 'verified_ref' ? 'rgba(16,185,129,0.16)' : 'rgba(168,85,247,0.16)',
                      color: s.status === 'verified_ref' ? '#6EE7B7' : '#D8B4FE',
                    }}
                  >
                    {s.status.replace('_', ' ')}
                  </span>
                </div>
              </div>
            </SpotlightCard>
          )}
        />
      )}
    </div>
  )
}
