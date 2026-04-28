import { Link, useParams } from 'react-router-dom'
import { useHistory, useTask } from '../api/hooks'
import type { RunSummary, Scorecard } from '../api/types'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import StatusBadge from '../components/shared/StatusBadge'
import EmptyState from '../components/shared/EmptyState'

const METRICS: { key: keyof Scorecard; label: string; hib: boolean; fmt: (v: number) => string }[] = [
  { key: 'accuracy', label: 'Accuracy', hib: true, fmt: v => `${(v * 100).toFixed(1)}%` },
  { key: 'deepeval_answer_relevancy', label: 'Relevancy', hib: true, fmt: v => v.toFixed(3) },
  { key: 'semantic_consistency', label: 'Consistency', hib: true, fmt: v => v.toFixed(3) },
  { key: 'token_cost_usd', label: 'Cost', hib: false, fmt: v => `$${v.toFixed(4)}` },
  { key: 'avg_latency_ms', label: 'Latency', hib: false, fmt: v => `${v.toFixed(0)}ms` },
]

function avgMetric(scorecards: Scorecard[], key: keyof Scorecard): number | null {
  const vals = scorecards
    .map(s => (s as any)[key] as number | null)
    .filter((v): v is number => v !== null)
  return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null
}

interface DeltaBadgeProps { delta: number | null; hib: boolean }
function DeltaBadge({ delta, hib }: DeltaBadgeProps) {
  if (delta === null) return <span className="text-slate-300 dark:text-slate-600 text-xs">—</span>
  const improved = hib ? delta > 0.005 : delta < -0.005
  const regressed = hib ? delta < -0.005 : delta > 0.005
  const cls = improved
    ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
    : regressed
    ? 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
    : 'bg-slate-100 text-slate-500 dark:bg-slate-700 dark:text-slate-400'
  const sign = delta > 0 ? '+' : ''
  return (
    <span className={`inline-block text-xs font-mono px-1.5 py-0.5 rounded ${cls}`}>
      {sign}{delta.toFixed(3)}
    </span>
  )
}

interface RunRowProps {
  run: RunSummary
  prev: RunSummary | null
  isRegressed: boolean
}
function RunRow({ run, prev, isRegressed }: RunRowProps) {
  const border = isRegressed
    ? 'border-l-4 border-l-red-400 dark:border-l-red-600'
    : 'border-l-4 border-l-transparent'

  return (
    <div className={`bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm overflow-hidden ${border}`}>
      <div className="flex items-center justify-between px-5 py-3 border-b border-slate-100 dark:border-slate-700">
        <div className="flex items-center gap-3">
          <Link
            to={`/runs/${run.id}`}
            className="font-semibold text-slate-900 dark:text-slate-100 text-sm hover:text-indigo-600 dark:hover:text-indigo-400"
          >
            Run #{run.id}
          </Link>
          <StatusBadge status={run.status} />
          {isRegressed && (
            <span className="text-xs bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400 px-2 py-0.5 rounded font-medium">
              ⚠ Regression
            </span>
          )}
        </div>
        <span className="text-xs text-slate-400 dark:text-slate-500">
          {new Date(run.triggered_at).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}
        </span>
      </div>

      {run.scorecards.length > 0 && (
        <div className="px-5 py-3 flex flex-wrap gap-4">
          {METRICS.map(m => {
            const cur = avgMetric(run.scorecards, m.key)
            const prv = prev ? avgMetric(prev.scorecards, m.key) : null
            const delta = cur !== null && prv !== null ? cur - prv : null
            return (
              <div key={String(m.key)} className="flex flex-col gap-0.5 min-w-[80px]">
                <span className="text-xs text-slate-400 dark:text-slate-500">{m.label}</span>
                <span className="text-sm font-mono font-medium text-slate-800 dark:text-slate-200">
                  {cur !== null ? m.fmt(cur) : '—'}
                </span>
                {prev && <DeltaBadge delta={delta} hib={m.hib} />}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

function detectRegression(run: RunSummary, prev: RunSummary | null): boolean {
  if (!prev || run.status !== 'completed') return false
  const cur = avgMetric(run.scorecards, 'accuracy')
  const prv = avgMetric(prev.scorecards, 'accuracy')
  return cur !== null && prv !== null && cur - prv < -0.05
}

export default function Changelog() {
  const { id } = useParams<{ id: string }>()
  const taskId = Number(id)
  const { data: task } = useTask(taskId)
  const { data: runs = [], isLoading } = useHistory(taskId)

  if (isLoading) return <div className="flex items-center justify-center h-64"><LoadingSpinner size={8} /></div>

  return (
    <div className="p-8">
      <p className="text-xs text-slate-400 dark:text-slate-500 mb-4">
        <Link to="/" className="hover:text-indigo-500">Dashboard</Link>
        {' / '}
        <Link to={`/tasks/${taskId}`} className="hover:text-indigo-500 text-slate-500 dark:text-slate-400">
          {task?.name ?? `Task #${taskId}`}
        </Link>
        {' / '}
        <span className="text-slate-600 dark:text-slate-400">Changelog</span>
      </p>

      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900 dark:text-slate-100">Changelog</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            {runs.length} run{runs.length !== 1 ? 's' : ''} · newest first
          </p>
        </div>
        <Link
          to={`/tasks/${taskId}`}
          className="text-sm text-indigo-600 dark:text-indigo-400 hover:underline"
        >
          ← Back to task
        </Link>
      </div>

      {runs.length === 0 ? (
        <EmptyState icon="📋" message="No runs yet — trigger one to start tracking history." />
      ) : (
        <div className="space-y-3">
          {runs.map((run, i) => {
            const prev = runs[i + 1] ?? null
            const regressed = detectRegression(run, prev)
            return <RunRow key={run.id} run={run} prev={prev} isRegressed={regressed} />
          })}
        </div>
      )}
    </div>
  )
}
