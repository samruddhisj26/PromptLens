interface DonutRingProps {
  value: number        // 0–1
  size?: number        // px, default 64
  stroke?: number      // px, default 5
  color?: string       // stroke color
  trackColor?: string
  label?: string
  sublabel?: string
}

export default function DonutRing({
  value,
  size = 64,
  stroke = 5,
  color = '#34d399',
  trackColor = 'rgba(148,163,184,0.1)',
  label,
  sublabel,
}: DonutRingProps) {
  const r = (size - stroke * 2) / 2
  const circ = 2 * Math.PI * r
  const offset = circ * (1 - Math.max(0, Math.min(1, value)))
  const cx = size / 2
  const cy = size / 2

  return (
    <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
        {/* Track */}
        <circle
          cx={cx} cy={cy} r={r}
          fill="none"
          stroke={trackColor}
          strokeWidth={stroke}
        />
        {/* Progress */}
        <circle
          cx={cx} cy={cy} r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 0.8s cubic-bezier(0.4, 0, 0.2, 1)' }}
        />
      </svg>
      {/* Center label */}
      {label && (
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xs font-bold text-slate-100 leading-none">{label}</span>
          {sublabel && <span className="text-[9px] text-slate-500 leading-none mt-0.5">{sublabel}</span>}
        </div>
      )}
    </div>
  )
}
