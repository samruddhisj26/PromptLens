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

const COLORS = ['#818cf8', '#34d399', '#fbbf24', '#fb923c', '#c084fc']

function buildChartData(scorecards: Scorecard[]) {
  const allVals: Record<string, number[]> = {}
  for (const ax of AXES) {
    allVals[ax.key] = scorecards
      .map(s => (s as unknown as Record<string, unknown>)[ax.key] as number | null)
      .filter((v): v is number => v !== null)
  }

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
    <div className="glass rounded-xl p-4">
      <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-4">
        Scorecard Radar
      </h3>
      <ResponsiveContainer width="100%" height={280}>
        <RadarChart cx="50%" cy="50%" outerRadius="70%" data={data}>
          <PolarGrid stroke="rgba(148,163,184,0.1)" />
          <PolarAngleAxis
            dataKey="axis"
            tick={{ fontSize: 10, fill: '#64748b' }}
          />
          {scorecards.map((sc, i) => (
            <Radar
              key={sc.id}
              name={`v${sc.variant_id}/${sc.model.replace('claude-3-', '').replace('claude-', '')}`}
              dataKey={`sc_${i}`}
              stroke={COLORS[i % COLORS.length]}
              fill={COLORS[i % COLORS.length]}
              fillOpacity={0.12}
              strokeWidth={1.5}
            />
          ))}
          <Legend
            wrapperStyle={{ fontSize: 10, color: '#64748b' }}
          />
          <Tooltip
            contentStyle={{
              background: 'rgba(8,15,26,0.9)',
              border: '1px solid rgba(148,163,184,0.15)',
              borderRadius: '8px',
              fontSize: '11px',
              color: '#cbd5e1',
            }}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
