import { useNavigate } from 'react-router-dom'
import { Shield, Network, Search, TrendingUp, AlertTriangle, Database, ArrowRight } from 'lucide-react'

const features = [
  { icon: Search, title: 'Claim Analysis', desc: 'Submit any claim or article URL for instant AI-powered analysis and classification.' },
  { icon: Network, title: 'Propagation Networks', desc: 'Visualize how information spreads across digital networks with interactive graphs.' },
  { icon: TrendingUp, title: 'Trend Detection', desc: 'Identify trending topics and unusual spikes in misinformation activity.' },
  { icon: AlertTriangle, title: 'Anomaly Alerts', desc: 'Get notified when propagation patterns indicate unusual activity spikes.' },
  { icon: Database, title: 'Source Intelligence', desc: 'Analyze information sources and their activity patterns over time.' },
  { icon: Shield, title: 'Secure & Private', desc: 'Role-based access control with full audit logging and data privacy.' },
]

const steps = [
  { n: '01', title: 'Submit a Claim', desc: 'Enter a text claim, paste an article URL, or upload a document.' },
  { n: '02', title: 'AI Analysis', desc: 'Our NLP pipeline extracts entities, generates embeddings, and classifies the claim.' },
  { n: '03', title: 'Network Mapping', desc: 'Propagation events are mapped into an interactive network graph.' },
  { n: '04', title: 'Insights & Reports', desc: 'View analytics, export investigation reports, and track trends.' },
]

export default function LandingPage() {
  const navigate = useNavigate()

  return (
    <div style={{ background: '#0B1120', minHeight: '100vh', color: '#F8FAFC' }}>
      <nav className="flex items-center justify-between px-8 py-5 border-b" style={{ borderColor: 'rgba(56,189,248,0.1)', background: '#111827' }}>
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ background: 'linear-gradient(135deg,#38BDF8,#6366F1)' }}>
            <Shield size={18} className="text-white" />
          </div>
          <span className="font-bold text-lg">MisInfo Analyzer</span>
        </div>
        <div className="flex items-center gap-4">
          <button onClick={() => navigate('/login')} className="btn-outline text-sm">Sign In</button>
          <button onClick={() => navigate('/register')} className="btn-primary text-sm">Get Started</button>
        </div>
      </nav>

      <div className="max-w-6xl mx-auto px-8 py-24 text-center">
        <div className="inline-flex items-center gap-2 mb-6 px-4 py-2 rounded-full text-xs font-medium" style={{ background: 'rgba(56,189,248,0.1)', border: '1px solid rgba(56,189,248,0.2)', color: '#38BDF8' }}>
          <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
          AI-Powered Intelligence Platform
        </div>
        <h1 className="text-5xl md:text-6xl font-extrabold mb-6 leading-tight">
          Understand How<br />
          <span style={{ background: 'linear-gradient(135deg,#38BDF8,#6366F1)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
            Information Spreads
          </span>
        </h1>
        <p className="text-xl mb-10 max-w-2xl mx-auto" style={{ color: '#94A3B8' }}>
          Detect, track, and analyze misinformation propagation across digital networks. Powered by NLP, graph analytics, and machine learning.
        </p>
        <div className="flex flex-col sm:flex-row gap-4 justify-center">
          <button onClick={() => navigate('/app/dashboard')} className="btn-primary flex items-center justify-center gap-2 text-base px-8 py-3">
            Explore Dashboard <ArrowRight size={18} />
          </button>
          <button onClick={() => navigate('/register')} className="btn-outline flex items-center justify-center gap-2 text-base px-8 py-3">
            Analyze a Claim
          </button>
        </div>
      </div>

      <div className="max-w-6xl mx-auto px-8 py-16">
        <h2 className="text-3xl font-bold text-center mb-3">Platform Capabilities</h2>
        <p className="text-center mb-12" style={{ color: '#94A3B8' }}>Everything you need to understand digital information ecosystems</p>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card hover:border-accent transition-colors">
              <div className="w-10 h-10 rounded-lg flex items-center justify-center mb-4" style={{ background: 'rgba(56,189,248,0.1)' }}>
                <Icon size={20} style={{ color: '#38BDF8' }} />
              </div>
              <h3 className="font-semibold mb-2">{title}</h3>
              <p className="text-sm" style={{ color: '#94A3B8' }}>{desc}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-8 py-16">
        <h2 className="text-3xl font-bold text-center mb-12">How It Works</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {steps.map(({ n, title, desc }) => (
            <div key={n} className="card flex gap-4">
              <div className="text-3xl font-black" style={{ color: 'rgba(56,189,248,0.3)' }}>{n}</div>
              <div>
                <h3 className="font-semibold mb-1">{title}</h3>
                <p className="text-sm" style={{ color: '#94A3B8' }}>{desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <footer className="border-t py-8 text-center text-sm" style={{ borderColor: 'rgba(56,189,248,0.1)', color: '#94A3B8' }}>
        <p>MisInfo Analyzer — Smart India Hackathon Project</p>
        <p className="mt-1 text-xs">Platform for research, journalism and fact-checking. Not for content censorship.</p>
      </footer>
    </div>
  )
}
