interface ShinyTextProps {
  text: string
  className?: string
}

export default function ShinyText({ text, className = '' }: ShinyTextProps) {
  return <span className={`rb-shiny-text inline-block font-semibold ${className}`}>{text}</span>
}
