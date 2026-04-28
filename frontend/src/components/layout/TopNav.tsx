import { Link, useLocation, useParams } from 'react-router-dom'
import { useTasks } from '../../api/hooks'

function useBreadcrumbs() {
  const { pathname } = useLocation()
  const { id, runId } = useParams<{ id?: string; runId?: string }>()
  const { data: tasks = [] } = useTasks()

  const crumbs: { label: string; to?: string }[] = [{ label: 'Dashboard', to: '/' }]

  if (pathname.startsWith('/tasks/new')) {
    crumbs.push({ label: 'New Task' })
  } else if (id && pathname.startsWith('/tasks/')) {
    const task = tasks.find(t => String(t.id) === id)
    const taskName = task?.name ?? `Task ${id}`
    crumbs.push({ label: taskName, to: `/tasks/${id}` })

    if (runId) {
      crumbs.push({ label: `Run #${runId}` })
    } else if (pathname.includes('/changelog')) {
      crumbs.push({ label: 'Changelog' })
    }
  } else if (runId && pathname.startsWith('/runs/')) {
    crumbs.push({ label: `Run #${runId}` })
  }

  return crumbs
}

export default function TopNav() {
  const crumbs = useBreadcrumbs()

  return (
    <header
      className="sticky top-0 z-30 flex items-center justify-between px-6 py-3 border-b border-slate-800"
      style={{ background: 'rgba(8, 15, 26, 0.85)', backdropFilter: 'blur(12px)' }}
    >
      {/* Breadcrumbs */}
      <nav className="flex items-center gap-1.5 text-sm">
        {crumbs.map((crumb, i) => (
          <span key={i} className="flex items-center gap-1.5">
            {i > 0 && <span className="text-slate-600">/</span>}
            {crumb.to && i < crumbs.length - 1 ? (
              <Link to={crumb.to} className="text-slate-500 hover:text-slate-200 transition-colors">
                {crumb.label}
              </Link>
            ) : (
              <span className="text-slate-200 font-medium">{crumb.label}</span>
            )}
          </span>
        ))}
      </nav>

      {/* Actions */}
      <div className="flex items-center gap-2">
        <Link
          to="/tasks/new"
          className="flex items-center gap-1.5 text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white px-3 py-1.5 rounded-lg transition-all glow-indigo hover:shadow-lg"
        >
          <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M10 3a1 1 0 011 1v5h5a1 1 0 110 2h-5v5a1 1 0 11-2 0v-5H4a1 1 0 110-2h5V4a1 1 0 011-1z" clipRule="evenodd" />
          </svg>
          New Task
        </Link>
      </div>
    </header>
  )
}
