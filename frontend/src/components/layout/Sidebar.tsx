import { Link, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useTasks } from '../../api/hooks'
import { useTheme } from '../../store/theme'

function HealthDot({ accuracy }: { accuracy?: number | null }) {
  if (accuracy == null) return <span className="w-2 h-2 rounded-full bg-slate-600 shrink-0" />
  if (accuracy >= 0.75) return (
    <span className="relative w-2 h-2 shrink-0">
      <span className="absolute inset-0 rounded-full bg-emerald-400 animate-ping opacity-50" />
      <span className="relative block w-2 h-2 rounded-full bg-emerald-400" />
    </span>
  )
  if (accuracy >= 0.5) return <span className="w-2 h-2 rounded-full bg-amber-400 shrink-0" />
  return <span className="w-2 h-2 rounded-full bg-orange-400 shrink-0" />
}

export default function Sidebar() {
  const { data: tasks = [] } = useTasks()
  const { pathname } = useLocation()
  const { dark, toggle } = useTheme()

  return (
    <aside
      className="w-60 shrink-0 flex flex-col border-r border-slate-800"
      style={{ background: '#080f1a', minHeight: '100vh' }}
    >
      {/* Logo */}
      <div className="px-5 py-5 border-b border-slate-800">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M9 1L3 9h5l-1 6 7-9H9l1-5z" fill="white" stroke="white" strokeWidth="0.5" strokeLinejoin="round"/>
            </svg>
          </div>
          <span className="font-bold text-base tracking-tight gradient-text-brand">
            PromptLens
          </span>
        </Link>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto py-4 px-3">
        {/* Dashboard link */}
        <Link
          to="/"
          className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm mb-1 transition-all ${
            pathname === '/'
              ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
              : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
          }`}
        >
          <svg className="w-4 h-4 shrink-0" viewBox="0 0 20 20" fill="currentColor">
            <path d="M10.707 2.293a1 1 0 00-1.414 0l-7 7a1 1 0 001.414 1.414L4 10.414V17a1 1 0 001 1h2a1 1 0 001-1v-2a1 1 0 011-1h2a1 1 0 011 1v2a1 1 0 001 1h2a1 1 0 001-1v-6.586l.293.293a1 1 0 001.414-1.414l-7-7z" />
          </svg>
          <span>Dashboard</span>
        </Link>

        {/* Tasks section */}
        <div className="mt-4 mb-2">
          <p className="px-3 text-xs font-semibold text-slate-600 uppercase tracking-widest">
            Tasks
          </p>
        </div>

        {tasks.length === 0 && (
          <p className="px-3 text-xs text-slate-600 mt-2 italic">No tasks yet</p>
        )}

        {tasks.map(t => {
          const active = pathname.startsWith(`/tasks/${t.id}`)
          // Get last run accuracy if available (tasks don't carry it, just use null)
          return (
            <motion.div
              key={t.id}
              whileHover={{ x: 2 }}
              transition={{ duration: 0.15 }}
            >
              <Link
                to={`/tasks/${t.id}`}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm mb-0.5 transition-all ${
                  active
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
                }`}
              >
                <HealthDot />
                <span className="truncate flex-1">{t.name}</span>
                {active && (
                  <svg className="w-3 h-3 shrink-0 opacity-60" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clipRule="evenodd" />
                  </svg>
                )}
              </Link>
            </motion.div>
          )
        })}
      </nav>

      {/* Bottom section */}
      <div className="px-3 pb-4 border-t border-slate-800 pt-3 space-y-2">
        {/* Theme toggle */}
        <button
          onClick={toggle}
          title={dark ? 'Switch to light mode' : 'Switch to dark mode'}
          className="flex items-center gap-2.5 w-full px-3 py-2 rounded-lg text-sm text-slate-400 hover:bg-slate-800/60 hover:text-slate-200 transition-all"
        >
          <span className="text-base leading-none">{dark ? '☀️' : '🌙'}</span>
          <span>{dark ? 'Light mode' : 'Dark mode'}</span>
        </button>

        {/* User profile */}
        <div className="flex items-center gap-3 px-3 py-2 rounded-lg glass">
          <div className="w-7 h-7 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white text-xs font-bold shrink-0">
            P
          </div>
          <div className="min-w-0">
            <p className="text-xs font-medium text-slate-200 truncate">Personal</p>
            <p className="text-xs text-slate-500 truncate">promptlens.local</p>
          </div>
        </div>
      </div>
    </aside>
  )
}
