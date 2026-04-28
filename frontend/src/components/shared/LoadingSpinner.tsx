export default function LoadingSpinner({ size = 6 }: { size?: number }) {
  const px = size * 4
  return (
    <div
      className="rounded-full animate-spin"
      style={{
        width: px,
        height: px,
        border: '2px solid rgba(99,102,241,0.15)',
        borderTopColor: '#818cf8',
      }}
    />
  )
}
