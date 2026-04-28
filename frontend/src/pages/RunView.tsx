import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { useRun, useSuggestions } from '../api/hooks'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import StatusBadge from '../components/shared/StatusBadge'
import ScorecardRadar from '../components/run/ScorecardRadar'
import ScorecardTable from '../components/run/ScorecardTable'
import TestCaseList from '../components/run/TestCaseList'
import SuggestionsPanel from '../components/run/SuggestionsPanel'

interface ProgressEvent { completed: number; total: number; current?: { variant: string; model: string } }

export default function RunView() {
  const { id } = useParams<{ id: string }>()
  const runId = Number(id)
  const { data: run, isLoading } = useRun(runId)
  const qc = useQueryClient()
  const suggest = useSuggestions()

  const [progress, setProgress] = useState<ProgressEvent | null>(null)
  const [showSuggestions, setShowSuggestions] = useState(false)

  useEffect(() => {
    if (!runId) return
    if (run?.status === 'completed' || run?.status === 'failed' || run?.status === 'cancelled') return
    const es = new EventSource(`/api/runs/${runId}/status`)
    es.addEventListener('progress', (e: MessageEvent) => {
      const d = JSON.parse(e.data)
      setProgress({ completed: d.completed, total: d.total, current: d.current })
    })
    es.addEventListener('completed', () => { qc.invalidateQueries({ queryKey: ['run', runId] }); es.close() })
    es.addEventListener('error', () => { qc.invalidateQueries({ queryKey: ['run', runId] }); es.close() })
    return () => es.close()
  }, [runId, run?.status])

  async function handleSuggest() {
    if (!run) return
    setShowSuggestions(true)
    const variantIds = [...new Set(run.scorecards.map(s => s.variant_id))]
    await suggest.mutateAsync({ runId, variantIds })
  }

  if (isLoading) return <div className="flex items-center justify-center h-64"><LoadingSpinner size={8} /></div>
  if (!run) return <div className="p-8 text-red-500">Run not found.</div>

  const pct = progress ? Math.round((progress.completed / progress.total) * 100) : null
  const isLive = run.status === 'running' || run.status === 'pending'

  return (
    <div className="p-8 relative">
      <p className="text-xs text-slate-400 dark:text-slate-500 mb-4">
        <Link to="/" className="hover:text-indigo-500">Dashboard</Link>
        {' / '}
        <Link to={`/tasks/${run.task_id}`} className="hover:text-indigo-500 text-slate-500 dark:text-slate-400">Task #{run.task_id}</Link>
        {' / '}
        <span className="text-slate-600 dark:text-slate-400">Run #{run.id}</span>
      </p>

      <div className="flex items-start justify-between mb-5">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold text-slate-900 dark:text-slate-100">Run #{run.id}</h1>
            <StatusBadge status={run.status} />
          </div>
          <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">
            Triggered {new Date(run.triggered_at).toLocaleString()}
            {run.completed_at && ` · Completed ${new Date(run.completed_at).toLocaleString()}`}
          </p>
        </div>
      </div>

      {isLive && (
        <div className="mb-6 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-slate-600 dark:text-slate-400">
              {progress ? `${progress.completed} / ${progress.total} completed` : 'Waiting to start…'}
            </span>
            {pct !== null && <span className="text-sm font-medium text-indigo-600 dark:text-indigo-400">{pct}%</span>}
          </div>
          <div className="w-full bg-slate-100 dark:bg-slate-700 rounded-full h-2">
            <div className="bg-indigo-600 h-2 rounded-full transition-all duration-300" style={{ width: `${pct ?? 0}%` }} />
          </div>
          {progress?.current && (
            <p className="text-xs text-slate-400 dark:text-slate-500 mt-2">
              Evaluating {progress.current.variant} × {progress.current.model}…
            </p>
          )}
        </div>
      )}

      {run.regression_detected && (
        <div className="mb-6 bg-orange-50 dark:bg-orange-900/20 border border-orange-200 dark:border-orange-700 rounded-xl px-5 py-4 flex items-center justify-between">
          <div>
            <p className="text-sm font-semibold text-orange-800 dark:text-orange-300">⚠ Regression Detected</p>
            <p className="text-xs text-orange-600 dark:text-orange-400 mt-0.5">
              Accuracy dropped vs run #{run.previous_run_id} on {run.regression_affected.length} variant(s).
            </p>
          </div>
          <button onClick={handleSuggest}
            className="bg-orange-600 hover:bg-orange-500 text-white text-xs font-medium px-3 py-2 rounded-lg transition-colors">
            Suggest Rewrites
          </button>
        </div>
      )}

      {run.scorecards.length > 0 && (
        <div className="grid grid-cols-1 xl:grid-cols-5 gap-4 mb-6">
          <div className="xl:col-span-2"><ScorecardRadar scorecards={run.scorecards} /></div>
          <div className="xl:col-span-3"><ScorecardTable scorecards={run.scorecards} /></div>
        </div>
      )}

      {run.results.length > 0 && (
        <div>
          <h2 className="text-base font-semibold text-slate-800 dark:text-slate-200 mb-3">Test Case Results</h2>
          <TestCaseList results={run.results} />
        </div>
      )}

      {showSuggestions && (
        <>
          <div className="fixed inset-0 bg-black/20 dark:bg-black/40 z-40" onClick={() => setShowSuggestions(false)} />
          <SuggestionsPanel
            suggestions={suggest.data ?? []}
            loading={suggest.isPending}
            onClose={() => setShowSuggestions(false)}
          />
        </>
      )}
    </div>
  )
}
