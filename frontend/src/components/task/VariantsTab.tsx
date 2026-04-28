import { useState } from 'react'
import { useCreateVariant, useDeleteVariant, useUpdateVariant, useVariants } from '../../api/hooks'
import EmptyState from '../shared/EmptyState'

interface Props { taskId: number }

function VariantCard({
  v, taskId,
}: {
  v: { id: number; name: string; template_text: string; version: number; is_active: boolean }
  taskId: number
}) {
  const [editing, setEditing] = useState(false)
  const [text, setText] = useState(v.template_text)
  const update = useUpdateVariant(taskId)
  const del = useDeleteVariant(taskId)

  async function save() {
    await update.mutateAsync({ id: v.id, data: { template_text: text } })
    setEditing(false)
  }

  return (
    <div className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-5 shadow-sm">
      <div className="flex items-start justify-between mb-3">
        <div>
          <span className="font-medium text-slate-900 dark:text-slate-100 text-sm">{v.name}</span>
          <span className="ml-2 text-xs bg-slate-100 dark:bg-slate-700 text-slate-500 dark:text-slate-400 px-1.5 py-0.5 rounded">v{v.version}</span>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setEditing(!editing)} className="text-xs text-indigo-600 dark:text-indigo-400 hover:underline">
            {editing ? 'Cancel' : 'Edit'}
          </button>
          <button onClick={() => del.mutateAsync(v.id)} className="text-xs text-red-500 hover:underline">Delete</button>
        </div>
      </div>
      {editing ? (
        <div>
          <textarea
            className="w-full font-mono text-xs border border-slate-300 dark:border-slate-600 rounded-lg p-3 bg-white dark:bg-slate-900 text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            rows={6} value={text} onChange={e => setText(e.target.value)}
          />
          <button onClick={save} disabled={update.isPending}
            className="mt-2 text-xs bg-indigo-600 text-white px-3 py-1.5 rounded-lg disabled:opacity-50">
            Save as new version
          </button>
        </div>
      ) : (
        <pre className="font-mono text-xs bg-slate-50 dark:bg-slate-900 border border-slate-100 dark:border-slate-700 rounded-lg p-3 whitespace-pre-wrap break-words text-slate-700 dark:text-slate-300 line-clamp-4">
          {v.template_text}
        </pre>
      )}
    </div>
  )
}

export default function VariantsTab({ taskId }: Props) {
  const { data: variants = [] } = useVariants(taskId)
  const create = useCreateVariant(taskId)
  const [adding, setAdding] = useState(false)
  const [newName, setNewName] = useState('')
  const [newText, setNewText] = useState('{{input}}')

  async function handleAdd() {
    if (!newName.trim()) return
    await create.mutateAsync({ name: newName.trim(), template_text: newText })
    setAdding(false); setNewName(''); setNewText('{{input}}')
  }

  const active = variants.filter(v => v.is_active)
  const inputCls = "w-full border border-slate-300 dark:border-slate-600 rounded-lg px-3 py-2 text-sm bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500"

  return (
    <div>
      {active.length === 0 && !adding && (
        <EmptyState icon="📝" message="No variants yet — add one below." />
      )}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-4">
        {active.map(v => <VariantCard key={v.id} v={v} taskId={taskId} />)}
      </div>

      {adding ? (
        <div className="bg-white dark:bg-slate-800 border border-indigo-200 dark:border-indigo-700 rounded-xl p-5 shadow-sm">
          <p className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-3">New Variant</p>
          <input className={`${inputCls} mb-3`} placeholder="Variant name" value={newName} onChange={e => setNewName(e.target.value)} />
          <textarea className={`${inputCls} font-mono text-xs`} rows={5} value={newText} onChange={e => setNewText(e.target.value)} />
          <div className="flex gap-2 mt-3">
            <button onClick={handleAdd} disabled={create.isPending}
              className="text-xs bg-indigo-600 text-white px-3 py-1.5 rounded-lg disabled:opacity-50">Add Variant</button>
            <button onClick={() => setAdding(false)} className="text-xs text-slate-500 dark:text-slate-400">Cancel</button>
          </div>
        </div>
      ) : (
        <button onClick={() => setAdding(true)}
          className="w-full border-2 border-dashed border-slate-200 dark:border-slate-700 hover:border-indigo-300 dark:hover:border-indigo-500 text-slate-400 dark:text-slate-500 hover:text-indigo-500 rounded-xl p-5 text-sm transition-colors">
          + Add Variant
        </button>
      )}
    </div>
  )
}
