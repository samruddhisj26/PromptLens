import type { Scorecard } from '../../api/types'

const COLS: { key: keyof Scorecard; label: string; fmt: (v: number) => string; hib: boolean }[] = [
  { key: 'accuracy', label: 'Accuracy', fmt: v => `${(v * 100).toFixed(1)}%`, hib: true },
  { key: 'deepeval_answer_relevancy', label: 'Relevancy', fmt: v => v.toFixed(3), hib: true },
  { key: 'deepeval_faithfulness', label: 'Faithfulness', fmt: v => v.toFixed(3), hib: true },
  { key: 'deepeval_hallucination', label: 'Hallucination', fmt: v => v.toFixed(3), hib: false },
  { key: 'semantic_consistency', label: 'Consistency', fmt: v => v.toFixed(3), hib: true },
  { key: 'token_cost_usd', label: 'Cost ($)', fmt: v => `$${v.toFixed(4)}`, hib: false },
  { key: 'avg_latency_ms', label: 'Latency', fmt: v => `${v.toFixed(0)}ms`, hib: false },
  { key: 'sample_count', label: 'Samples', fmt: v => String(v), hib: true },
]

function color(v: number, hib: boolean) {
  const good = hib ? v >= 0.8 : v <= 0.2
  const bad = hib ? v < 0.5 : v > 0.5
  if (good) return 'text-green-700 bg-green-50 dark:text-green-300 dark:bg-green-900/30'
  if (bad) return 'text-red-700 bg-red-50 dark:text-red-300 dark:bg-red-900/30'
  return 'text-yellow-700 bg-yellow-50 dark:text-yellow-300 dark:bg-yellow-900/30'
}

interface Props { scorecards: Scorecard[] }

export default function ScorecardTable({ scorecards }: Props) {
  if (!scorecards.length) return null
  return (
    <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-slate-50 dark:bg-slate-900 border-b border-slate-200 dark:border-slate-700 text-xs text-slate-500 dark:text-slate-400 uppercase tracking-wider">
            <th className="text-left px-4 py-3">Variant</th>
            <th className="text-left px-4 py-3">Model</th>
            {COLS.map(c => <th key={c.key} className="text-right px-3 py-3">{c.label}</th>)}
          </tr>
        </thead>
        <tbody>
          {scorecards.map((sc, i) => (
            <tr key={sc.id} className={i % 2 === 1 ? 'bg-slate-50 dark:bg-slate-800/50' : 'bg-white dark:bg-slate-800'}>
              <td className="px-4 py-3 font-medium text-slate-800 dark:text-slate-200">v{sc.variant_id}</td>
              <td className="px-4 py-3 text-slate-600 dark:text-slate-400 text-xs">{sc.model.replace('claude-', '')}</td>
              {COLS.map(c => {
                const v = (sc as any)[c.key] as number | null
                return (
                  <td key={c.key} className="px-3 py-3 text-right">
                    {v !== null && v !== undefined ? (
                      <span className={`inline-block px-1.5 py-0.5 rounded text-xs font-mono ${color(v, c.hib)}`}>
                        {c.fmt(v)}
                      </span>
                    ) : (
                      <span className="text-slate-300 dark:text-slate-600 text-xs">—</span>
                    )}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
