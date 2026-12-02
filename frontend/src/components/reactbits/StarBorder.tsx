import type { ReactNode } from 'react'

interface StarBorderProps {
  children: ReactNode
  className?: string
  color?: string
  speed?: string
}

export default function StarBorder({
  children,
  className = '',
  color = '#EC4899',
  speed = '5s',
}: StarBorderProps) {
  return (
    <div className={`relative inline-block p-[1.5px] rounded-2xl overflow-hidden ${className}`}>
      <div
        className="pointer-events-none absolute -inset-[120%] opacity-80"
        style={{
          background: `conic-gradient(from 0deg, transparent 0%, ${color} 18%, #A855F7 32%, transparent 48%, transparent 100%)`,
          animation: `rb-star-spin ${speed} linear infinite`,
        }}
      />
      <div className="relative z-10 rounded-[14px] bg-[#0B0917]">{children}</div>
    </div>
  )
}
