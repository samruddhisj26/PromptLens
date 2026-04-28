import type { Suggestion } from '../../api/types'

interface Props {
  suggestions: Suggestion[]
  onClose: () => void
  loading: boolean
}

function DiffView({ before, after }: { before: string; after: string }) {
  return (
    <div className="grid grid-cols-2 gap-2 font-mono text-xs">
      <div>
        <p className="text-slate-500 dark:text-slate-400 mb-1 text-xs font-sans">Current</p>
        <pre className="bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg p-3 whitespace-pre-wrap break-words text-slate-700 dark:text-slate-300 h-32 overflow-y-auto">{before}</pre>
      </div>
      <div>
        <p className="text-green-600 dark:text-green-400 mb-1 text-xs font-sans">Suggested</p>
        <pre className="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-3 whitespace-pre-wrap break-words text-green-800 dark:text-green-300 h-32 overflow-y-auto">{after}</pre>
      </div>
    </div>
  )
}

export default function SuggestionsPanel({ suggestions, onClose, loading }: Props) {
  return (
    <div className="fixed inset-y-0 right-0 w-[480px] bg-white dark:bg-slate-800 border-l border-slate-200 dark:border-slate-700 shadow-xl z-50 flex flex-col">
      <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100 dark:border-slate-700">
        <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">Suggested Rewrites</h2>
        <button onClick={onClose} className="text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 text-xl leading-none">×</button>
      </div>
      <div className="flex-1 overflow-y-auto px-5 py-5">
        {loading && (
          <div className="flex flex-col items-center justify-center h-40 gap-3 text-slate-400 dark:text-slate-500">
            <div className="w-6 h-6 rounded-full border-2 border-slate-200 dark:border-slate-600 border-t-indigo-600 animate-spin" />
            <p className="text-sm">Asking Claude for rewrites…</p>
          </div>
        )}
        {!loading && suggestions.length === 0 && (
          <p className="text-sm text-slate-400 dark:text-slate-500 text-center mt-16">No suggestions available.</p>
        )}
        {!loading && suggestions.map(s => (
          <div key={s.variant_id} className="mb-6">
            <p className="font-medium text-slate-800 dark:text-slate-200 text-sm mb-3">{s.variant_name}</p>
            <DiffView before="" after={s.suggested_rewrite} />
            <p className="text-xs text-slate-500 dark:text-slate-400 italic mt-3">{s.rationale}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
