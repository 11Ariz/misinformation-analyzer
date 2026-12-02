import { useEffect, useState } from 'react'

interface CountUpProps {
  to: number
  from?: number
  duration?: number
  decimals?: number
  suffix?: string
  className?: string
}

export default function CountUp({
  to,
  from = 0,
  duration = 900,
  decimals = 0,
  suffix = '',
  className = '',
}: CountUpProps) {
  const [val, setVal] = useState(from)

  useEffect(() => {
    let start: number | null = null
    let rafId = 0
    const diff = to - from

    const step = (ts: number) => {
      if (start === null) start = ts
      const elapsed = ts - start
      const t = Math.min(1, elapsed / duration)
      const eased = 1 - Math.pow(1 - t, 3)
      setVal(from + diff * eased)
      if (t < 1) {
        rafId = requestAnimationFrame(step)
      } else {
        setVal(to)
      }
    }

    rafId = requestAnimationFrame(step)
    return () => cancelAnimationFrame(rafId)
  }, [to, from, duration])

  const formatted = decimals > 0 ? val.toFixed(decimals) : Math.round(val).toLocaleString()
  return (
    <span className={className}>
      {formatted}
      {suffix}
    </span>
  )
}
