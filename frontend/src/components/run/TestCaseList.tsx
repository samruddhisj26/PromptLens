import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import type { RunResult } from '../../api/types'

interface Props { results: RunResult[] }

function accStyle(acc: number): React.CSSProperties {
  if (acc >= 0.8) return { background: 'rgba(52,211,153,0.1)', color: '#34d399', border: '1px solid rgba(52,211,153,0.2)' }
  if (acc >= 0.5) return { background: 'rgba(251,191,36,0.1)', color: '#fbbf24', border: '1px solid rgba(251,191,36,0.2)' }
  return { background: 'rgba(251,146,60,0.1)', color: '#fb923c', border: '1px solid rgba(251,146,60,0.2)' }
}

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
        const acc = r.scores?.accuracy as number | null | undefined
        const expanded = open.has(r.id)
        return (
          <div
            key={r.id}
            className="glass rounded-xl overflow-hidden"
          >
            <button
              onClick={() => toggle(r.id)}
              className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-white/5 transition-colors"
            >
              <div className="flex items-center gap-3 min-w-0">
                <span
                  className="text-xs shrink-0 px-1.5 py-0.5 rounded font-mono"
                  style={{ background: 'rgba(99,102,241,0.1)', color: '#818cf8' }}
                >
                  TC #{r.test_case_id}
                </span>
                <span className="text-sm text-slate-400 truncate">{r.raw_output?.slice(0, 80) ?? '—'}</span>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                {acc !== null && acc !== undefined ? (
                  <span className="text-xs font-mono px-1.5 py-0.5 rounded" style={accStyle(acc)}>
                    {(acc * 100).toFixed(1)}%
                  </span>
                ) : null}
                <span className="text-slate-600 text-xs">{expanded ? '▲' : '▼'}</span>
              </div>
            </button>
            <AnimatePresence>
              {expanded && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: 'auto', opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.2 }}
                  style={{ overflow: 'hidden', borderTop: '1px solid rgba(148,163,184,0.08)' }}
                >
                  <div className="px-4 py-4 space-y-3">
                    <div>
                      <p className="text-xs font-medium text-slate-500 mb-1">Output</p>
                      <pre
                        className="text-xs rounded-lg p-3 whitespace-pre-wrap break-words text-slate-400 max-h-40 overflow-y-auto"
                        style={{ background: 'rgba(2,6,23,0.5)', border: '1px solid rgba(148,163,184,0.06)' }}
                      >
                        {r.raw_output ?? '—'}
                      </pre>
                    </div>
                    <div className="flex gap-6 text-xs text-slate-500">
                      <span>{r.input_tokens} in / {r.output_tokens} out tokens</span>
                      <span>{r.latency_ms}ms</span>
                      <span className="font-mono">{r.model.replace('claude-3-', 'c3-')}</span>
                    </div>
                    {r.error && (
                      <p
                        className="text-xs rounded p-2"
                        style={{ background: 'rgba(251,146,60,0.08)', color: '#fb923c', border: '1px solid rgba(251,146,60,0.2)' }}
                      >
                        Error: {r.error}
                      </p>
                    )}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )
      })}
    </div>
  )
}
