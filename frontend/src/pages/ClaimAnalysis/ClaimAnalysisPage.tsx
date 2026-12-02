import { useState, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Search, Link as LinkIcon, Upload, AlertCircle, Clock, ExternalLink, CheckCircle2, XCircle, MinusCircle, GitCompare } from 'lucide-react'
import api, { getErrorMessage } from '../../services/api'
import toast from 'react-hot-toast'
import StatusBadge from '../../components/common/StatusBadge'
import {
  BlurText,
  SpotlightCard,
  TiltedCard,
  GradientText,
  AnimatedList,
  StarBorder,
  CountUp,
  AnimatedContent,
  Magnet,
} from '../../components/reactbits'

const TIER_LABELS: Record<string, { label: string; color: string }> = {
  fact_checker: { label: 'Fact Checker', color: '#EC4899' },
  scientific_authority: { label: 'Scientific / Gov', color: '#10B981' },
  established_news: { label: 'News Agency', color: '#A855F7' },
  web: { label: 'Web Source', color: '#9CA3AF' },
}

export default function ClaimAnalysisPage() {
  const [searchParams] = useSearchParams()
  const [claimText, setClaimText] = useState('')
  const [sourceUrl, setSourceUrl] = useState('')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<any>(null)
  const [recentClaims, setRecentClaims] = useState<any[]>([])

  useEffect(() => {
    api.get('/claims?limit=8').then(r => setRecentClaims(r.data)).catch(() => {})
  }, [])

  useEffect(() => {
    const cid = searchParams.get('claimId')
    const q = searchParams.get('q')
    if (cid) {
      api.get(`/claims/${cid}/analysis`)
        .then(r => setResult(r.data))
        .catch(() => toast.error('Analysis not found for that claim'))
    } else if (q) {
      setClaimText(q)
    }
  }, [searchParams])

  async function pollAnalysis(claimId: string) {
    let attempts = 0
    const poll = setInterval(async () => {
      attempts++
      try {
        const r = await api.get(`/claims/${claimId}/analysis`)
        clearInterval(poll)
        setResult(r.data)
        setLoading(false)
        api.get('/claims?limit=8').then(res => setRecentClaims(res.data)).catch(() => {})
      } catch {
        if (attempts > 45) {
          clearInterval(poll)
          setLoading(false)
          toast.error('Analysis is still running — click the claim below in a moment to view results')
        }
      }
    }, 1000)
  }

  async function handleAnalyze() {
    if (!claimText && !sourceUrl && !selectedFile) {
      toast.error('Enter a claim, URL, or select a document')
      return
    }
    setLoading(true)
    try {
      let submitRes
      if (selectedFile) {
        const form = new FormData()
        form.append('file', selectedFile)
        if (claimText) form.append('claim_text', claimText)
        submitRes = await api.post('/claims/upload', form, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      } else {
        submitRes = await api.post('/claims', {
          claim_text: claimText || undefined,
          source_url: sourceUrl || undefined,
        })
      }
      const claimId = submitRes.data.claim_id
      toast.success('Submitted — verifying against live sources & NLI models...')
      pollAnalysis(claimId)
    } catch (err: any) {
      toast.error(getErrorMessage(err, 'Submission failed'))
      setLoading(false)
    }
  }

  async function loadClaimAnalysis(claimId: string) {
    setLoading(true)
    try {
      const r = await api.get(`/claims/${claimId}/analysis`)
      setResult(r.data)
    } catch {
      toast.error('No analysis available yet')
    } finally {
      setLoading(false)
    }
  }

  const confidenceColor = (score: number) => (score > 0.75 ? '#10B981' : score > 0.55 ? '#F59E0B' : '#F43F5E')

  const stanceIcon = (stance: string) => {
    if (stance === 'supporting') return <CheckCircle2 size={16} style={{ color: '#10B981', flexShrink: 0 }} />
    if (stance === 'contradicting') return <XCircle size={16} style={{ color: '#F43F5E', flexShrink: 0 }} />
    return <MinusCircle size={16} style={{ color: '#9CA3AF', flexShrink: 0 }} />
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <AnimatedContent>
        <div>
          <h1 className="font-display text-2xl md:text-3xl font-extrabold text-white">
            <BlurText text="Claim Analysis &" as="span" />{' '}
            <GradientText>Live Verification</GradientText>
          </h1>
          <p className="text-sm mt-1 text-slate-400">
            Submit a claim, article URL, or document (.pdf, .docx, .csv, .txt) for live evidence retrieval and NLI verification
          </p>
        </div>
      </AnimatedContent>

      <AnimatedContent delay={0.06}>
        <SpotlightCard spotlightColor="rgba(168, 85, 247, 0.22)" className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider mb-2 text-purple-300/80">
              Claim Text
            </label>
            <textarea
              value={claimText}
              onChange={e => setClaimText(e.target.value)}
              rows={3}
              placeholder="e.g., Drinking bleach cures viral infections / WHO study shows seasonal flu vaccine reduces hospitalization..."
              className="input-dark w-full px-4 py-3 text-sm resize-none"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider mb-2 text-purple-300/80">
                Article URL (auto-scrapes safely)
              </label>
              <div className="input-dark flex items-center gap-3 px-4 py-2.5">
                <LinkIcon size={16} className="text-pink-400" />
                <input
                  type="url"
                  value={sourceUrl}
                  onChange={e => setSourceUrl(e.target.value)}
                  placeholder="https://example.com/news-article"
                  className="flex-1 bg-transparent text-sm outline-none text-slate-100 placeholder:text-slate-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider mb-2 text-purple-300/80">
                Upload Document (PDF, DOCX, CSV, TXT)
              </label>
              <label className="input-dark flex items-center gap-3 px-4 py-2.5 cursor-pointer hover:border-pink-400/50">
                <Upload size={16} className="text-purple-400" />
                <span className="text-sm truncate" style={{ color: selectedFile ? '#F8FAFC' : '#9CA3AF' }}>
                  {selectedFile ? selectedFile.name : 'Choose file...'}
                </span>
                <input
                  type="file"
                  accept=".pdf,.txt,.csv,.docx"
                  className="hidden"
                  onChange={e => setSelectedFile(e.target.files?.[0] || null)}
                />
              </label>
            </div>
          </div>

          <div className="flex items-center gap-3 pt-1">
            <Magnet>
              <StarBorder color="#EC4899">
                <button onClick={handleAnalyze} disabled={loading} className="btn-primary flex items-center gap-2 px-6 py-2.5">
                  <Search size={18} />
                  {loading ? 'Verifying with Live Sources & NLI...' : 'Analyze & Verify Claim'}
                </button>
              </StarBorder>
            </Magnet>
            {selectedFile && (
              <button onClick={() => setSelectedFile(null)} className="btn-outline text-xs px-3 py-2">
                Clear file
              </button>
            )}
          </div>
        </SpotlightCard>
      </AnimatedContent>

      {result && (
        <AnimatedContent className="space-y-4">
          <StarBorder className="w-full" color={confidenceColor(result.confidence_score)}>
            <SpotlightCard spotlightColor={`${confidenceColor(result.confidence_score)}26`} className="border-0">
              <div className="flex items-start justify-between mb-3 gap-4">
                <div>
                  <h2 className="font-display font-semibold mb-2 text-white">Verification Result</h2>
                  <StatusBadge status={result.classification} />
                </div>
                <div className="text-right">
                  <div className="text-3xl font-extrabold font-display" style={{ color: confidenceColor(result.confidence_score) }}>
                    <CountUp to={Number((result.confidence_score * 100).toFixed(1))} decimals={1} suffix="%" />
                  </div>
                  <div className="text-xs text-slate-400">Evidence Alignment</div>
                </div>
              </div>
              {result.claim_text && (
                <p className="text-sm font-medium mb-3 text-white">
                  &ldquo;{result.claim_text.slice(0, 350)}{result.claim_text.length > 350 ? '...' : ''}&rdquo;
                </p>
              )}
              <div className="p-4 rounded-xl bg-black/40 border border-purple-400/15">
                <p className="text-sm text-slate-300 leading-relaxed">{result.explanation}</p>
              </div>
              {result.signal_breakdown && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-4">
                  <TiltedCard glareColor="rgba(16,185,129,0.22)" className="p-3.5">
                    <div className="text-xs text-slate-400">NLI Support</div>
                    <div className="text-lg font-bold font-mono text-emerald-400">{result.signal_breakdown.nli_support_score ?? 0}</div>
                  </TiltedCard>
                  <TiltedCard glareColor="rgba(244,63,94,0.22)" className="p-3.5">
                    <div className="text-xs text-slate-400">NLI Contradiction</div>
                    <div className="text-lg font-bold font-mono text-rose-400">{result.signal_breakdown.nli_contradict_score ?? 0}</div>
                  </TiltedCard>
                  <TiltedCard glareColor="rgba(245,158,11,0.22)" className="p-3.5">
                    <div className="text-xs text-slate-400">Fact-Check Debunks</div>
                    <div className="text-lg font-bold font-mono text-amber-400">{result.signal_breakdown.fact_check_false_hits ?? 0}</div>
                  </TiltedCard>
                  <TiltedCard glareColor="rgba(168,85,247,0.25)" className="p-3.5">
                    <div className="text-xs text-slate-400">ML Misinfo Score</div>
                    <div className="text-lg font-bold font-mono text-purple-300">
                      {result.signal_breakdown.calibrated_ml_misinfo_prob != null
                        ? `${(result.signal_breakdown.calibrated_ml_misinfo_prob * 100).toFixed(0)}%`
                        : 'N/A'}
                    </div>
                  </TiltedCard>
                </div>
              )}
              <div className="mt-3 p-3 rounded-xl flex items-start gap-2 bg-amber-500/10 border border-amber-400/20">
                <AlertCircle size={16} className="text-amber-400 flex-shrink-0 mt-0.5" />
                <p className="text-xs text-amber-300">
                  Confidence reflects alignment with retrieved external evidence and calibrated model signals, not an absolute guarantee of truth.
                </p>
              </div>
            </SpotlightCard>
          </StarBorder>

          <SpotlightCard>
            <h3 className="font-display font-semibold mb-3 text-white">
              Retrieved External Evidence ({(result.evidence_items || []).length})
            </h3>
            {(result.evidence_items || []).length === 0 ? (
              <p className="text-sm text-slate-400">No relevant external references were matched for this claim.</p>
            ) : (
              <AnimatedList
                items={result.evidence_items || []}
                keyExtractor={(ev: any, idx: number) => `${ev.url || ev.title || idx}-${idx}`}
                renderItem={(ev: any) => {
                  const tier = TIER_LABELS[ev.source_tier] || TIER_LABELS.web
                  return (
                    <div className="p-3.5 rounded-xl border border-purple-400/15 bg-black/40 hover:border-pink-400/35 transition-colors">
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-start gap-2.5 flex-1">
                          <div className="mt-0.5">{stanceIcon(ev.stance)}</div>
                          <div className="flex-1 min-w-0">
                            <div className="flex flex-wrap items-center gap-2 mb-1">
                              <span className="text-xs px-2.5 py-0.5 rounded-full font-medium" style={{ background: `${tier.color}20`, color: tier.color }}>
                                {tier.label}
                              </span>
                              <span className="text-xs font-medium text-slate-400">{ev.source_name || ev.domain}</span>
                              <span
                                className="text-xs capitalize"
                                style={{ color: ev.stance === 'contradicting' ? '#F43F5E' : ev.stance === 'supporting' ? '#10B981' : '#9CA3AF' }}
                              >
                                · {ev.stance} ({((ev.relevance_score || 0) * 100).toFixed(0)}% match)
                              </span>
                            </div>
                            <div className="text-sm font-medium text-white">{ev.title}</div>
                            <p className="text-xs mt-1 text-slate-400">{ev.snippet}</p>
                          </div>
                        </div>
                        {ev.url && (
                          <a href={ev.url} target="_blank" rel="noopener noreferrer" className="p-1.5 rounded-lg hover:bg-purple-900/40 text-pink-400" title="Open source">
                            <ExternalLink size={15} />
                          </a>
                        )}
                      </div>
                    </div>
                  )
                }}
              />
            )}
          </SpotlightCard>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <TiltedCard className="p-5">
              <h3 className="font-medium mb-2 text-xs uppercase tracking-wider text-slate-400">Sentiment (VADER)</h3>
              <div
                className="text-2xl font-extrabold font-display capitalize"
                style={{ color: result.sentiment === 'negative' ? '#F43F5E' : result.sentiment === 'positive' ? '#10B981' : '#9CA3AF' }}
              >
                {result.sentiment}
              </div>
              <div className="text-xs mt-1 font-mono text-slate-400">Compound: {result.sentiment_score?.toFixed(3)}</div>
            </TiltedCard>
            <TiltedCard className="p-5">
              <h3 className="font-medium mb-3 text-xs uppercase tracking-wider text-slate-400">Keywords</h3>
              <div className="flex flex-wrap gap-1.5">
                {(result.keywords || []).slice(0, 6).map((kw: string) => (
                  <span key={kw} className="text-xs px-2.5 py-1 rounded-full bg-pink-500/15 text-pink-300 border border-pink-400/25">
                    {kw}
                  </span>
                ))}
              </div>
            </TiltedCard>
            <TiltedCard className="p-5">
              <h3 className="font-medium mb-3 text-xs uppercase tracking-wider text-slate-400">Named Entities</h3>
              <div className="flex flex-wrap gap-1.5">
                {(result.entities || []).length > 0 ? (
                  (result.entities || []).map((e: string) => (
                    <span key={e} className="text-xs px-2.5 py-1 rounded-full bg-purple-500/15 text-purple-300 border border-purple-400/25">
                      {e}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-400">None detected</span>
                )}
              </div>
            </TiltedCard>
          </div>

          {(result.similar_claims || []).length > 0 && (
            <SpotlightCard>
              <h3 className="font-display font-semibold mb-3 flex items-center gap-2 text-white">
                <GitCompare size={16} className="text-pink-400" />
                Semantically Similar Claims
              </h3>
              <AnimatedList
                items={result.similar_claims}
                keyExtractor={(sc: any) => sc.claim_id}
                renderItem={(sc: any) => (
                  <div
                    onClick={() => loadClaimAnalysis(sc.claim_id)}
                    className="flex items-center justify-between p-3 rounded-xl cursor-pointer bg-black/40 hover:bg-purple-500/15 border border-purple-400/15 transition-colors"
                  >
                    <span className="text-sm truncate flex-1 mr-4 text-slate-100">{sc.claim_text}</span>
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-semibold font-mono text-pink-400">
                        {(sc.similarity_score * 100).toFixed(0)}% similar
                      </span>
                      <StatusBadge status={sc.verification_status} />
                    </div>
                  </div>
                )}
              />
            </SpotlightCard>
          )}

          <SpotlightCard className="p-4">
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Clock size={14} className="text-purple-400" />
              <span>
                Analyzed at {new Date(result.analyzed_at).toLocaleString()} · Pipeline: {result.model_name} v{result.model_version} · Language: {result.language || 'en'}
              </span>
            </div>
          </SpotlightCard>
        </AnimatedContent>
      )}

      {recentClaims.length > 0 && (
        <SpotlightCard>
          <h2 className="font-display font-semibold mb-3 text-white">Recent Claims</h2>
          <AnimatedList
            items={recentClaims}
            keyExtractor={(c: any) => c.claim_id}
            renderItem={(c: any) => (
              <div
                onClick={() => loadClaimAnalysis(c.claim_id)}
                className="flex items-center justify-between p-3 rounded-xl cursor-pointer bg-black/40 hover:bg-pink-500/10 border border-purple-400/15 transition-colors"
              >
                <span className="text-sm truncate flex-1 mr-4 text-slate-100">{c.claim_text}</span>
                <StatusBadge status={c.verification_status} />
              </div>
            )}
          />
        </SpotlightCard>
      )}
    </div>
  )
}
