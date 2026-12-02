import { motion } from 'motion/react'
import type { ReactNode } from 'react'

interface AnimatedListProps<T> {
  items: T[]
  renderItem: (item: T, index: number) => ReactNode
  keyExtractor: (item: T, index: number) => string
  className?: string
}

export default function AnimatedList<T>({
  items,
  renderItem,
  keyExtractor,
  className = '',
}: AnimatedListProps<T>) {
  return (
    <div className={`space-y-2.5 ${className}`}>
      {items.map((item, idx) => (
        <motion.div
          key={keyExtractor(item, idx)}
          initial={{ opacity: 0, x: -12, scale: 0.985 }}
          animate={{ opacity: 1, x: 0, scale: 1 }}
          transition={{ duration: 0.34, delay: Math.min(idx * 0.045, 0.4), ease: [0.22, 1, 0.36, 1] }}
        >
          {renderItem(item, idx)}
        </motion.div>
      ))}
    </div>
  )
}
