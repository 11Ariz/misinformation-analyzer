import { useNavigate } from 'react-router-dom'
import { Shield, Network, Search, TrendingUp, AlertTriangle, Database, ArrowRight, Sparkles } from 'lucide-react'
import {
  Aurora,
  TiltedCard,
  SpotlightCard,
  BlurText,
  ShinyText,
  DecryptedText,
  GradientText,
  StarBorder,
  AnimatedContent,
  Magnet,
} from '../../components/reactbits'

const features = [
  { icon: Search, title: 'Claim Analysis', desc: 'Submit any claim, URL, or document for live evidence retrieval and NLI verification.', color: '#EC4899' },
  { icon: Network, title: 'Propagation Networks', desc: 'Visualize how narratives spread across digital networks with interactive graphs.', color: '#A855F7' },
  { icon: TrendingUp, title: 'Trend Detection', desc: 'Identify emerging topics and unusual spikes in misinformation activity.', color: '#10B981' },
  { icon: AlertTriangle, title: 'Anomaly Alerts', desc: 'Real-time alerts when statistical propagation patterns indicate coordinated spikes.', color: '#F59E0B' },
  { icon: Database, title: 'Source Intelligence', desc: 'Track observed domains, credibility tiers, and activity patterns over time.', color: '#22D3EE' },
  { icon: Shield, title: 'Secure & Private', desc: 'Role-based access control with full audit logging and formatted PDF case reports.', color: '#F43F5E' },
]

const steps = [
  { n: '01', title: 'Submit a Claim', desc: 'Enter text, paste an article URL, or upload a PDF/DOCX document.' },
  { n: '02', title: 'Live Evidence + NLI', desc: 'Retrieves live news, fact-checks, and academic sources, then scores entailment.' },
  { n: '03', title: 'Network Mapping', desc: 'Claims, sources, and topics are mapped into an interactive Cytoscape graph.' },
  { n: '04', title: 'Cases & Reports', desc: 'Open investigation tickets, track triage status, and export PDF/CSV/JSON reports.' },
]

export default function LandingPage() {
  const navigate = useNavigate()

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#06060C] text-slate-50">
      <Aurora intensity="vivid" />

      <nav className="relative z-20 flex items-center justify-between px-6 md:px-10 py-4 border-b border-purple-400/15 backdrop-blur-xl bg-[#090814]/80">
        <div className="flex items-center gap-3">
          <div
            className="w-9 h-9 rounded-xl flex items-center justify-center shadow-[0_0_24px_rgba(236,72,153,0.45)]"
            style={{ background: 'linear-gradient(135deg,#EC4899,#A855F7,#6366F1)' }}
          >
            <Shield size={18} className="text-white" />
          </div>
          <span className="font-display font-bold text-lg tracking-tight">MisInfo Analyzer</span>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/login')} className="btn-outline text-sm">
            Sign In
          </button>
          <Magnet>
            <button onClick={() => navigate('/register')} className="btn-primary text-sm">
              Get Started
            </button>
          </Magnet>
        </div>
      </nav>

      <section className="relative z-10 max-w-6xl mx-auto px-6 md:px-10 pt-24 pb-20 text-center">
        <AnimatedContent delay={0.05}>
          <div className="inline-flex items-center gap-2 mb-7 px-4 py-1.5 rounded-full text-xs border border-pink-400/30 bg-purple-500/10 backdrop-blur-md">
            <Sparkles size={13} className="text-pink-400" />
            <ShinyText text="AI-Powered Misinformation Intelligence" />
          </div>
        </AnimatedContent>

        <h1 className="font-display text-5xl md:text-7xl font-extrabold mb-6 leading-[1.08] tracking-tight">
          <BlurText text="Understand How" as="span" className="justify-center text-white" />
          <br />
          <GradientText className="mt-1">
            <DecryptedText text="Information Spreads" speed={22} />
          </GradientText>
        </h1>

        <AnimatedContent delay={0.2}>
          <p className="text-lg md:text-xl mb-10 max-w-2xl mx-auto text-slate-400 leading-relaxed">
            Detect, verify, and map misinformation propagation across digital networks in real time—powered by live evidence retrieval, NLI, and graph analytics.
          </p>
        </AnimatedContent>

        <AnimatedContent delay={0.3}>
          <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
            <Magnet>
              <StarBorder color="#EC4899">
                <button
                  onClick={() => navigate('/app/dashboard')}
                  className="btn-primary flex items-center justify-center gap-2 text-base px-8 py-3.5"
                >
                  Explore Dashboard <ArrowRight size={18} />
                </button>
              </StarBorder>
            </Magnet>
            <button
              onClick={() => navigate('/register')}
              className="btn-outline flex items-center justify-center gap-2 text-base px-8 py-3.5"
            >
              Analyze a Claim
            </button>
          </div>
        </AnimatedContent>
      </section>

      <section className="relative z-10 max-w-6xl mx-auto px-6 md:px-10 py-16">
        <div className="text-center mb-12">
          <h2 className="font-display text-3xl md:text-4xl font-bold mb-3">
            <GradientText>Platform Capabilities</GradientText>
          </h2>
          <p className="text-slate-400">Everything you need to audit claims and map digital ecosystems</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map(({ icon: Icon, title, desc, color }, idx) => (
            <AnimatedContent key={title} delay={idx * 0.06}>
              <TiltedCard glareColor={`${color}2E`} className="p-6 h-full">
                <div
                  className="w-11 h-11 rounded-xl flex items-center justify-center mb-4 border border-white/10"
                  style={{ background: `${color}1F`, color }}
                >
                  <Icon size={20} />
                </div>
                <h3 className="font-display font-semibold text-lg mb-2 text-white">{title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed">{desc}</p>
              </TiltedCard>
            </AnimatedContent>
          ))}
        </div>
      </section>

      <section className="relative z-10 max-w-5xl mx-auto px-6 md:px-10 py-16">
        <h2 className="font-display text-3xl md:text-4xl font-bold text-center mb-12">
          <GradientText>How It Works</GradientText>
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {steps.map(({ n, title, desc }, idx) => (
            <AnimatedContent key={n} delay={idx * 0.08}>
              <SpotlightCard spotlightColor="rgba(168, 85, 247, 0.22)" className="flex gap-4 items-start">
                <div className="text-3xl font-mono font-extrabold text-pink-400/50 select-none">{n}</div>
                <div>
                  <h3 className="font-display font-semibold text-base mb-1 text-white">{title}</h3>
                  <p className="text-sm text-slate-400 leading-relaxed">{desc}</p>
                </div>
              </SpotlightCard>
            </AnimatedContent>
          ))}
        </div>
      </section>

      <footer className="relative z-10 border-t border-purple-400/15 py-8 text-center text-sm text-slate-400 bg-[#06060C]/85 backdrop-blur-md">
        <p className="font-medium text-slate-300">MisInfo Analyzer — Real-Time Verification & Network Intelligence</p>
        <p className="mt-1 text-xs text-slate-500">
          Built for research, journalism, and fact-checking. Not for content censorship.
        </p>
      </footer>
    </div>
  )
}
