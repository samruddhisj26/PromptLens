import type { Scorecard } from '../../api/types'

const COLS: { key: keyof Scorecard; label: string; fmt: (v: number) => string; hib: boolean }[] = [
  { key: 'accuracy', label: 'Accuracy', fmt: v => `${(v * 100).toFixed(1)}%`, hib: true },
  { key: 'deepeval_answer_relevancy', label: 'Relevancy', fmt: v => v.toFixed(3), hib: true },
  { key: 'deepeval_faithfulness', label: 'Faithfulness', fmt: v => v.toFixed(3), hib: true },
  { key: 'deepeval_hallucination', label: 'Hallucination', fmt: v => v.toFixed(3), hib: false },
  { key: 'semantic_consistency', label: 'Consistency', fmt: v => v.toFixed(3), hib: true },
  { key: 'token_cost_usd', label: 'Cost ($)', fmt: v => `$${v.toFixed(4)}`, hib: false },
  { key: 'avg_latency_ms', label: 'Latency', fmt: v => `${v.toFixed(0)}ms`, hib: false },
  { key: 'sample_count', label: 'n', fmt: v => String(v), hib: true },
]

function metricStyle(v: number, hib: boolean): React.CSSProperties {
  const good = hib ? v >= 0.8 : v <= 0.2
  const bad = hib ? v < 0.5 : v > 0.5
  if (good) return { background: 'rgba(52,211,153,0.12)', color: '#34d399', border: '1px solid rgba(52,211,153,0.2)' }
  if (bad) return { background: 'rgba(251,146,60,0.12)', color: '#fb923c', border: '1px solid rgba(251,146,60,0.2)' }
  return { background: 'rgba(251,191,36,0.1)', color: '#fbbf24', border: '1px solid rgba(251,191,36,0.2)' }
}

interface Props { scorecards: Scorecard[] }

export default function ScorecardTable({ scorecards }: Props) {
  if (!scorecards.length) return null
  return (
    <div className="glass rounded-xl overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr
            className="text-xs text-slate-500 uppercase tracking-wider"
            style={{ borderBottom: '1px solid rgba(148,163,184,0.08)', background: 'rgba(2,6,23,0.4)' }}
          >
            <th className="text-left px-4 py-3">Variant</th>
            <th className="text-left px-4 py-3">Model</th>
            {COLS.map(c => <th key={c.key} className="text-right px-3 py-3">{c.label}</th>)}
          </tr>
        </thead>
        <tbody>
          {scorecards.map((sc, i) => (
            <tr
              key={sc.id}
              style={{
                borderBottom: i < scorecards.length - 1 ? '1px solid rgba(148,163,184,0.05)' : 'none',
                background: i % 2 === 1 ? 'rgba(15,23,42,0.3)' : 'transparent',
              }}
            >
              <td className="px-4 py-3 font-medium text-slate-200">v{sc.variant_id}</td>
              <td className="px-4 py-3 text-slate-500 text-xs font-mono">{sc.model.replace('claude-3-', 'c3-').replace('claude-', '')}</td>
              {COLS.map(c => {
                const v = (sc as unknown as Record<string, unknown>)[c.key] as number | null
                return (
                  <td key={c.key} className="px-3 py-3 text-right">
                    {v !== null && v !== undefined ? (
                      <span
                        className="inline-block px-1.5 py-0.5 rounded text-xs font-mono"
                        style={c.key === 'sample_count' ? { color: '#64748b' } : metricStyle(v, c.hib)}
                      >
                        {c.fmt(v)}
                      </span>
                    ) : (
                      <span className="text-slate-700 text-xs">—</span>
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
