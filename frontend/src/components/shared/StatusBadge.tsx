import type { RunStatus } from '../../api/types'

const cfg: Record<RunStatus, { label: string; cls: string }> = {
  pending:   { label: 'Pending',   cls: 'bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300' },
  running:   { label: 'Running',   cls: 'bg-blue-100 text-blue-700 animate-pulse dark:bg-blue-900/40 dark:text-blue-300' },
  completed: { label: 'Completed', cls: 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300' },
  failed:    { label: 'Failed',    cls: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300' },
  cancelled: { label: 'Cancelled', cls: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/40 dark:text-yellow-300' },
}

export default function StatusBadge({ status }: { status: RunStatus }) {
  const { label, cls } = cfg[status] ?? cfg.pending
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${cls}`}>
      {label}
    </span>
  )
}
