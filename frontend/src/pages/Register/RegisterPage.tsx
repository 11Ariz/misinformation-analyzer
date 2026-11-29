import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Shield, Eye, EyeOff } from 'lucide-react'
import api, { getErrorMessage } from '../../services/api'
import toast from 'react-hot-toast'

export default function RegisterPage() {
  const [form, setForm] = useState({ full_name: '', email: '', password: '', organization: '' })
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const update = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setForm(f => ({ ...f, [k]: e.target.value }))

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (form.password.length < 12) {
      toast.error('Password must be at least 12 characters')
      return
    }
    setLoading(true)
    try {
      await api.post('/auth/register', form)
      toast.success('Account created! You can now sign in.')
      navigate('/login')
    } catch (err: any) {
      toast.error(getErrorMessage(err, 'Registration failed'))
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
          <h1 className="text-2xl font-bold">Create Account</h1>
          <p className="text-sm mt-1" style={{ color: '#94A3B8' }}>Join the MisInfo Analyzer platform</p>
        </div>
        <form onSubmit={handleSubmit} className="card space-y-4">
          {[
            { label: 'Full Name', key: 'full_name', type: 'text', placeholder: 'Jane Doe' },
            { label: 'Email Address', key: 'email', type: 'email', placeholder: 'you@example.com' },
            { label: 'Organization (optional)', key: 'organization', type: 'text', placeholder: 'University / Organization' },
          ].map(({ label, key, type, placeholder }) => (
            <div key={key}>
              <label className="block text-sm font-medium mb-2" style={{ color: '#94A3B8' }}>{label}</label>
              <input
                type={type}
                value={(form as any)[key]}
                onChange={update(key)}
                placeholder={placeholder}
                className="w-full px-4 py-3 rounded-lg text-sm outline-none"
                style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)', color: '#F8FAFC' }}
                required={key !== 'organization'}
              />
            </div>
          ))}
          <div>
            <label className="block text-sm font-medium mb-2" style={{ color: '#94A3B8' }}>
              Password <span className="text-xs font-normal">(min. 12 characters)</span>
            </label>
            <div className="relative">
              <input
                type={showPass ? 'text' : 'password'}
                value={form.password}
                onChange={update('password')}
                placeholder="Create a strong password"
                required
                className="w-full px-4 py-3 pr-12 rounded-lg text-sm outline-none"
                style={{ background: '#0B1120', border: '1px solid rgba(56,189,248,0.2)', color: '#F8FAFC' }}
              />
              <button type="button" onClick={() => setShowPass(!showPass)} className="absolute right-3 top-3.5" style={{ color: '#94A3B8' }}>
                {showPass ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full py-3 text-sm font-semibold">
            {loading ? 'Creating account...' : 'Create Account'}
          </button>
          <p className="text-center text-sm" style={{ color: '#94A3B8' }}>
            Already have an account?{' '}
            <Link to="/login" style={{ color: '#38BDF8' }} className="hover:underline">
              Sign in
            </Link>
          </p>
        </form>
      </div>
    </div>
  )
}
