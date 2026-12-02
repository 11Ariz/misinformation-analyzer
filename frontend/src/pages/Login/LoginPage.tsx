import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Shield, Eye, EyeOff, ArrowRight } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { getErrorMessage } from '../../services/api'
import { Aurora, SpotlightCard, GradientText, StarBorder, AnimatedContent, Magnet } from '../../components/reactbits'
import toast from 'react-hot-toast'

export default function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    try {
      await login(email, password)
      toast.success('Welcome back!')
      navigate('/app/dashboard')
    } catch (err: any) {
      toast.error(getErrorMessage(err, 'Login failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="relative min-h-screen flex items-center justify-center p-4 bg-[#06060C] overflow-hidden">
      <Aurora intensity="vivid" />
      <AnimatedContent className="relative z-10 w-full max-w-md">
        <div className="text-center mb-7">
          <div
            className="w-14 h-14 rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-[0_0_32px_rgba(236,72,153,0.45)]"
            style={{ background: 'linear-gradient(135deg,#EC4899,#A855F7,#6366F1)' }}
          >
            <Shield size={28} className="text-white" />
          </div>
          <h1 className="font-display text-3xl font-extrabold">
            <GradientText>Welcome Back</GradientText>
          </h1>
          <p className="text-sm mt-1 text-slate-400">Sign in to MisInfo Analyzer</p>
        </div>

        <StarBorder className="w-full" color="#EC4899">
          <SpotlightCard className="border-0">
            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <label className="block text-xs font-medium uppercase tracking-wider mb-2 text-slate-400">
                  Email address
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  className="input-dark w-full px-4 py-3 text-sm"
                  placeholder="admin@misinfo.example.com"
                />
              </div>
              <div>
                <label className="block text-xs font-medium uppercase tracking-wider mb-2 text-slate-400">
                  Password
                </label>
                <div className="relative">
                  <input
                    type={showPass ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={e => setPassword(e.target.value)}
                    className="input-dark w-full px-4 py-3 pr-12 text-sm"
                    placeholder="••••••••••••"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPass(!showPass)}
                    className="absolute right-3 top-3.5 text-slate-400 hover:text-slate-200"
                  >
                    {showPass ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </div>
              <div className="flex items-center justify-between text-xs">
                <label className="flex items-center gap-2 cursor-pointer text-slate-400">
                  <input type="checkbox" className="rounded accent-pink-500" />
                  Remember device
                </label>
                <Link to="/forgot-password" className="text-pink-400 hover:underline">
                  Forgot password?
                </Link>
              </div>
              <Magnet className="w-full">
                <button type="submit" disabled={loading} className="btn-primary w-full py-3 text-sm flex items-center justify-center gap-2">
                  {loading ? 'Signing in...' : <>Sign In <ArrowRight size={16} /></>}
                </button>
              </Magnet>
              <p className="text-center text-sm text-slate-400">
                Don&apos;t have an account?{' '}
                <Link to="/register" className="text-pink-400 hover:underline font-medium">
                  Create account
                </Link>
              </p>
            </form>
          </SpotlightCard>
        </StarBorder>
      </AnimatedContent>
    </div>
  )
}
