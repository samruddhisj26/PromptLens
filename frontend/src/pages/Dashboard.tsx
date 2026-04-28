import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { useTasks, useHistory, useTriggerRun } from '../api/hooks'
import EmptyState from '../components/shared/EmptyState'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import DonutRing from '../components/shared/DonutRing'
import type { Task, RunSummary } from '../api/types'

// ── Stat card ──────────────────────────────────────────────────────────────

interface StatCardProps {
  label: string
  value: string
  sub?: string
  icon: string
  color: string
}

function StatCard({ label, value, sub, icon, color }: StatCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass rounded-xl p-4 flex items-center gap-4"
    >
      <div
        className="w-10 h-10 rounded-lg flex items-center justify-center text-lg shrink-0"
        style={{ background: `${color}20`, border: `1px solid ${color}30` }}
      >
        {icon}
      </div>
      <div className="min-w-0">
        <p className="text-xs text-slate-500 font-medium uppercase tracking-wide">{label}</p>
        <p className="text-xl font-bold text-slate-100 leading-tight">{value}</p>
        {sub && <p className="text-xs text-slate-500 mt-0.5">{sub}</p>}
      </div>
    </motion.div>
  )
}

// ── Task card ──────────────────────────────────────────────────────────────

function accuracyColor(acc: number | null | undefined): string {
  if (acc == null) return '#64748b'
  if (acc >= 0.75) return '#34d399' // emerald-400
  if (acc >= 0.5) return '#fbbf24'  // amber-400
  return '#fb923c'                   // orange-400
}

function TaskCard({ task, latestRun }: { task: Task; latestRun?: RunSummary }) {
  const navigate = useNavigate()
  const triggerRun = useTriggerRun(task.id)

  const bestAccuracy = latestRun?.scorecards?.reduce(
    (best, sc) => sc.accuracy != null ? Math.max(best ?? -1, sc.accuracy) : best,
    null as number | null
  )

  const prevAccuracy: number | null = null // Would need 2nd-to-last run; use null for now
  const delta = bestAccuracy != null && prevAccuracy != null ? bestAccuracy - prevAccuracy : null

  const ringColor = accuracyColor(bestAccuracy)
  const accLabel = bestAccuracy != null ? `${Math.round(bestAccuracy * 100)}%` : '—'

  async function handleRun(e: React.MouseEvent) {
    e.preventDefault()
    e.stopPropagation()
    try {
      const result = await triggerRun.mutateAsync({
        models: task.model_list,
        variant_ids: 'all',
        consistency_k: 1,
      })
      navigate(`/runs/${result.run_id}`)
    } catch {
      // ignore
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.97 }}
      animate={{ opacity: 1, scale: 1 }}
      whileHover={{ y: -2, scale: 1.01 }}
      transition={{ duration: 0.2 }}
      className="glass glass-hover rounded-xl p-5 cursor-pointer group relative overflow-hidden"
      onClick={() => navigate(`/tasks/${task.id}`)}
    >
      {/* Subtle gradient overlay on hover */}
      <div
        className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none rounded-xl"
        style={{ background: 'linear-gradient(135deg, rgba(99,102,241,0.05) 0%, transparent 60%)' }}
      />

      <div className="flex items-start justify-between mb-4">
        <div className="flex-1 min-w-0 pr-4">
          <h2 className="font-semibold text-slate-100 text-sm mb-0.5 truncate">{task.name}</h2>
          {task.description && (
            <p className="text-xs text-slate-500 line-clamp-2">{task.description}</p>
          )}
        </div>

        {/* Donut ring */}
        <div className="shrink-0">
          <DonutRing
            value={bestAccuracy ?? 0}
            size={56}
            stroke={4}
            color={ringColor}
            label={accLabel}
            sublabel="acc"
          />
        </div>
      </div>

      {/* Model badges */}
      <div className="flex flex-wrap gap-1.5 mb-4">
        {(task.model_list ?? []).slice(0, 3).map(m => (
          <span
            key={m}
            className="text-xs px-2 py-0.5 rounded-md font-mono"
            style={{ background: 'rgba(99,102,241,0.12)', color: '#a5b4fc', border: '1px solid rgba(99,102,241,0.2)' }}
          >
            {m.replace('claude-3-', 'c3-').replace('claude-', '')}
          </span>
        ))}
        {(task.model_list ?? []).length > 3 && (
          <span className="text-xs text-slate-600">+{task.model_list.length - 3}</span>
        )}
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between">
        {/* Delta badge */}
        {delta != null ? (
          <span
            className="text-xs font-semibold px-2 py-0.5 rounded-md"
            style={
              delta > 0.01
                ? { background: 'rgba(52,211,153,0.12)', color: '#34d399', border: '1px solid rgba(52,211,153,0.2)' }
                : delta < -0.01
                ? { background: 'rgba(251,146,60,0.12)', color: '#fb923c', border: '1px solid rgba(251,146,60,0.2)' }
                : { background: 'rgba(100,116,139,0.12)', color: '#64748b', border: '1px solid rgba(100,116,139,0.2)' }
            }
          >
            {delta > 0.01 ? `+${Math.round(delta * 100)}%` : delta < -0.01 ? `${Math.round(delta * 100)}%` : 'Stable'}
          </span>
        ) : latestRun ? (
          <span className="text-xs text-slate-600">
            {latestRun.status === 'running' ? (
              <span className="text-indigo-400 flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-pulse" />
                Running
              </span>
            ) : (
              <span className="text-slate-600">No baseline</span>
            )}
          </span>
        ) : (
          <span className="text-xs text-slate-600">No runs yet</span>
        )}

        {/* Run button */}
        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={handleRun}
          disabled={triggerRun.isPending}
          className="flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg transition-all"
          style={{
            background: 'rgba(99,102,241,0.2)',
            color: '#a5b4fc',
            border: '1px solid rgba(99,102,241,0.3)',
          }}
        >
          {triggerRun.isPending ? (
            <LoadingSpinner size={3} />
          ) : (
            <>
              <svg className="w-3 h-3" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z" clipRule="evenodd" />
              </svg>
              Run
            </>
          )}
        </motion.button>
      </div>
    </motion.div>
  )
}

// ── Task card with history ──────────────────────────────────────────────────

function TaskCardWithHistory({ task }: { task: Task }) {
  const { data: history = [] } = useHistory(task.id)
  const latestRun = history[0]
  return <TaskCard task={task} latestRun={latestRun} />
}

// ── Stats row ──────────────────────────────────────────────────────────────

function StatsRow({ tasks }: { tasks: Task[] }) {
  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-8">
      <StatCard
        label="Total Tasks"
        value={String(tasks.length)}
        sub="prompt pipelines"
        icon="🧪"
        color="#6366f1"
      />
      <StatCard
        label="Avg Accuracy"
        value="—"
        sub="across all runs"
        icon="🎯"
        color="#34d399"
      />
      <StatCard
        label="Runs Today"
        value="—"
        sub="evaluations"
        icon="⚡"
        color="#fbbf24"
      />
      <StatCard
        label="Total Cost"
        value="—"
        sub="USD this month"
        icon="💰"
        color="#fb923c"
      />
    </div>
  )
}

// ── Dashboard page ──────────────────────────────────────────────────────────

export default function Dashboard() {
  const { data: tasks = [], isLoading } = useTasks()
  const [search, setSearch] = useState('')

  const filtered = tasks.filter(t =>
    t.name.toLowerCase().includes(search.toLowerCase())
  )

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size={8} />
      </div>
    )
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <div className="flex items-center gap-2 mb-1">
          <span className="text-indigo-400 text-lg">✦</span>
          <h1 className="text-2xl font-bold gradient-text">Dashboard</h1>
        </div>
        <p className="text-sm text-slate-500">Monitor and compare your prompt evaluation tasks</p>
      </motion.div>

      {/* Stats */}
      <StatsRow tasks={tasks} />

      {/* Tasks section */}
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wide">
          Tasks ({filtered.length})
        </h2>
        {/* Search */}
        {tasks.length > 0 && (
          <div className="relative">
            <svg className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-500" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M8 4a4 4 0 100 8 4 4 0 000-8zM2 8a6 6 0 1110.89 3.476l4.817 4.817a1 1 0 01-1.414 1.414l-4.816-4.816A6 6 0 012 8z" clipRule="evenodd" />
            </svg>
            <input
              type="text"
              placeholder="Search tasks…"
              value={search}
              onChange={e => setSearch(e.target.value)}
              className="pl-8 pr-3 py-1.5 text-xs rounded-lg text-slate-300 placeholder-slate-600 outline-none focus:border-indigo-500/50 transition-colors"
              style={{ background: 'rgba(30,41,59,0.5)', border: '1px solid rgba(148,163,184,0.1)' }}
            />
          </div>
        )}
      </div>

      {tasks.length === 0 ? (
        <EmptyState icon="🧪" message="No tasks yet — create one to get started." />
      ) : filtered.length === 0 ? (
        <EmptyState icon="🔍" message={`No tasks match "${search}"`} />
      ) : (
        <AnimatePresence>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
            {filtered.map((t, i) => (
              <motion.div
                key={t.id}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.06 }}
              >
                <TaskCardWithHistory task={t} />
              </motion.div>
            ))}
          </div>
        </AnimatePresence>
      )}
    </div>
  )
}
