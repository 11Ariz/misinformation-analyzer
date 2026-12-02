import { useState, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Search, Link as LinkIcon, Upload, AlertCircle, Clock, ExternalLink, CheckCircle2, XCircle, MinusCircle, GitCompare } from 'lucide-react'
import api, { getErrorMessage } from '../../services/api'
import toast from 'react-hot-toast'
import StatusBadge from '../../components/common/StatusBadge'

const TIER_LABELS: Record<string, { label: string; color: string }> = {
  fact_checker: { label: 'Fact Checker', color: '#38BDF8' },
  scientific_authority: { label: 'Scientific / Gov', color: '#22C55E' },
  established_news: { label: 'News Agency', color: '#6366F1' },
  web: { label: 'Web Source', color: '#94A3B8' },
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

  const confidenceColor = (score: number) => (score > 0.75 ? '#22C55E' : score > 0.55 ? '#F59E0B' : '#EF4444')

  const stanceIcon = (stance: string) => {
    if (stance === 'supporting') return <CheckCircle2 size={16} style={{ color: '#22C55E', flexShrink: 0 }} />
    if (stance === 'contradicting') return <XCircle size={16} style={{ color: '#EF4444', flexShrink: 0 }} />
    return <MinusCircle size={16} style={{ color: '#94A3B8', flexShrink: 0 }} />
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Claim Analysis & Live Verification</h1>
        <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>
          Submit a claim, article URL, or document (.pdf, .docx, .csv, .txt) for live evidence retrieval and NLI verification
        </p>
      </div>

      <div className="card space-y-4">
        <div>
          <label className="block text-sm font-medium mb-2" style={{ color: '#94A3B8' }}>Claim Text</label>
          <textarea
            value={claimText}
            onChange={e => setClaimText(e.target.value)}
            rows={3}
            placeholder="e.g., Drinking bleach cures viral infections / WHO study shows seasonal flu vaccine reduces hospitalization..."
            className="w-full px-4 py-3 rounded-lg text-sm outline-none resize-none"
            style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)', color: '#F8FAFC' }}
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium mb-2" style={{ color: '#94A3B8' }}>Article URL (auto-scrapes safely)</label>
            <div className="flex items-center gap-3 px-4 py-2.5 rounded-lg" style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)' }}>
              <LinkIcon size={16} style={{ color: '#94A3B8' }} />
              <input
                type="url"
                value={sourceUrl}
                onChange={e => setSourceUrl(e.target.value)}
                placeholder="https://example.com/news-article"
                className="flex-1 bg-transparent text-sm outline-none"
                style={{ color: '#F8FAFC' }}
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2" style={{ color: '#94A3B8' }}>Upload Document (PDF, DOCX, CSV, TXT)</label>
            <label className="flex items-center gap-3 px-4 py-2.5 rounded-lg cursor-pointer hover:border-accent" style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)' }}>
              <Upload size={16} style={{ color: '#38BDF8' }} />
              <span className="text-sm truncate" style={{ color: selectedFile ? '#F8FAFC' : '#94A3B8' }}>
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

        <div className="flex items-center gap-3">
          <button onClick={handleAnalyze} disabled={loading} className="btn-primary flex items-center gap-2 px-6 py-2.5">
            <Search size={18} />
            {loading ? 'Verifying with Live Sources & NLI...' : 'Analyze & Verify Claim'}
          </button>
          {selectedFile && (
            <button onClick={() => setSelectedFile(null)} className="btn-outline text-xs px-3 py-2">
              Clear file
            </button>
          )}
        </div>
      </div>

      {result && (
        <div className="space-y-4">
          <div className="card">
            <div className="flex items-start justify-between mb-3">
              <div>
                <h2 className="font-semibold mb-2">Verification Result</h2>
                <StatusBadge status={result.classification} />
              </div>
              <div className="text-right">
                <div className="text-2xl font-bold" style={{ color: confidenceColor(result.confidence_score) }}>
                  {(result.confidence_score * 100).toFixed(1)}%
                </div>
                <div className="text-xs" style={{ color: '#94A3B8' }}>Evidence Alignment</div>
              </div>
            </div>
            {result.claim_text && (
              <p className="text-sm font-medium mb-3 text-white">&ldquo;{result.claim_text.slice(0, 350)}{result.claim_text.length > 350 ? '...' : ''}&rdquo;</p>
            )}
            <div className="p-4 rounded-lg" style={{ background: '#0B1120' }}>
              <p className="text-sm" style={{ color: '#94A3B8' }}>{result.explanation}</p>
            </div>
            {result.signal_breakdown && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-4">
                <div className="p-3 rounded-lg" style={{ background: '#0B1120' }}>
                  <div className="text-xs" style={{ color: '#94A3B8' }}>NLI Support</div>
                  <div className="text-base font-bold" style={{ color: '#22C55E' }}>{result.signal_breakdown.nli_support_score ?? 0}</div>
                </div>
                <div className="p-3 rounded-lg" style={{ background: '#0B1120' }}>
                  <div className="text-xs" style={{ color: '#94A3B8' }}>NLI Contradiction</div>
                  <div className="text-base font-bold" style={{ color: '#EF4444' }}>{result.signal_breakdown.nli_contradict_score ?? 0}</div>
                </div>
                <div className="p-3 rounded-lg" style={{ background: '#0B1120' }}>
                  <div className="text-xs" style={{ color: '#94A3B8' }}>Fact-Check Debunks</div>
                  <div className="text-base font-bold" style={{ color: '#F59E0B' }}>{result.signal_breakdown.fact_check_false_hits ?? 0}</div>
                </div>
                <div className="p-3 rounded-lg" style={{ background: '#0B1120' }}>
                  <div className="text-xs" style={{ color: '#94A3B8' }}>ML Misinfo Score</div>
                  <div className="text-base font-bold" style={{ color: '#38BDF8' }}>
                    {result.signal_breakdown.calibrated_ml_misinfo_prob != null
                      ? `${(result.signal_breakdown.calibrated_ml_misinfo_prob * 100).toFixed(0)}%`
                      : 'N/A'}
                  </div>
                </div>
              </div>
            )}
            <div className="mt-3 p-3 rounded-lg flex items-start gap-2" style={{ background: 'rgba(245,158,11,0.08)', border: '1px solid rgba(245,158,11,0.2)' }}>
              <AlertCircle size={16} style={{ color: '#F59E0B', flexShrink: 0, marginTop: 2 }} />
              <p className="text-xs" style={{ color: '#F59E0B' }}>
                Confidence reflects alignment with retrieved external evidence and calibrated model signals, not an absolute guarantee of truth.
              </p>
            </div>
          </div>

          {/* Live Retrieved Evidence */}
          <div className="card">
            <h3 className="font-semibold mb-3">Retrieved External Evidence ({(result.evidence_items || []).length})</h3>
            {(result.evidence_items || []).length === 0 ? (
              <p className="text-sm" style={{ color: '#94A3B8' }}>No relevant external references were matched for this claim.</p>
            ) : (
              <div className="space-y-3">
                {(result.evidence_items || []).map((ev: any, idx: number) => {
                  const tier = TIER_LABELS[ev.source_tier] || TIER_LABELS.web
                  return (
                    <div key={idx} className="p-3 rounded-lg border" style={{ background: '#0B1120', borderColor: 'rgba(56,189,248,0.1)' }}>
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-start gap-2.5 flex-1">
                          <div className="mt-0.5">{stanceIcon(ev.stance)}</div>
                          <div className="flex-1 min-w-0">
                            <div className="flex flex-wrap items-center gap-2 mb-1">
                              <span className="text-xs px-2 py-0.5 rounded font-medium" style={{ background: `${tier.color}18`, color: tier.color }}>
                                {tier.label}
                              </span>
                              <span className="text-xs font-medium" style={{ color: '#94A3B8' }}>{ev.source_name || ev.domain}</span>
                              <span className="text-xs capitalize" style={{ color: ev.stance === 'contradicting' ? '#EF4444' : ev.stance === 'supporting' ? '#22C55E' : '#94A3B8' }}>
                                · {ev.stance} ({((ev.relevance_score || 0) * 100).toFixed(0)}% match)
                              </span>
                            </div>
                            <div className="text-sm font-medium text-white">{ev.title}</div>
                            <p className="text-xs mt-1" style={{ color: '#94A3B8' }}>{ev.snippet}</p>
                          </div>
                        </div>
                        {ev.url && (
                          <a href={ev.url} target="_blank" rel="noopener noreferrer" className="p-1.5 rounded hover:bg-bg-secondary" style={{ color: '#38BDF8' }} title="Open source">
                            <ExternalLink size={15} />
                          </a>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="card">
              <h3 className="font-medium mb-3 text-sm">Sentiment (VADER)</h3>
              <div
                className="text-xl font-bold capitalize"
                style={{ color: result.sentiment === 'negative' ? '#EF4444' : result.sentiment === 'positive' ? '#22C55E' : '#94A3B8' }}
              >
                {result.sentiment}
              </div>
              <div className="text-xs mt-1" style={{ color: '#94A3B8' }}>Compound: {result.sentiment_score?.toFixed(3)}</div>
            </div>
            <div className="card">
              <h3 className="font-medium mb-3 text-sm">Keywords</h3>
              <div className="flex flex-wrap gap-1.5">
                {(result.keywords || []).slice(0, 6).map((kw: string) => (
                  <span key={kw} className="text-xs px-2 py-1 rounded" style={{ background: 'rgba(56,189,248,0.1)', color: '#38BDF8' }}>
                    {kw}
                  </span>
                ))}
              </div>
            </div>
            <div className="card">
              <h3 className="font-medium mb-3 text-sm">Named Entities</h3>
              <div className="flex flex-wrap gap-1.5">
                {(result.entities || []).length > 0 ? (
                  (result.entities || []).map((e: string) => (
                    <span key={e} className="text-xs px-2 py-1 rounded" style={{ background: 'rgba(99,102,241,0.1)', color: '#6366F1' }}>
                      {e}
                    </span>
                  ))
                ) : (
                  <span className="text-xs" style={{ color: '#94A3B8' }}>None detected</span>
                )}
              </div>
            </div>
          </div>

          {(result.similar_claims || []).length > 0 && (
            <div className="card">
              <h3 className="font-semibold mb-3 flex items-center gap-2">
                <GitCompare size={16} style={{ color: '#38BDF8' }} />
                Semantically Similar Claims
              </h3>
              <div className="space-y-2">
                {result.similar_claims.map((sc: any) => (
                  <div
                    key={sc.claim_id}
                    onClick={() => loadClaimAnalysis(sc.claim_id)}
                    className="flex items-center justify-between p-3 rounded-lg cursor-pointer hover:bg-bg-secondary"
                    style={{ background: '#0B1120' }}
                  >
                    <span className="text-sm truncate flex-1 mr-4">{sc.claim_text}</span>
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-semibold" style={{ color: '#38BDF8' }}>
                        {(sc.similarity_score * 100).toFixed(0)}% similar
                      </span>
                      <StatusBadge status={sc.verification_status} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="card">
            <div className="flex items-center gap-2">
              <Clock size={14} style={{ color: '#94A3B8' }} />
              <span className="text-xs" style={{ color: '#94A3B8' }}>
                Analyzed at {new Date(result.analyzed_at).toLocaleString()} · Pipeline: {result.model_name} v{result.model_version} · Language: {result.language || 'en'}
              </span>
            </div>
          </div>
        </div>
      )}

      {recentClaims.length > 0 && (
        <div className="card">
          <h2 className="font-semibold mb-3">Recent Claims</h2>
          <div className="space-y-2">
            {recentClaims.map(c => (
              <div
                key={c.claim_id}
                onClick={() => loadClaimAnalysis(c.claim_id)}
                className="flex items-center justify-between p-3 rounded-lg cursor-pointer hover:bg-bg-secondary transition-colors"
                style={{ background: '#0B1120' }}
              >
                <span className="text-sm truncate flex-1 mr-4">{c.claim_text}</span>
                <StatusBadge status={c.verification_status} />
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
