import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Search,
  FolderOpen,
  Network,
  Database,
  Hash,
  AlertTriangle,
  FileText,
  Settings,
  Shield,
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext'

const navItems = [
  { icon: LayoutDashboard, label: 'Dashboard', to: '/app/dashboard' },
  { icon: Search, label: 'Claim Analysis', to: '/app/claims' },
  { icon: FolderOpen, label: 'Investigations', to: '/app/investigations' },
  { icon: Network, label: 'Propagation Network', to: '/app/propagation' },
  { icon: Database, label: 'Source Intelligence', to: '/app/sources' },
  { icon: Hash, label: 'Topic Explorer', to: '/app/topics' },
  { icon: AlertTriangle, label: 'Anomaly Alerts', to: '/app/alerts' },
  { icon: FileText, label: 'Reports', to: '/app/reports' },
]

export default function Sidebar() {
  const { user } = useAuth()
  return (
    <aside
      className="w-64 h-full flex-shrink-0 flex flex-col"
      style={{ background: '#111827', borderRight: '1px solid rgba(56,189,248,0.1)' }}
    >
      <div className="p-5 border-b" style={{ borderColor: 'rgba(56,189,248,0.1)' }}>
        <div className="flex items-center gap-3">
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center"
            style={{ background: 'linear-gradient(135deg,#38BDF8,#6366F1)' }}
          >
            <Shield size={16} className="text-white" />
          </div>
          <div>
            <div className="font-bold text-sm text-white leading-tight">MisInfo</div>
            <div className="text-xs" style={{ color: '#94A3B8' }}>Analyzer</div>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        {navItems.map(({ icon: Icon, label, to }) => (
          <NavLink key={to} to={to} className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}>
            <Icon size={18} />
            <span>{label}</span>
          </NavLink>
        ))}
        {user?.role === 'admin' && (
          <NavLink to="/app/admin" className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}>
            <Settings size={18} />
            <span>Admin</span>
          </NavLink>
        )}
      </nav>

      <div className="p-4 border-t" style={{ borderColor: 'rgba(56,189,248,0.1)' }}>
        <div className="flex items-center gap-3">
          <div
            className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white"
            style={{ background: 'linear-gradient(135deg,#38BDF8,#6366F1)' }}
          >
            {user?.full_name?.[0]?.toUpperCase() || 'U'}
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-sm font-medium truncate text-white">{user?.full_name}</div>
            <div className="text-xs capitalize" style={{ color: '#94A3B8' }}>
              {user?.role?.replace('_', ' ')}
            </div>
          </div>
        </div>
      </div>
    </aside>
  )
}
