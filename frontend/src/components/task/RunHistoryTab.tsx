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

function AccuracyCell({ acc }: { acc: number | null }) {
  if (acc === null) return <span className="text-slate-600">—</span>
  const color = acc >= 0.75 ? '#34d399' : acc >= 0.5 ? '#fbbf24' : '#fb923c'
  return (
    <span className="font-mono text-sm font-semibold" style={{ color }}>
      {(acc * 100).toFixed(1)}%
    </span>
  )
}

export default function RunHistoryTab({ taskId }: Props) {
  const { data: runs = [], isLoading } = useHistory(taskId)

  if (isLoading) return <div className="flex justify-center py-8"><LoadingSpinner /></div>
  if (!runs.length) return <EmptyState icon="🏃" message="No runs yet — trigger one from above." />

  return (
    <div className="glass rounded-xl overflow-hidden">
      <table className="w-full text-sm">
        <thead>
          <tr
            className="text-xs text-slate-500 uppercase tracking-wider"
            style={{ borderBottom: '1px solid rgba(148,163,184,0.08)', background: 'rgba(2,6,23,0.4)' }}
          >
            <th className="text-left px-4 py-3">Run</th>
            <th className="text-left px-4 py-3">Status</th>
            <th className="text-left px-4 py-3">Triggered</th>
            <th className="text-right px-4 py-3">Avg Accuracy</th>
            <th className="text-right px-4 py-3"></th>
          </tr>
        </thead>
        <tbody>
          {runs.map((r, i) => {
            const acc = avgAccuracy(r.scorecards)
            return (
              <tr
                key={r.id}
                style={{
                  borderBottom: i < runs.length - 1 ? '1px solid rgba(148,163,184,0.05)' : 'none',
                  background: i % 2 === 1 ? 'rgba(15,23,42,0.3)' : 'transparent',
                }}
              >
                <td className="px-4 py-3 text-slate-300 font-medium">#{r.id}</td>
                <td className="px-4 py-3"><StatusBadge status={r.status} /></td>
                <td className="px-4 py-3 text-slate-500 text-xs">{fmtDate(r.triggered_at)}</td>
                <td className="px-4 py-3 text-right">
                  <AccuracyCell acc={acc} />
                </td>
                <td className="px-4 py-3 text-right">
                  <Link
                    to={`/runs/${r.id}`}
                    className="text-xs text-indigo-400 hover:text-indigo-300 transition-colors"
                  >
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
