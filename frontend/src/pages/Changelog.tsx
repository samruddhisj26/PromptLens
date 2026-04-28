import { Link, useParams } from 'react-router-dom'
import { motion } from 'framer-motion'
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
    .map(s => (s as unknown as Record<string, unknown>)[key as string] as number | null)
    .filter((v): v is number => v !== null)
  return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null
}

interface DeltaBadgeProps { delta: number | null; hib: boolean }
function DeltaBadge({ delta, hib }: DeltaBadgeProps) {
  if (delta === null) return <span className="text-slate-600 text-xs">—</span>
  const improved = hib ? delta > 0.005 : delta < -0.005
  const regressed = hib ? delta < -0.005 : delta > 0.005
  const sign = delta > 0 ? '+' : ''
  if (improved) return (
    <span className="inline-block text-xs font-mono px-1.5 py-0.5 rounded" style={{ background: 'rgba(52,211,153,0.1)', color: '#34d399', border: '1px solid rgba(52,211,153,0.2)' }}>
      {sign}{delta.toFixed(3)}
    </span>
  )
  if (regressed) return (
    <span className="inline-block text-xs font-mono px-1.5 py-0.5 rounded" style={{ background: 'rgba(251,146,60,0.1)', color: '#fb923c', border: '1px solid rgba(251,146,60,0.2)' }}>
      {sign}{delta.toFixed(3)}
    </span>
  )
  return (
    <span className="inline-block text-xs font-mono px-1.5 py-0.5 rounded" style={{ background: 'rgba(100,116,139,0.1)', color: '#64748b' }}>
      Stable
    </span>
  )
}

interface RunRowProps {
  run: RunSummary
  prev: RunSummary | null
  isRegressed: boolean
  index: number
}
function RunRow({ run, prev, isRegressed, index }: RunRowProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      className="glass rounded-xl overflow-hidden"
      style={isRegressed ? { borderLeft: '3px solid rgba(251,146,60,0.6)' } : {}}
    >
      <div
        className="flex items-center justify-between px-5 py-3"
        style={{ borderBottom: '1px solid rgba(148,163,184,0.06)' }}
      >
        <div className="flex items-center gap-3">
          <Link
            to={`/runs/${run.id}`}
            className="font-semibold text-slate-200 text-sm hover:text-indigo-300 transition-colors"
          >
            Run #{run.id}
          </Link>
          <StatusBadge status={run.status} />
          {isRegressed && (
            <span
              className="text-xs px-2 py-0.5 rounded font-medium"
              style={{ background: 'rgba(251,146,60,0.1)', color: '#fb923c', border: '1px solid rgba(251,146,60,0.25)' }}
            >
              ⚠ Regression
            </span>
          )}
        </div>
        <span className="text-xs text-slate-500">
          {new Date(run.triggered_at).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}
        </span>
      </div>

      {run.scorecards.length > 0 && (
        <div className="px-5 py-4 flex flex-wrap gap-6">
          {METRICS.map(m => {
            const cur = avgMetric(run.scorecards, m.key)
            const prv = prev ? avgMetric(prev.scorecards, m.key) : null
            const delta = cur !== null && prv !== null ? cur - prv : null
            return (
              <div key={String(m.key)} className="flex flex-col gap-1 min-w-[80px]">
                <span className="text-xs text-slate-500">{m.label}</span>
                <span className="text-sm font-mono font-semibold text-slate-200">
                  {cur !== null ? m.fmt(cur) : '—'}
                </span>
                {prev && <DeltaBadge delta={delta} hib={m.hib} />}
              </div>
            )
          })}
        </div>
      )}
    </motion.div>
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
    <div className="p-6 max-w-4xl mx-auto">
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-6"
      >
        <div className="flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-indigo-400">✦</span>
              <h1 className="text-2xl font-bold gradient-text">Changelog</h1>
            </div>
            <p className="text-sm text-slate-500">
              {task?.name ?? `Task #${taskId}`} · {runs.length} run{runs.length !== 1 ? 's' : ''}, newest first
            </p>
          </div>
          <Link
            to={`/tasks/${taskId}`}
            className="text-sm text-indigo-400 hover:text-indigo-300 transition-colors"
          >
            ← Back to task
          </Link>
        </div>
      </motion.div>

      {runs.length === 0 ? (
        <EmptyState icon="📋" message="No runs yet — trigger one to start tracking history." />
      ) : (
        <div className="space-y-3">
          {runs.map((run, i) => {
            const prev = runs[i + 1] ?? null
            const regressed = detectRegression(run, prev)
            return <RunRow key={run.id} run={run} prev={prev} isRegressed={regressed} index={i} />
          })}
        </div>
      )}
    </div>
  )
}
