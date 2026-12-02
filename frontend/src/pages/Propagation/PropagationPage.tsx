import { useEffect, useRef, useState } from 'react'
import { Filter, ZoomIn, ZoomOut } from 'lucide-react'
import CytoscapeComponent from 'react-cytoscapejs'
import api from '../../services/api'
import LoadingSpinner from '../../components/common/LoadingSpinner'
import { BlurText, GradientText, SpotlightCard, CountUp, AnimatedContent } from '../../components/reactbits'

const NODE_COLORS: Record<string, string> = {
  source: '#EC4899',
  claim: '#A855F7',
  topic: '#10B981',
  account: '#F59E0B',
  node: '#9CA3AF',
}

export default function PropagationPage() {
  const [elements, setElements] = useState<any[]>([])
  const [metrics, setMetrics] = useState<any>(null)
  const [claims, setClaims] = useState<any[]>([])
  const [selectedClaim, setSelectedClaim] = useState('all')
  const [loading, setLoading] = useState(true)
  const cyRef = useRef<any>(null)

  useEffect(() => {
    api.get('/claims?limit=20').then(r => setClaims(r.data)).catch(() => {})
  }, [])

  useEffect(() => {
    setLoading(true)
    Promise.all([
      api.get(`/propagation/${selectedClaim}/graph`),
      api.get(`/propagation/${selectedClaim}/metrics`),
    ])
      .then(([g, m]) => {
        buildElements(g.data)
        setMetrics(m.data)
      })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [selectedClaim])

  function buildElements(data: any) {
    const nodes = (data.nodes || []).map((n: any) => ({
      data: { id: n.id, label: n.label || n.id, type: n.type || 'node', color: NODE_COLORS[n.type] || '#9CA3AF' },
    }))
    const edges = (data.edges || []).map((e: any, i: number) => ({
      data: { id: `e${i}`, source: e.source, target: e.target, label: e.type },
    }))
    setElements([...nodes, ...edges])
  }

  return (
    <div className="space-y-5">
      <AnimatedContent>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-2xl md:text-3xl font-extrabold text-white">
              <BlurText text="Propagation &" as="span" />{' '}
              <GradientText>Evidence Network</GradientText>
            </h1>
            <p className="text-sm mt-1 text-slate-400">
              Interactive graph of claims, sources, topics, and centrality metrics
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={selectedClaim}
              onChange={e => setSelectedClaim(e.target.value)}
              className="input-dark px-3 py-2 text-sm max-w-xs"
            >
              <option value="all">All Claims & Sources</option>
              {claims.map(c => (
                <option key={c.claim_id} value={c.claim_id}>
                  {c.claim_text.slice(0, 45)}...
                </option>
              ))}
            </select>
            <button onClick={() => cyRef.current?.zoom(cyRef.current.zoom() * 1.2)} className="btn-outline p-2" title="Zoom In">
              <ZoomIn size={18} />
            </button>
            <button onClick={() => cyRef.current?.zoom(cyRef.current.zoom() * 0.8)} className="btn-outline p-2" title="Zoom Out">
              <ZoomOut size={18} />
            </button>
            <button onClick={() => cyRef.current?.fit()} className="btn-outline flex items-center gap-2 px-4 py-2 text-sm">
              <Filter size={16} /> Fit
            </button>
          </div>
        </div>
      </AnimatedContent>

      <div className="grid grid-cols-1 xl:grid-cols-4 gap-4">
        <SpotlightCard className="xl:col-span-3 p-0 overflow-hidden" style={{ height: '65vh' }}>
          {loading ? (
            <LoadingSpinner />
          ) : elements.length === 0 ? (
            <div className="flex items-center justify-center h-full text-sm text-slate-400">
              Analyze claims to populate the real knowledge & evidence network graph.
            </div>
          ) : (
            <CytoscapeComponent
              elements={elements}
              cy={(cy: any) => {
                cyRef.current = cy
              }}
              style={{ width: '100%', height: '100%' }}
              layout={{ name: 'cose', animate: true, randomize: true, padding: 30 } as any}
              stylesheet={[
                {
                  selector: 'node',
                  style: {
                    'background-color': 'data(color)',
                    label: 'data(label)',
                    color: '#F8FAFC',
                    'font-size': 10,
                    'text-valign': 'bottom',
                    'text-margin-y': 4,
                    width: 28,
                    height: 28,
                  },
                },
                {
                  selector: 'edge',
                  style: {
                    'line-color': 'rgba(168,85,247,0.40)',
                    'target-arrow-color': '#EC4899',
                    'target-arrow-shape': 'triangle',
                    'curve-style': 'bezier',
                    width: 1.5,
                  },
                },
                {
                  selector: ':selected',
                  style: { 'border-color': '#EC4899', 'border-width': 3 },
                },
              ]}
            />
          )}
        </SpotlightCard>

        <div className="space-y-4">
          <SpotlightCard className="p-5">
            <h3 className="font-display font-semibold mb-3 text-sm text-white">Node Types</h3>
            {Object.entries(NODE_COLORS).map(([type, color]) => (
              <div key={type} className="flex items-center gap-2.5 mb-2">
                <div className="w-3 h-3 rounded-full" style={{ background: color, boxShadow: `0 0 8px ${color}` }} />
                <span className="text-xs capitalize text-slate-300">{type}</span>
              </div>
            ))}
          </SpotlightCard>

          <SpotlightCard className="p-5">
            <h3 className="font-display font-semibold mb-3 text-sm text-white">Graph Metrics</h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-400">Nodes</span>
                <span className="font-mono font-semibold text-pink-400"><CountUp to={Number(metrics?.node_count ?? 0)} /></span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Edges</span>
                <span className="font-mono font-semibold text-purple-400"><CountUp to={Number(metrics?.edge_count ?? 0)} /></span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Density</span>
                <span className="font-mono font-semibold text-slate-200">{metrics?.density ?? 0}</span>
              </div>
            </div>
            {(metrics?.top_pagerank_nodes || []).length > 0 && (
              <div className="mt-3 pt-3 border-t border-purple-400/15">
                <div className="text-xs font-semibold mb-2 text-pink-400">Top PageRank Nodes</div>
                {metrics.top_pagerank_nodes.slice(0, 4).map(([node, score]: [string, number]) => (
                  <div key={node} className="flex justify-between text-xs mb-1">
                    <span className="truncate mr-2 text-slate-400">{node}</span>
                    <span className="font-mono text-slate-200">{score}</span>
                  </div>
                ))}
              </div>
            )}
            <div className="mt-3 pt-3 border-t border-purple-400/10 text-xs text-slate-400">
              Note: Graph centrality does not imply intent or malicious activity.
            </div>
          </SpotlightCard>
        </div>
      </div>
    </div>
  )
}
