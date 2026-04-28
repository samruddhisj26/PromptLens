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
      const r: any = await importCsv.mutateAsync(file)
      setImportMsg(`Imported ${r.imported ?? '?'} rows`)
    } catch {
      setImportMsg('Import failed — check CSV format')
    }
  }

  return (
    <div>
      <div
        onDragOver={e => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={e => { e.preventDefault(); setDragOver(false); const f = e.dataTransfer.files[0]; if (f) handleFile(f) }}
        onClick={() => inputRef.current?.click()}
        className={`border-2 border-dashed rounded-xl p-6 mb-6 text-center cursor-pointer transition-colors ${
          dragOver
            ? 'border-indigo-400 bg-indigo-50 dark:bg-indigo-900/20'
            : 'border-slate-200 dark:border-slate-700 hover:border-indigo-300 dark:hover:border-indigo-500'
        }`}
      >
        <input ref={inputRef} type="file" accept=".csv" className="hidden"
          onChange={e => { const f = e.target.files?.[0]; if (f) handleFile(f) }} />
        <p className="text-sm text-slate-500 dark:text-slate-400">
          {importCsv.isPending ? 'Uploading…' : 'Drop a CSV here or click to upload'}
        </p>
        <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">
          Required columns: <code className="bg-slate-100 dark:bg-slate-700 px-1 rounded">input</code>,{' '}
          <code className="bg-slate-100 dark:bg-slate-700 px-1 rounded">expected_output</code>
        </p>
        {importMsg && (
          <p className={`text-xs mt-2 ${importMsg.startsWith('Imported') ? 'text-green-600' : 'text-red-500'}`}>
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
          <div className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 overflow-hidden shadow-sm">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-900 border-b border-slate-200 dark:border-slate-700 text-xs text-slate-500 dark:text-slate-400 uppercase tracking-wider">
                  <th className="text-left px-4 py-3 w-8">#</th>
                  <th className="text-left px-4 py-3">Input</th>
                  <th className="text-left px-4 py-3">Expected Output</th>
                  <th className="text-left px-4 py-3 w-20">Context?</th>
                </tr>
              </thead>
              <tbody>
                {items.map((tc, i) => (
                  <tr key={tc.id} className={i % 2 === 1 ? 'bg-slate-50 dark:bg-slate-800/50' : 'bg-white dark:bg-slate-800'}>
                    <td className="px-4 py-3 text-slate-400 dark:text-slate-500 text-xs">{(page - 1) * pageSize + i + 1}</td>
                    <td className="px-4 py-3 text-slate-700 dark:text-slate-300 truncate max-w-xs">{tc.input}</td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-400 truncate max-w-xs">{tc.expected_output}</td>
                    <td className="px-4 py-3 text-center">
                      {tc.context
                        ? <span className="text-green-500">✓</span>
                        : <span className="text-slate-300 dark:text-slate-600">—</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {totalPages > 1 && (
            <div className="flex justify-end gap-2 mt-4">
              <button disabled={page <= 1} onClick={() => setPage(p => p - 1)}
                className="text-xs px-3 py-1.5 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400 rounded-lg disabled:opacity-40 hover:bg-slate-100 dark:hover:bg-slate-800">
                ← Prev
              </button>
              <span className="text-xs text-slate-500 dark:text-slate-400 self-center">{page} / {totalPages}</span>
              <button disabled={page >= totalPages} onClick={() => setPage(p => p + 1)}
                className="text-xs px-3 py-1.5 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400 rounded-lg disabled:opacity-40 hover:bg-slate-100 dark:hover:bg-slate-800">
                Next →
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
