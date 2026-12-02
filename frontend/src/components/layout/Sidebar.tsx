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
import { ShinyText } from '../reactbits'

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
      className="relative z-20 w-64 h-full flex-shrink-0 flex flex-col backdrop-blur-2xl"
      style={{
        background: 'linear-gradient(180deg, rgba(16, 13, 30, 0.94), rgba(8, 7, 16, 0.96))',
        borderRight: '1px solid rgba(168, 85, 247, 0.16)',
      }}
    >
      <div className="p-5 border-b border-purple-400/15">
        <div className="flex items-center gap-3">
          <div
            className="w-9 h-9 rounded-xl flex items-center justify-center shadow-[0_0_24px_rgba(236,72,153,0.45)]"
            style={{ background: 'linear-gradient(135deg,#EC4899,#A855F7,#6366F1)' }}
          >
            <Shield size={18} className="text-white" />
          </div>
          <div>
            <div className="font-display font-bold text-sm text-white leading-tight">
              <ShinyText text="MisInfo" />
            </div>
            <div className="text-[11px] font-mono tracking-wider uppercase text-pink-400/80">
              Prism Intel
            </div>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        {navItems.map(({ icon: Icon, label, to }) => (
          <NavLink key={to} to={to} className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}>
            <Icon size={17} />
            <span>{label}</span>
          </NavLink>
        ))}
        {user?.role === 'admin' && (
          <NavLink to="/app/admin" className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}>
            <Settings size={17} />
            <span>Admin</span>
          </NavLink>
        )}
      </nav>

      <div className="p-4 border-t border-purple-400/15">
        <div className="flex items-center gap-3 p-2.5 rounded-xl bg-purple-950/30 border border-purple-400/15">
          <div
            className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white shadow-inner"
            style={{ background: 'linear-gradient(135deg,#EC4899,#A855F7)' }}
          >
            {user?.full_name?.[0]?.toUpperCase() || 'U'}
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-sm font-medium truncate text-white">{user?.full_name}</div>
            <div className="text-[11px] capitalize text-purple-300/70">
              {user?.role?.replace('_', ' ')}
            </div>
          </div>
        </div>
      </div>
    </aside>
  )
}
