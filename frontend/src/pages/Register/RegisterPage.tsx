import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Shield, Eye, EyeOff, ArrowRight } from 'lucide-react'
import api, { getErrorMessage } from '../../services/api'
import { Aurora, SpotlightCard, GradientText, StarBorder, AnimatedContent, Magnet } from '../../components/reactbits'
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
            <GradientText>Create Account</GradientText>
          </h1>
          <p className="text-sm mt-1 text-slate-400">Join the MisInfo Analyzer platform</p>
        </div>

        <StarBorder className="w-full" color="#A855F7">
          <SpotlightCard className="border-0">
            <form onSubmit={handleSubmit} className="space-y-4">
              {[
                { label: 'Full Name', key: 'full_name', type: 'text', placeholder: 'Jane Doe' },
                { label: 'Email Address', key: 'email', type: 'email', placeholder: 'you@example.com' },
                { label: 'Organization (optional)', key: 'organization', type: 'text', placeholder: 'University / Organization' },
              ].map(({ label, key, type, placeholder }) => (
                <div key={key}>
                  <label className="block text-xs font-medium uppercase tracking-wider mb-1.5 text-slate-400">
                    {label}
                  </label>
                  <input
                    type={type}
                    value={(form as any)[key]}
                    onChange={update(key)}
                    placeholder={placeholder}
                    className="input-dark w-full px-4 py-2.5 text-sm"
                    required={key !== 'organization'}
                  />
                </div>
              ))}
              <div>
                <label className="block text-xs font-medium uppercase tracking-wider mb-1.5 text-slate-400">
                  Password <span className="normal-case font-normal text-slate-500">(min. 12 characters)</span>
                </label>
                <div className="relative">
                  <input
                    type={showPass ? 'text' : 'password'}
                    value={form.password}
                    onChange={update('password')}
                    placeholder="Create a strong password"
                    required
                    className="input-dark w-full px-4 py-2.5 pr-12 text-sm"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPass(!showPass)}
                    className="absolute right-3 top-3 text-slate-400 hover:text-slate-200"
                  >
                    {showPass ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </div>
              <Magnet className="w-full pt-1">
                <button type="submit" disabled={loading} className="btn-primary w-full py-3 text-sm flex items-center justify-center gap-2">
                  {loading ? 'Creating account...' : <>Create Account <ArrowRight size={16} /></>}
                </button>
              </Magnet>
              <p className="text-center text-sm text-slate-400">
                Already have an account?{' '}
                <Link to="/login" className="text-pink-400 hover:underline font-medium">
                  Sign in
                </Link>
              </p>
            </form>
          </SpotlightCard>
        </StarBorder>
      </AnimatedContent>
    </div>
  )
}
