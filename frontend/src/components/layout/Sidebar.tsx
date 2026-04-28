import { Link, useLocation } from 'react-router-dom'
import { useTasks } from '../../api/hooks'
import { useTheme } from '../../store/theme'

export default function Sidebar() {
  const { data: tasks = [] } = useTasks()
  const { pathname } = useLocation()
  const { dark, toggle } = useTheme()

  return (
    <aside className="w-56 shrink-0 bg-slate-900 min-h-screen flex flex-col">
      <div className="px-5 py-5 border-b border-slate-700 flex items-center justify-between">
        <Link to="/" className="text-white font-semibold text-lg tracking-tight">
          PromptLens
        </Link>
        <button
          onClick={toggle}
          title={dark ? 'Switch to light mode' : 'Switch to dark mode'}
          className="text-slate-400 hover:text-white transition-colors text-base leading-none"
        >
          {dark ? '☀️' : '🌙'}
        </button>
      </div>
      <nav className="flex-1 overflow-y-auto py-3">
        <p className="px-5 text-xs font-medium text-slate-500 uppercase tracking-wider mb-1">
          Tasks
        </p>
        {tasks.length === 0 && (
          <p className="px-5 text-xs text-slate-600 mt-2">No tasks yet</p>
        )}
        {tasks.map(t => {
          const active = pathname.startsWith(`/tasks/${t.id}`)
          return (
            <Link
              key={t.id}
              to={`/tasks/${t.id}`}
              className={`flex items-center gap-2 px-5 py-2 text-sm transition-colors ${
                active
                  ? 'bg-indigo-700 text-white'
                  : 'text-slate-300 hover:bg-slate-800 hover:text-white'
              }`}
            >
              <span className="w-2 h-2 rounded-full shrink-0 bg-green-400" />
              <span className="truncate">{t.name}</span>
            </Link>
          )
        })}
      </nav>
      <div className="px-4 py-4 border-t border-slate-700">
        <Link
          to="/tasks/new"
          className="block w-full text-center text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white rounded-md py-2 transition-colors"
        >
          + New Task
        </Link>
      </div>
    </aside>
  )
}
