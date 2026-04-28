import type { RunStatus } from '../../api/types'

const cfg: Record<RunStatus, { label: string; color: string; bg: string; border: string; dot?: boolean }> = {
  pending:   { label: 'Pending',   color: '#94a3b8', bg: 'rgba(148,163,184,0.1)', border: 'rgba(148,163,184,0.2)' },
  running:   { label: 'Running',   color: '#818cf8', bg: 'rgba(99,102,241,0.12)', border: 'rgba(99,102,241,0.3)', dot: true },
  completed: { label: 'Completed', color: '#34d399', bg: 'rgba(52,211,153,0.1)', border: 'rgba(52,211,153,0.25)' },
  failed:    { label: 'Failed',    color: '#fb923c', bg: 'rgba(251,146,60,0.1)', border: 'rgba(251,146,60,0.25)' },
  cancelled: { label: 'Cancelled', color: '#fbbf24', bg: 'rgba(251,191,36,0.1)', border: 'rgba(251,191,36,0.25)' },
}

export default function StatusBadge({ status }: { status: RunStatus }) {
  const { label, color, bg, border, dot } = cfg[status] ?? cfg.pending
  return (
    <span
      className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-xs font-medium"
      style={{ color, background: bg, border: `1px solid ${border}` }}
    >
      {dot && <span className="w-1.5 h-1.5 rounded-full animate-pulse" style={{ background: color }} />}
      {label}
    </span>
  )
}
