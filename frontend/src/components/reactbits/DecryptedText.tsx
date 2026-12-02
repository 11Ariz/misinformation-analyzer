import { useEffect, useState } from 'react'

const GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#@%&*'

interface DecryptedTextProps {
  text: string
  className?: string
  speed?: number
}

export default function DecryptedText({ text, className = '', speed = 28 }: DecryptedTextProps) {
  const [display, setDisplay] = useState(text)

  useEffect(() => {
    let iteration = 0
    const interval = setInterval(() => {
      setDisplay(
        text
          .split('')
          .map((char, idx) => {
            if (char === ' ') return ' '
            if (idx < iteration) return text[idx]
            return GLYPHS[Math.floor(Math.random() * GLYPHS.length)]
          })
          .join('')
      )
      iteration += 1 / 2
      if (iteration >= text.length) {
        setDisplay(text)
        clearInterval(interval)
      }
    }, speed)
    return () => clearInterval(interval)
  }, [text, speed])

  return <span className={className}>{display}</span>
}
