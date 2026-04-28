import { Link } from 'react-router-dom'
import { useHistory } from '../../api/hooks'
import StatusBadge from '../shared/StatusBadge'
import EmptyState from '../shared/EmptyState'
import LoadingSpinner from '../shared/LoadingSpinner'

interface Props { taskId: number }

function avgAccuracy(scorecards: { accuracy: number | null }[]) {
  const vals = scorecards.map(s => s.accuracy).filter((v): v is number => v !== null)
  if (!vals.length) return null
  return vals.reduce((a, b) => a + b, 0) / vals.length
}

function fmtDate(iso: string) {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'short', timeStyle: 'short' })
}

export default function RunHistoryTab({ taskId }: Props) {
  const { data: runs = [], isLoading } = useHistory(taskId)

  if (isLoading) return <div className="flex justify-center py-8"><LoadingSpinner /></div>
  if (!runs.length) return <EmptyState icon="🏃" message="No runs yet — trigger one from above." />

  return (
    <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm overflow-hidden">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-slate-50 dark:bg-slate-900 border-b border-slate-200 dark:border-slate-700 text-xs text-slate-500 dark:text-slate-400 uppercase tracking-wider">
            <th className="text-left px-4 py-3">Run</th>
            <th className="text-left px-4 py-3">Status</th>
            <th className="text-left px-4 py-3">Triggered</th>
            <th className="text-right px-4 py-3">Avg Accuracy</th>
            <th className="text-right px-4 py-3">Details</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((r, i) => {
            const acc = avgAccuracy(r.scorecards)
            return (
              <tr key={r.id} className={i % 2 === 1 ? 'bg-slate-50 dark:bg-slate-800/50' : 'bg-white dark:bg-slate-800'}>
                <td className="px-4 py-3 text-slate-700 dark:text-slate-300 font-medium">#{r.id}</td>
                <td className="px-4 py-3"><StatusBadge status={r.status} /></td>
                <td className="px-4 py-3 text-slate-500 dark:text-slate-400 text-xs">{fmtDate(r.triggered_at)}</td>
                <td className="px-4 py-3 text-right font-mono text-sm">
                  {acc !== null ? (
                    <span className={acc >= 0.8 ? 'text-green-600 dark:text-green-400' : acc >= 0.5 ? 'text-yellow-600 dark:text-yellow-400' : 'text-red-600 dark:text-red-400'}>
                      {(acc * 100).toFixed(1)}%
                    </span>
                  ) : '—'}
                </td>
                <td className="px-4 py-3 text-right">
                  <Link to={`/runs/${r.id}`} className="text-xs text-indigo-600 dark:text-indigo-400 hover:underline">
                    View →
                  </Link>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
