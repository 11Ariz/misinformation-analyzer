import { useRef, useState, type ReactNode, type MouseEvent } from 'react'

interface SpotlightCardProps {
  children: ReactNode
  className?: string
  spotlightColor?: string
  onClick?: () => void
  style?: React.CSSProperties
}

export default function SpotlightCard({
  children,
  className = '',
  spotlightColor = 'rgba(236, 72, 153, 0.20)',
  onClick,
  style,
}: SpotlightCardProps) {
  const divRef = useRef<HTMLDivElement>(null)
  const [pos, setPos] = useState({ x: 0, y: 0 })
  const [opacity, setOpacity] = useState(0)

  function handleMouseMove(e: MouseEvent<HTMLDivElement>) {
    if (!divRef.current) return
    const rect = divRef.current.getBoundingClientRect()
    setPos({ x: e.clientX - rect.left, y: e.clientY - rect.top })
  }

  return (
    <div
      ref={divRef}
      onClick={onClick}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => setOpacity(1)}
      onMouseLeave={() => setOpacity(0)}
      style={style}
      className={`relative overflow-hidden rounded-2xl border border-purple-400/20 bg-gradient-to-br from-[#141126]/90 via-[#0E0C1C]/92 to-[#080712]/96 p-6 backdrop-blur-xl shadow-[0_16px_40px_-14px_rgba(3,2,14,0.9)] transition-colors duration-300 hover:border-pink-400/40 ${className}`}
    >
      <div
        className="pointer-events-none absolute -inset-px transition-opacity duration-300"
        style={{
          opacity,
          background: `radial-gradient(440px circle at ${pos.x}px ${pos.y}px, ${spotlightColor}, transparent 74%)`,
        }}
      />
      <div className="relative z-10">{children}</div>
    </div>
  )
}
