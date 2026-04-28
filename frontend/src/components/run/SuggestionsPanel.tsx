import { motion } from 'framer-motion'
import type { Suggestion } from '../../api/types'

interface Props {
  suggestions: Suggestion[]
  onClose: () => void
  loading: boolean
}

function DiffView({ after }: { after: string }) {
  return (
    <div className="font-mono text-xs">
      <p className="text-emerald-400 mb-1 text-xs font-sans font-medium">Suggested rewrite</p>
      <pre
        className="rounded-lg p-3 whitespace-pre-wrap break-words text-emerald-300 h-32 overflow-y-auto"
        style={{ background: 'rgba(52,211,153,0.06)', border: '1px solid rgba(52,211,153,0.2)' }}
      >
        {after}
      </pre>
    </div>
  )
}

export default function SuggestionsPanel({ suggestions, onClose, loading }: Props) {
  return (
    <motion.div
      initial={{ x: 480, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      exit={{ x: 480, opacity: 0 }}
      transition={{ type: 'spring', damping: 25, stiffness: 200 }}
      className="fixed inset-y-0 right-0 w-[480px] z-50 flex flex-col"
      style={{
        background: 'rgba(8,15,26,0.95)',
        backdropFilter: 'blur(20px)',
        borderLeft: '1px solid rgba(148,163,184,0.12)',
        boxShadow: '-20px 0 60px rgba(0,0,0,0.5)',
      }}
    >
      <div
        className="flex items-center justify-between px-5 py-4"
        style={{ borderBottom: '1px solid rgba(148,163,184,0.08)' }}
      >
        <div className="flex items-center gap-2">
          <span className="text-indigo-400">✦</span>
          <h2 className="text-sm font-semibold text-slate-200">Suggested Rewrites</h2>
        </div>
        <button
          onClick={onClose}
          className="text-slate-500 hover:text-slate-200 transition-colors text-xl leading-none w-7 h-7 flex items-center justify-center rounded-lg hover:bg-white/5"
        >
          ×
        </button>
      </div>
      <div className="flex-1 overflow-y-auto px-5 py-5">
        {loading && (
          <div className="flex flex-col items-center justify-center h-40 gap-3">
            <div
              className="w-6 h-6 rounded-full border-2 animate-spin"
              style={{ borderColor: 'rgba(99,102,241,0.2)', borderTopColor: '#818cf8' }}
            />
            <p className="text-sm text-slate-500">Asking Claude for rewrites…</p>
          </div>
        )}
        {!loading && suggestions.length === 0 && (
          <p className="text-sm text-slate-600 text-center mt-16">No suggestions available.</p>
        )}
        {!loading && suggestions.map(s => (
          <div
            key={s.variant_id}
            className="mb-6 pb-6"
            style={{ borderBottom: '1px solid rgba(148,163,184,0.06)' }}
          >
            <p className="font-medium text-slate-200 text-sm mb-3">{s.variant_name}</p>
            <DiffView after={s.suggested_rewrite} />
            <p className="text-xs text-slate-500 italic mt-3 leading-relaxed">{s.rationale}</p>
          </div>
        ))}
      </div>
    </motion.div>
  )
}
