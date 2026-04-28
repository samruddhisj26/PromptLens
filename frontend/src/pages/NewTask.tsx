import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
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

  const inputStyle = {
    background: 'rgba(2,6,23,0.6)',
    border: '1px solid rgba(148,163,184,0.12)',
    borderRadius: '0.5rem',
    padding: '0.5rem 0.75rem',
    color: '#e2e8f0',
    fontSize: '0.875rem',
    outline: 'none',
    width: '100%',
    transition: 'border-color 0.15s',
  }

  return (
    <div className="p-6 max-w-lg mx-auto">
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <div className="flex items-center gap-2 mb-1">
          <span className="text-indigo-400">✦</span>
          <h1 className="text-2xl font-bold gradient-text">New Task</h1>
        </div>
        <p className="text-sm text-slate-500">Set up a new prompt evaluation pipeline</p>
      </motion.div>

      <motion.form
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        onSubmit={handleSubmit}
        className="glass rounded-xl p-6 space-y-5"
      >
        <div>
          <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
            Task name *
          </label>
          <input
            style={inputStyle}
            value={name}
            onChange={e => setName(e.target.value)}
            placeholder="e.g. customer-support-qa"
          />
          {error && <p className="text-xs text-orange-400 mt-1">{error}</p>}
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
            Description
          </label>
          <textarea
            style={{ ...inputStyle, resize: 'none' }}
            rows={3}
            value={description}
            onChange={e => setDescription(e.target.value)}
            placeholder="What does this task evaluate?"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
            Models (comma-separated)
          </label>
          <input
            style={{ ...inputStyle, fontFamily: 'monospace', fontSize: '0.75rem' }}
            value={models}
            onChange={e => setModels(e.target.value)}
          />
          <p className="text-xs text-slate-600 mt-1.5">
            Use Anthropic model IDs, e.g. <code className="text-indigo-400">claude-3-5-haiku-20241022</code>
          </p>
        </div>

        <div className="flex gap-3 pt-2">
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            type="submit"
            disabled={create.isPending}
            className="text-sm font-medium px-5 py-2 rounded-lg disabled:opacity-50 transition-all glow-indigo"
            style={{ background: 'rgba(99,102,241,0.25)', color: '#a5b4fc', border: '1px solid rgba(99,102,241,0.4)' }}
          >
            {create.isPending ? 'Creating…' : 'Create Task'}
          </motion.button>
          <button
            type="button"
            onClick={() => navigate('/')}
            className="text-sm text-slate-500 hover:text-slate-300 px-4 py-2 transition-colors"
          >
            Cancel
          </button>
        </div>
      </motion.form>
    </div>
  )
}
