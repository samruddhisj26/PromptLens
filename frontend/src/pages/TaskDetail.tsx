import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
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
  if (!task) return <div className="p-8 text-red-500">Task not found.</div>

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

  const tabs: { key: Tab; label: string }[] = [
    { key: 'variants', label: 'Variants' },
    { key: 'testcases', label: 'Test Cases' },
    { key: 'history', label: 'Run History' },
  ]

  return (
    <div className="p-8">
      <p className="text-xs text-slate-400 dark:text-slate-500 mb-4">
        <Link to="/" className="hover:text-indigo-500">Dashboard</Link>
        {' / '}
        <span className="text-slate-600 dark:text-slate-400">{task.name}</span>
      </p>

      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900 dark:text-slate-100">{task.name}</h1>
          {task.description && <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{task.description}</p>}
          <div className="flex flex-wrap gap-1.5 mt-2">
            {(task.model_list ?? []).map(m => (
              <span key={m} className="text-xs bg-indigo-50 dark:bg-indigo-900/40 text-indigo-700 dark:text-indigo-300 px-2 py-0.5 rounded-full">
                {m.replace('claude-', '')}
              </span>
            ))}
          </div>
        </div>
        <div className="flex gap-2">
          <button onClick={handleRun} disabled={running}
            className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium px-4 py-2 rounded-lg disabled:opacity-50 transition-colors">
            {running ? 'Starting…' : '▶ Trigger Run'}
          </button>
          <Link
            to={`/tasks/${taskId}/changelog`}
            className="text-sm text-slate-600 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 px-3 py-2"
          >
            Changelog
          </Link>
          <button onClick={handleDelete} className="text-red-500 hover:text-red-400 text-sm px-3 py-2">
            Delete
          </button>
        </div>
      </div>

      <div className="border-b border-slate-200 dark:border-slate-700 mb-6">
        <div className="flex gap-0">
          {tabs.map(t => (
            <button key={t.key} onClick={() => setTab(t.key)}
              className={`px-4 py-2.5 text-sm font-medium border-b-2 -mb-px transition-colors ${
                tab === t.key
                  ? 'border-indigo-600 text-indigo-600 dark:text-indigo-400 dark:border-indigo-400'
                  : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'
              }`}>
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {tab === 'variants' && <VariantsTab taskId={taskId} />}
      {tab === 'testcases' && <TestCasesTab taskId={taskId} />}
      {tab === 'history' && <RunHistoryTab taskId={taskId} />}
    </div>
  )
}
