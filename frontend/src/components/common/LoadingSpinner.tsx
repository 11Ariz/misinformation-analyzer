export default function LoadingSpinner({ size = 32 }: { size?: number }) {
  return (
    <div className="flex items-center justify-center p-8">
      <div
        className="animate-spin rounded-full border-2 border-accent border-t-transparent"
        style={{ width: size, height: size }}
      />
    </div>
  )
}
