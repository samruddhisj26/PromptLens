import { useRef, useState } from 'react'
import { useImportCsv, useTestCases } from '../../api/hooks'
import EmptyState from '../shared/EmptyState'
import LoadingSpinner from '../shared/LoadingSpinner'

interface Props { taskId: number }

export default function TestCasesTab({ taskId }: Props) {
  const [page, setPage] = useState(1)
  const { data, isLoading } = useTestCases(taskId, page)
  const importCsv = useImportCsv(taskId)
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragOver, setDragOver] = useState(false)
  const [importMsg, setImportMsg] = useState('')

  const items = data?.items ?? []
  const total = data?.total ?? 0
  const pageSize = 10
  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  async function handleFile(file: File) {
    if (!file.name.endsWith('.csv')) { setImportMsg('Please upload a .csv file'); return }
    try {
      const r: { imported?: number } = await importCsv.mutateAsync(file)
      setImportMsg(`Imported ${r.imported ?? '?'} rows`)
    } catch {
      setImportMsg('Import failed — check CSV format')
    }
  }

  const btnStyle = {
    background: 'rgba(99,102,241,0.12)',
    color: '#a5b4fc',
    border: '1px solid rgba(99,102,241,0.2)',
  }

  return (
    <div>
      {/* CSV drop zone */}
      <div
        onDragOver={e => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={e => { e.preventDefault(); setDragOver(false); const f = e.dataTransfer.files[0]; if (f) handleFile(f) }}
        onClick={() => inputRef.current?.click()}
        className="rounded-xl p-6 mb-6 text-center cursor-pointer transition-all"
        style={{
          border: `2px dashed ${dragOver ? 'rgba(99,102,241,0.6)' : 'rgba(148,163,184,0.12)'}`,
          background: dragOver ? 'rgba(99,102,241,0.06)' : 'rgba(15,23,42,0.3)',
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv"
          className="hidden"
          onChange={e => { const f = e.target.files?.[0]; if (f) handleFile(f) }}
        />
        <div className="text-2xl mb-2 opacity-60">📤</div>
        <p className="text-sm text-slate-400">
          {importCsv.isPending ? 'Uploading…' : 'Drop a CSV here or click to upload'}
        </p>
        <p className="text-xs text-slate-600 mt-1">
          Required:{' '}
          <code className="px-1.5 py-0.5 rounded text-indigo-400" style={{ background: 'rgba(99,102,241,0.1)' }}>input</code>
          {', '}
          <code className="px-1.5 py-0.5 rounded text-indigo-400" style={{ background: 'rgba(99,102,241,0.1)' }}>expected_output</code>
        </p>
        {importMsg && (
          <p className={`text-xs mt-2 ${importMsg.startsWith('Imported') ? 'text-emerald-400' : 'text-orange-400'}`}>
            {importMsg}
          </p>
        )}
      </div>

      {isLoading ? (
        <div className="flex justify-center py-8"><LoadingSpinner /></div>
      ) : items.length === 0 ? (
        <EmptyState icon="📄" message="No test cases yet — upload a CSV above." />
      ) : (
        <>
          <div className="glass rounded-xl overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr
                  className="text-xs text-slate-500 uppercase tracking-wider"
                  style={{ borderBottom: '1px solid rgba(148,163,184,0.08)', background: 'rgba(2,6,23,0.4)' }}
                >
                  <th className="text-left px-4 py-3 w-8">#</th>
                  <th className="text-left px-4 py-3">Input</th>
                  <th className="text-left px-4 py-3">Expected Output</th>
                  <th className="text-left px-4 py-3 w-20">Context</th>
                </tr>
              </thead>
              <tbody>
                {items.map((tc, i) => (
                  <tr
                    key={tc.id}
                    style={{
                      borderBottom: i < items.length - 1 ? '1px solid rgba(148,163,184,0.05)' : 'none',
                      background: i % 2 === 1 ? 'rgba(15,23,42,0.3)' : 'transparent',
                    }}
                  >
                    <td className="px-4 py-3 text-slate-600 text-xs">{(page - 1) * pageSize + i + 1}</td>
                    <td className="px-4 py-3 text-slate-300 truncate max-w-xs">{tc.input}</td>
                    <td className="px-4 py-3 text-slate-500 truncate max-w-xs">{tc.expected_output}</td>
                    <td className="px-4 py-3 text-center">
                      {tc.context
                        ? <span className="text-emerald-400">✓</span>
                        : <span className="text-slate-700">—</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {totalPages > 1 && (
            <div className="flex justify-end items-center gap-3 mt-4">
              <button
                disabled={page <= 1}
                onClick={() => setPage(p => p - 1)}
                className="text-xs px-3 py-1.5 rounded-lg disabled:opacity-30 transition-all"
                style={btnStyle}
              >
                ← Prev
              </button>
              <span className="text-xs text-slate-500">{page} / {totalPages}</span>
              <button
                disabled={page >= totalPages}
                onClick={() => setPage(p => p + 1)}
                className="text-xs px-3 py-1.5 rounded-lg disabled:opacity-30 transition-all"
                style={btnStyle}
              >
                Next →
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
