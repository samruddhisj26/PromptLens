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
    <div className="glass rounded-xl p-5">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="font-medium text-slate-200 text-sm">{v.name}</span>
          <span
            className="text-xs px-1.5 py-0.5 rounded font-mono"
            style={{ background: 'rgba(99,102,241,0.12)', color: '#a5b4fc', border: '1px solid rgba(99,102,241,0.2)' }}
          >
            v{v.version}
          </span>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => setEditing(!editing)}
            className="text-xs text-indigo-400 hover:text-indigo-300 transition-colors"
          >
            {editing ? 'Cancel' : 'Edit'}
          </button>
          <button
            onClick={() => del.mutateAsync(v.id)}
            className="text-xs text-slate-600 hover:text-orange-400 transition-colors"
          >
            Delete
          </button>
        </div>
      </div>
      {editing ? (
        <div>
          <textarea
            className="w-full font-mono text-xs rounded-lg p-3 text-slate-200 focus:outline-none resize-none"
            style={{ background: 'rgba(2,6,23,0.7)', border: '1px solid rgba(99,102,241,0.3)' }}
            rows={6}
            value={text}
            onChange={e => setText(e.target.value)}
          />
          <button
            onClick={save}
            disabled={update.isPending}
            className="mt-2 text-xs px-3 py-1.5 rounded-lg disabled:opacity-50 transition-all"
            style={{ background: 'rgba(99,102,241,0.2)', color: '#a5b4fc', border: '1px solid rgba(99,102,241,0.3)' }}
          >
            Save as new version
          </button>
        </div>
      ) : (
        <pre
          className="font-mono text-xs rounded-lg p-3 whitespace-pre-wrap break-words text-slate-400 line-clamp-5"
          style={{ background: 'rgba(2,6,23,0.5)', border: '1px solid rgba(148,163,184,0.06)' }}
        >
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
  const inputCls = "w-full rounded-lg px-3 py-2 text-sm text-slate-200 focus:outline-none transition-colors"
  const inputStyle = { background: 'rgba(2,6,23,0.7)', border: '1px solid rgba(148,163,184,0.12)' }

  return (
    <div>
      {active.length === 0 && !adding && (
        <EmptyState icon="📝" message="No variants yet — add one below." />
      )}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-4">
        {active.map(v => <VariantCard key={v.id} v={v} taskId={taskId} />)}
      </div>

      {adding ? (
        <div
          className="rounded-xl p-5"
          style={{ background: 'rgba(99,102,241,0.06)', border: '1px solid rgba(99,102,241,0.25)' }}
        >
          <p className="text-sm font-medium text-slate-300 mb-3">New Variant</p>
          <input
            className={`${inputCls} mb-3`}
            style={inputStyle}
            placeholder="Variant name"
            value={newName}
            onChange={e => setNewName(e.target.value)}
          />
          <textarea
            className={`${inputCls} font-mono text-xs`}
            style={inputStyle}
            rows={5}
            value={newText}
            onChange={e => setNewText(e.target.value)}
          />
          <div className="flex gap-3 mt-3">
            <button
              onClick={handleAdd}
              disabled={create.isPending}
              className="text-xs px-3 py-1.5 rounded-lg disabled:opacity-50 transition-all"
              style={{ background: 'rgba(99,102,241,0.2)', color: '#a5b4fc', border: '1px solid rgba(99,102,241,0.3)' }}
            >
              Add Variant
            </button>
            <button
              onClick={() => setAdding(false)}
              className="text-xs text-slate-500 hover:text-slate-300 transition-colors"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <button
          onClick={() => setAdding(true)}
          className="w-full rounded-xl p-5 text-sm text-slate-600 hover:text-indigo-400 transition-all"
          style={{ border: '2px dashed rgba(148,163,184,0.15)' }}
        >
          + Add Variant
        </button>
      )}
    </div>
  )
}
