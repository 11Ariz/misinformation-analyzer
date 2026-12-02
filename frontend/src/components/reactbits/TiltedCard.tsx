import { useRef, useState, type ReactNode, type MouseEvent } from 'react'

interface TiltedCardProps {
  children: ReactNode
  className?: string
  maxTilt?: number
  glareColor?: string
}

export default function TiltedCard({
  children,
  className = '',
  maxTilt = 8,
  glareColor = 'rgba(236, 72, 153, 0.22)',
}: TiltedCardProps) {
  const ref = useRef<HTMLDivElement>(null)
  const [transform, setTransform] = useState('perspective(900px) rotateX(0deg) rotateY(0deg) scale3d(1,1,1)')
  const [glare, setGlare] = useState({ x: 50, y: 50, opacity: 0 })

  function handleMove(e: MouseEvent<HTMLDivElement>) {
    if (!ref.current) return
    const rect = ref.current.getBoundingClientRect()
    const px = (e.clientX - rect.left) / rect.width
    const py = (e.clientY - rect.top) / rect.height
    const rx = (0.5 - py) * maxTilt * 2
    const ry = (px - 0.5) * maxTilt * 2
    setTransform(`perspective(900px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) scale3d(1.015,1.015,1.015)`)
    setGlare({ x: px * 100, y: py * 100, opacity: 1 })
  }

  function handleLeave() {
    setTransform('perspective(900px) rotateX(0deg) rotateY(0deg) scale3d(1,1,1)')
    setGlare(g => ({ ...g, opacity: 0 }))
  }

  return (
    <div
      ref={ref}
      onMouseMove={handleMove}
      onMouseLeave={handleLeave}
      style={{
        transform,
        transition: glare.opacity === 0 ? 'transform 0.45s cubic-bezier(0.22, 1, 0.36, 1)' : 'transform 0.08s linear',
        transformStyle: 'preserve-3d',
      }}
      className={`relative overflow-hidden rounded-2xl border border-purple-400/20 bg-gradient-to-br from-[#16122B]/90 to-[#0B0917]/95 backdrop-blur-xl shadow-[0_16px_40px_-14px_rgba(3,2,14,0.9)] ${className}`}
    >
      <div
        className="pointer-events-none absolute inset-0 transition-opacity duration-300"
        style={{
          opacity: glare.opacity,
          background: `radial-gradient(circle at ${glare.x}% ${glare.y}%, ${glareColor}, transparent 65%)`,
        }}
      />
      <div className="relative z-10 h-full">{children}</div>
    </div>
  )
}
