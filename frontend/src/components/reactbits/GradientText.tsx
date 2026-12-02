import type { ReactNode } from 'react'

interface GradientTextProps {
  children: ReactNode
  colors?: string[]
  className?: string
}

export default function GradientText({
  children,
  colors = ['#F472B6', '#A855F7', '#F59E0B', '#F472B6'],
  className = '',
}: GradientTextProps) {
  return (
    <span
      className={`rb-gradient-text inline-block ${className}`}
      style={{ backgroundImage: `linear-gradient(120deg, ${colors.join(', ')})` }}
    >
      {children}
    </span>
  )
}
