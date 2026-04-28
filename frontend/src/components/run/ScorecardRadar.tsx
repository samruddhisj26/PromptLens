import {
  Legend,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'
import type { Scorecard } from '../../api/types'

const AXES = [
  { key: 'accuracy', label: 'Accuracy', hib: true },
  { key: 'deepeval_answer_relevancy', label: 'Relevancy', hib: true },
  { key: 'semantic_consistency', label: 'Consistency', hib: true },
  { key: 'deepeval_faithfulness', label: 'Faithfulness', hib: true },
  { key: 'token_cost_usd', label: 'Cost (inv)', hib: false },
]

const COLORS = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6']

function buildChartData(scorecards: Scorecard[]) {
  // For each axis, collect all raw values to normalise
  const allVals: Record<string, number[]> = {}
  for (const ax of AXES) {
    allVals[ax.key] = scorecards
      .map(s => (s as unknown as Record<string, unknown>)[ax.key] as number | null)
      .filter((v): v is number => v !== null)
  }

  // chart data = one object per axis with a field per scorecard
  return AXES.map(ax => {
    const xs = allVals[ax.key]
    const min = xs.length ? Math.min(...xs) : 0
    const max = xs.length ? Math.max(...xs) : 1
    const spread = max - min < 1e-9 ? 1 : max - min

    const point: Record<string, string | number> = { axis: ax.label }
    scorecards.forEach((sc, i) => {
      const raw = (sc as unknown as Record<string, unknown>)[ax.key] as number | null
      let norm = raw !== null ? (raw - min) / spread : 0
      if (!ax.hib) norm = 1 - norm
      point[`sc_${i}`] = Math.round(norm * 100) / 100
    })
    return point
  })
}

interface Props { scorecards: Scorecard[] }

export default function ScorecardRadar({ scorecards }: Props) {
  if (!scorecards.length) return null
  const data = buildChartData(scorecards)

  return (
    <div className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-4 shadow-sm">
      <h3 className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-4">Scorecard Radar</h3>
      <ResponsiveContainer width="100%" height={280}>
        <RadarChart cx="50%" cy="50%" outerRadius="75%" data={data}>
          <PolarGrid stroke="#e2e8f0" />
          <PolarAngleAxis dataKey="axis" tick={{ fontSize: 11, fill: 'currentColor' }} className="text-slate-500 dark:text-slate-400" />
          {scorecards.map((sc, i) => (
            <Radar
              key={sc.id}
              name={`v${sc.variant_id}/${sc.model.replace('claude-', '')}`}
              dataKey={`sc_${i}`}
              stroke={COLORS[i % COLORS.length]}
              fill={COLORS[i % COLORS.length]}
              fillOpacity={0.15}
            />
          ))}
          <Legend wrapperStyle={{ fontSize: 11 }} />
          <Tooltip />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
