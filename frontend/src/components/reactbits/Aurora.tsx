interface AuroraProps {
  className?: string
  intensity?: 'subtle' | 'vivid'
}

export default function Aurora({ className = '', intensity = 'vivid' }: AuroraProps) {
  const op = intensity === 'vivid' ? 'opacity-75' : 'opacity-35'
  return (
    <div className={`pointer-events-none fixed inset-0 overflow-hidden z-0 ${className}`} aria-hidden="true">
      <div
        className={`absolute -top-44 -left-36 w-[44rem] h-[44rem] rounded-full blur-[135px] ${op}`}
        style={{
          background: 'radial-gradient(circle, rgba(236,72,153,0.42) 0%, rgba(168,85,247,0.22) 55%, transparent 75%)',
          animation: 'rb-aurora-float 15s ease-in-out infinite',
        }}
      />
      <div
        className={`absolute top-1/4 -right-40 w-[40rem] h-[40rem] rounded-full blur-[135px] ${op}`}
        style={{
          background: 'radial-gradient(circle, rgba(168,85,247,0.4) 0%, rgba(99,102,241,0.18) 55%, transparent 75%)',
          animation: 'rb-aurora-float 20s ease-in-out infinite reverse',
        }}
      />
      <div
        className={`absolute -bottom-48 left-1/3 w-[38rem] h-[38rem] rounded-full blur-[145px] ${op}`}
        style={{
          background: 'radial-gradient(circle, rgba(245,158,11,0.22) 0%, rgba(16,185,129,0.14) 55%, transparent 75%)',
          animation: 'rb-aurora-float 24s ease-in-out infinite',
        }}
      />
      {/* ReactBits-style DotGrid texture */}
      <div
        className="absolute inset-0 opacity-[0.16]"
        style={{
          backgroundImage: 'radial-gradient(rgba(216, 180, 254, 0.35) 1px, transparent 1px)',
          backgroundSize: '26px 26px',
        }}
      />
    </div>
  )
}
