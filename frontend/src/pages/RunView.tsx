import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { motion } from 'framer-motion'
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
  }, [runId, run?.status, qc])

  async function handleSuggest() {
    if (!run) return
    setShowSuggestions(true)
    const variantIds = [...new Set(run.scorecards.map(s => s.variant_id))]
    await suggest.mutateAsync({ runId, variantIds })
  }

  if (isLoading) return <div className="flex items-center justify-center h-64"><LoadingSpinner size={8} /></div>
  if (!run) return <div className="p-8 text-orange-400">Run not found.</div>

  const pct = progress ? Math.round((progress.completed / progress.total) * 100) : null
  const isLive = run.status === 'running' || run.status === 'pending'

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-6"
      >
        <div className="flex items-center gap-2 mb-1">
          <span className="text-indigo-400">✦</span>
          <h1 className="text-2xl font-bold gradient-text">Run #{run.id}</h1>
          <StatusBadge status={run.status} />
        </div>
        <p className="text-xs text-slate-500 mt-1">
          Triggered {new Date(run.triggered_at).toLocaleString()}
          {run.completed_at && ` · Completed ${new Date(run.completed_at).toLocaleString()}`}
        </p>
      </motion.div>

      {/* Live progress bar */}
      {isLive && (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass rounded-xl p-4 mb-6"
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-slate-300 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-indigo-400 animate-pulse" />
              {progress ? `${progress.completed} / ${progress.total} completed` : 'Waiting to start…'}
            </span>
            {pct !== null && (
              <span className="text-sm font-bold text-indigo-400">{pct}%</span>
            )}
          </div>
          <div className="w-full rounded-full h-1.5" style={{ background: 'rgba(30,41,59,0.8)' }}>
            <motion.div
              className="h-1.5 rounded-full"
              style={{ background: 'linear-gradient(90deg, #6366f1, #8b5cf6)' }}
              animate={{ width: `${pct ?? 0}%` }}
              transition={{ duration: 0.4 }}
            />
          </div>
          {progress?.current && (
            <p className="text-xs text-slate-500 mt-2">
              Evaluating <span className="text-indigo-400">{progress.current.variant}</span> × <span className="text-purple-400">{progress.current.model}</span>…
            </p>
          )}
        </motion.div>
      )}

      {/* Regression banner */}
      {run.regression_detected && (
        <motion.div
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          className="mb-6 rounded-xl px-5 py-4 flex items-center justify-between"
          style={{ background: 'rgba(251,146,60,0.08)', border: '1px solid rgba(251,146,60,0.25)' }}
        >
          <div>
            <p className="text-sm font-semibold text-orange-300">⚠ Regression Detected</p>
            <p className="text-xs text-slate-500 mt-0.5">
              Accuracy dropped vs run #{run.previous_run_id} on {run.regression_affected.length} variant(s).
            </p>
          </div>
          <motion.button
            whileHover={{ scale: 1.03 }}
            whileTap={{ scale: 0.97 }}
            onClick={handleSuggest}
            className="text-xs font-medium px-3 py-2 rounded-lg transition-all"
            style={{ background: 'rgba(251,146,60,0.2)', color: '#fb923c', border: '1px solid rgba(251,146,60,0.3)' }}
          >
            Suggest Rewrites
          </motion.button>
        </motion.div>
      )}

      {/* Scorecards */}
      {run.scorecards.length > 0 && (
        <div className="grid grid-cols-1 xl:grid-cols-5 gap-4 mb-6">
          <div className="xl:col-span-2">
            <ScorecardRadar scorecards={run.scorecards} />
          </div>
          <div className="xl:col-span-3">
            <ScorecardTable scorecards={run.scorecards} />
          </div>
        </div>
      )}

      {/* Test case results */}
      {run.results.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-3">
            Test Case Results
          </h2>
          <TestCaseList results={run.results} />
        </div>
      )}

      {/* Suggestions overlay */}
      {showSuggestions && (
        <>
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-40" onClick={() => setShowSuggestions(false)} />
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
