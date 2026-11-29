import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Shield, Eye, EyeOff } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { getErrorMessage } from '../../services/api'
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
    <div className="min-h-screen flex items-center justify-center p-4" style={{ background: '#0B1120' }}>
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="w-14 h-14 rounded-2xl flex items-center justify-center mx-auto mb-4" style={{ background: 'linear-gradient(135deg,#38BDF8,#6366F1)' }}>
            <Shield size={28} className="text-white" />
          </div>
          <h1 className="text-2xl font-bold">MisInfo Analyzer</h1>
          <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>Sign in to your account</p>
        </div>

        <form onSubmit={handleSubmit} className="card space-y-5">
          <div>
            <label className="block text-sm font-medium mb-2" style={{ color: '#94A3B8' }}>Email address</label>
            <input
              type="email"
              required
              value={email}
              onChange={e => setEmail(e.target.value)}
              className="w-full px-4 py-3 rounded-lg text-sm outline-none"
              style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)', color: '#F8FAFC' }}
              placeholder="admin@misinfo.example.com"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-2" style={{ color: '#94A3B8' }}>Password</label>
            <div className="relative">
              <input
                type={showPass ? 'text' : 'password'}
                required
                value={password}
                onChange={e => setPassword(e.target.value)}
                className="w-full px-4 py-3 pr-12 rounded-lg text-sm outline-none"
                style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)', color: '#F8FAFC' }}
                placeholder="••••••••••••"
              />
              <button
                type="button"
                onClick={() => setShowPass(!showPass)}
                className="absolute right-3 top-3.5"
                style={{ color: '#94A3B8' }}
              >
                {showPass ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>
          <div className="flex items-center justify-between text-sm">
            <label className="flex items-center gap-2 cursor-pointer" style={{ color: '#94A3B8' }}>
              <input type="checkbox" className="rounded" />
              Remember device
            </label>
            <Link to="/forgot-password" className="hover:underline" style={{ color: '#38BDF8' }}>
              Forgot password?
            </Link>
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full py-3 text-sm font-semibold">
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
          <p className="text-center text-sm" style={{ color: '#94A3B8' }}>
            Don&apos;t have an account?{' '}
            <Link to="/register" style={{ color: '#38BDF8' }} className="hover:underline">
              Create account
            </Link>
          </p>
        </form>
      </div>
    </div>
  )
}
