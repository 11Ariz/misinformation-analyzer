import type { ReactNode } from 'react'

interface KPICardProps {
  title: string
  value: string | number
  subtitle?: string
  icon: ReactNode
  color?: string
  trend?: { value: number; label: string }
}

export default function KPICard({ title, value, subtitle, icon, color = '#38BDF8', trend }: KPICardProps) {
  return (
    <div className="card">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium mb-1" style={{ color: '#94A3B8' }}>{title}</p>
          <p className="text-3xl font-bold" style={{ color }}>{value}</p>
          {subtitle && <p className="text-xs mt-1" style={{ color: '#94A3B8' }}>{subtitle}</p>}
        </div>
        <div className="p-3 rounded-xl" style={{ background: `${color}18` }}>
          <div style={{ color }}>{icon}</div>
        </div>
      </div>
      {trend && (
        <div className="mt-3 pt-3 border-t" style={{ borderColor: 'rgba(56,189,248,0.08)' }}>
          <span className="text-xs" style={{ color: trend.value >= 0 ? '#22C55E' : '#EF4444' }}>
            {trend.value >= 0 ? '↑' : '↓'} {Math.abs(trend.value)}%
          </span>
          <span className="text-xs ml-1" style={{ color: '#94A3B8' }}>{trend.label}</span>
        </div>
      )}
    </div>
  )
}
