import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useDeleteTask, useTask, useTriggerRun } from '../api/hooks'
import VariantsTab from '../components/task/VariantsTab'
import TestCasesTab from '../components/task/TestCasesTab'
import RunHistoryTab from '../components/task/RunHistoryTab'
import LoadingSpinner from '../components/shared/LoadingSpinner'

type Tab = 'variants' | 'testcases' | 'history'

export default function TaskDetail() {
  const { id } = useParams<{ id: string }>()
  const taskId = Number(id)
  const { data: task, isLoading } = useTask(taskId)
  const triggerRun = useTriggerRun(taskId)
  const deleteTask = useDeleteTask()
  const navigate = useNavigate()
  const [tab, setTab] = useState<Tab>('variants')
  const [running, setRunning] = useState(false)

  if (isLoading) return <div className="flex items-center justify-center h-64"><LoadingSpinner size={8} /></div>
  if (!task) return <div className="p-8 text-orange-400">Task not found.</div>

  async function handleRun() {
    setRunning(true)
    try {
      const r = await triggerRun.mutateAsync({ consistency_k: 3 })
      navigate(`/runs/${r.run_id}`)
    } finally {
      setRunning(false)
    }
  }

  async function handleDelete() {
    if (!confirm(`Delete task "${task!.name}"? This cannot be undone.`)) return
    await deleteTask.mutateAsync(taskId)
    navigate('/')
  }

  const tabs: { key: Tab; label: string; icon: string }[] = [
    { key: 'variants', label: 'Variants', icon: '⚗️' },
    { key: 'testcases', label: 'Test Cases', icon: '📋' },
    { key: 'history', label: 'Run History', icon: '📈' },
  ]

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-6"
      >
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-indigo-400">✦</span>
              <h1 className="text-2xl font-bold gradient-text">{task.name}</h1>
            </div>
            {task.description && (
              <p className="text-sm text-slate-500 mb-3">{task.description}</p>
            )}
            <div className="flex flex-wrap gap-1.5">
              {(task.model_list ?? []).map(m => (
                <span
                  key={m}
                  className="text-xs px-2 py-0.5 rounded-md font-mono"
                  style={{ background: 'rgba(99,102,241,0.12)', color: '#a5b4fc', border: '1px solid rgba(99,102,241,0.2)' }}
                >
                  {m.replace('claude-3-', 'c3-').replace('claude-', '')}
                </span>
              ))}
            </div>
          </div>

          <div className="flex gap-2 shrink-0">
            <motion.button
              whileHover={{ scale: 1.03 }}
              whileTap={{ scale: 0.97 }}
              onClick={handleRun}
              disabled={running}
              className="flex items-center gap-2 text-sm font-medium px-4 py-2 rounded-lg disabled:opacity-50 transition-all glow-indigo"
              style={{ background: 'rgba(99,102,241,0.25)', color: '#a5b4fc', border: '1px solid rgba(99,102,241,0.4)' }}
            >
              {running ? (
                <LoadingSpinner size={3} />
              ) : (
                <svg className="w-4 h-4" viewBox="0 0 20 20" fill="currentColor">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z" clipRule="evenodd" />
                </svg>
              )}
              {running ? 'Starting…' : 'Trigger Run'}
            </motion.button>

            <button
              onClick={() => navigate(`/tasks/${taskId}/changelog`)}
              className="text-sm text-slate-400 hover:text-slate-200 px-3 py-2 rounded-lg hover:bg-slate-800/60 transition-all"
            >
              Changelog
            </button>

            <button
              onClick={handleDelete}
              className="text-sm text-slate-600 hover:text-orange-400 px-3 py-2 rounded-lg hover:bg-orange-400/10 transition-all"
            >
              Delete
            </button>
          </div>
        </div>
      </motion.div>

      {/* Tabs */}
      <div className="flex gap-1 p-1 rounded-xl mb-6 w-fit" style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(148,163,184,0.08)' }}>
        {tabs.map(t => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`flex items-center gap-1.5 px-4 py-2 text-sm font-medium rounded-lg transition-all ${
              tab === t.key
                ? 'text-slate-100'
                : 'text-slate-500 hover:text-slate-300'
            }`}
            style={tab === t.key ? { background: 'rgba(99,102,241,0.2)', border: '1px solid rgba(99,102,241,0.3)' } : {}}
          >
            <span className="text-sm">{t.icon}</span>
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <motion.div
        key={tab}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
      >
        {tab === 'variants' && <VariantsTab taskId={taskId} />}
        {tab === 'testcases' && <TestCasesTab taskId={taskId} />}
        {tab === 'history' && <RunHistoryTab taskId={taskId} />}
      </motion.div>
    </div>
  )
}
