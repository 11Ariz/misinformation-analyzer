import { Bell, Search, LogOut, HelpCircle } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'

export default function TopBar() {
  const { logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/login')
    toast.success('Logged out')
  }

  return (
    <header
      className="h-16 flex items-center justify-between px-6 flex-shrink-0"
      style={{ background: '#111827', borderBottom: '1px solid rgba(56,189,248,0.1)' }}
    >
      <div className="flex items-center gap-3 flex-1 max-w-md">
        <Search size={16} style={{ color: '#94A3B8' }} />
        <input
          type="text"
          placeholder="Search claims, sources, topics..."
          className="bg-transparent text-sm outline-none flex-1"
          style={{ color: '#F8FAFC' }}
        />
      </div>
      <div className="flex items-center gap-4">
        <button className="relative p-2 rounded-lg hover:bg-bg-secondary transition-colors" title="Alerts">
          <Bell size={18} style={{ color: '#94A3B8' }} />
          <span className="absolute top-1 right-1 w-2 h-2 bg-danger rounded-full" />
        </button>
        <button className="p-2 rounded-lg hover:bg-bg-secondary transition-colors" title="Help">
          <HelpCircle size={18} style={{ color: '#94A3B8' }} />
        </button>
        <button onClick={handleLogout} className="p-2 rounded-lg hover:bg-bg-secondary transition-colors" title="Logout">
          <LogOut size={18} style={{ color: '#94A3B8' }} />
        </button>
      </div>
    </header>
  )
}
