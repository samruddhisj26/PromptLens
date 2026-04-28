import { useState } from 'react'
import type { RunResult } from '../../api/types'

interface Props { results: RunResult[] }

export default function TestCaseList({ results }: Props) {
  const [open, setOpen] = useState<Set<number>>(new Set())

  function toggle(id: number) {
    setOpen(prev => {
      const s = new Set(prev)
      s.has(id) ? s.delete(id) : s.add(id)
      return s
    })
  }

  if (!results.length) return null

  return (
    <div className="space-y-2">
      {results.map(r => {
        const acc = r.scores?.accuracy
        const expanded = open.has(r.id)
        return (
          <div key={r.id} className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl overflow-hidden shadow-sm">
            <button
              onClick={() => toggle(r.id)}
              className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-slate-50 dark:hover:bg-slate-700/50"
            >
              <div className="flex items-center gap-3 min-w-0">
                <span className="text-xs text-slate-400 dark:text-slate-500 shrink-0">TC #{r.test_case_id}</span>
                <span className="text-sm text-slate-700 dark:text-slate-300 truncate">{r.raw_output?.slice(0, 80) ?? '—'}</span>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                {acc !== null && acc !== undefined ? (
                  <span className={`text-xs font-mono px-1.5 py-0.5 rounded ${
                    acc >= 0.8
                      ? 'bg-green-50 text-green-700 dark:bg-green-900/30 dark:text-green-300'
                      : acc >= 0.5
                      ? 'bg-yellow-50 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-300'
                      : 'bg-red-50 text-red-700 dark:bg-red-900/30 dark:text-red-300'
                  }`}>
                    {(acc * 100).toFixed(1)}%
                  </span>
                ) : null}
                <span className="text-slate-400 dark:text-slate-500 text-xs">{expanded ? '▲' : '▼'}</span>
              </div>
            </button>
            {expanded && (
              <div className="border-t border-slate-100 dark:border-slate-700 px-4 py-4 space-y-3">
                <div>
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">Output</p>
                  <pre className="text-xs bg-slate-50 dark:bg-slate-900 rounded-lg p-3 whitespace-pre-wrap break-words text-slate-700 dark:text-slate-300">
                    {r.raw_output ?? '—'}
                  </pre>
                </div>
                <div className="flex gap-6 text-xs text-slate-500 dark:text-slate-400">
                  <span>{r.input_tokens} in / {r.output_tokens} out tokens</span>
                  <span>{r.latency_ms}ms</span>
                  <span className="font-mono">{r.model.replace('claude-', '')}</span>
                </div>
                {r.error && (
                  <p className="text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-900/20 rounded p-2">Error: {r.error}</p>
                )}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
