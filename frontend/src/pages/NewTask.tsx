import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useCreateTask } from '../api/hooks'

const DEFAULT_MODELS = ['claude-3-5-haiku-20241022', 'claude-3-5-sonnet-20241022']

export default function NewTask() {
  const navigate = useNavigate()
  const create = useCreateTask()
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [models, setModels] = useState(DEFAULT_MODELS.join(', '))
  const [error, setError] = useState('')

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!name.trim()) { setError('Name is required'); return }
    const model_list = models.split(',').map(m => m.trim()).filter(Boolean)
    const task = await create.mutateAsync({ name: name.trim(), description: description.trim() || null, model_list })
    navigate(`/tasks/${task.id}`)
  }

  const inputCls = "w-full border border-slate-300 dark:border-slate-600 rounded-lg px-3 py-2 text-sm bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"

  return (
    <div className="p-8 max-w-lg">
      <h1 className="text-2xl font-semibold text-slate-900 dark:text-slate-100 mb-6">New Task</h1>
      <form onSubmit={handleSubmit} className="space-y-5">
        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Task name</label>
          <input className={inputCls} value={name} onChange={e => setName(e.target.value)} placeholder="e.g. customer-support-qa" />
          {error && <p className="text-xs text-red-500 mt-1">{error}</p>}
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Description</label>
          <textarea className={inputCls} rows={3} value={description} onChange={e => setDescription(e.target.value)} />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Models (comma-separated)</label>
          <input className={`${inputCls} font-mono`} value={models} onChange={e => setModels(e.target.value)} />
        </div>
        <div className="flex gap-3">
          <button type="submit" disabled={create.isPending}
            className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium px-4 py-2 rounded-lg disabled:opacity-50 transition-colors">
            {create.isPending ? 'Creating…' : 'Create Task'}
          </button>
          <button type="button" onClick={() => navigate('/')}
            className="text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 text-sm px-4 py-2">
            Cancel
          </button>
        </div>
      </form>
    </div>
  )
}
