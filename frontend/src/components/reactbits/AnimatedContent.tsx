import { motion } from 'motion/react'
import type { ReactNode } from 'react'

interface AnimatedContentProps {
  children: ReactNode
  delay?: number
  y?: number
  className?: string
}

export default function AnimatedContent({
  children,
  delay = 0,
  y = 18,
  className = '',
}: AnimatedContentProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y, scale: 0.985 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.42, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  )
}
