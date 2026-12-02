import type { ReactNode } from 'react'
import { TiltedCard, CountUp } from '../reactbits'

interface KPICardProps {
  title: string
  value: string | number
  subtitle?: string
  icon: ReactNode
  color?: string
  trend?: { value: number; label: string }
}

export default function KPICard({ title, value, subtitle, icon, color = '#A855F7', trend }: KPICardProps) {
  const numericVal = typeof value === 'number' ? value : null

  return (
    <TiltedCard glareColor={`${color}2E`} className="p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1.5">{title}</p>
          <p className="text-3xl font-extrabold font-display" style={{ color }}>
            {numericVal !== null ? <CountUp to={numericVal} /> : value}
          </p>
          {subtitle && <p className="text-xs mt-1 text-slate-400">{subtitle}</p>}
        </div>
        <div
          className="p-3 rounded-xl border border-white/10 shadow-inner"
          style={{ background: `${color}1F`, color }}
        >
          {icon}
        </div>
      </div>
      {trend && (
        <div className="mt-3 pt-3 border-t border-purple-400/15">
          <span className="text-xs font-semibold" style={{ color: trend.value >= 0 ? '#10B981' : '#F43F5E' }}>
            {trend.value >= 0 ? '↑' : '↓'} {Math.abs(trend.value)}%
          </span>
          <span className="text-xs ml-1.5 text-slate-400">{trend.label}</span>
        </div>
      )}
    </TiltedCard>
  )
}
