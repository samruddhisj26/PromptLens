import { Link } from 'react-router-dom'
import { useTasks } from '../api/hooks'
import EmptyState from '../components/shared/EmptyState'
import LoadingSpinner from '../components/shared/LoadingSpinner'

export default function Dashboard() {
  const { data: tasks = [], isLoading } = useTasks()

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size={8} />
      </div>
    )
  }

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900 dark:text-slate-100">Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">Your prompt evaluation tasks</p>
        </div>
        <Link
          to="/tasks/new"
          className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
        >
          + New Task
        </Link>
      </div>

      {tasks.length === 0 ? (
        <EmptyState icon="🧪" message="No tasks yet — create one to get started." />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {tasks.map(t => (
            <Link
              key={t.id}
              to={`/tasks/${t.id}`}
              className="bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 p-5 shadow-sm hover:shadow-md hover:border-indigo-300 dark:hover:border-indigo-500 transition-all"
            >
              <div className="flex items-start justify-between mb-3">
                <h2 className="font-semibold text-slate-900 dark:text-slate-100 text-base">{t.name}</h2>
                <span className="w-2.5 h-2.5 mt-1 rounded-full bg-green-400 shrink-0" />
              </div>
              {t.description && (
                <p className="text-xs text-slate-500 dark:text-slate-400 mb-3 line-clamp-2">{t.description}</p>
              )}
              <div className="flex flex-wrap gap-1.5">
                {(t.model_list ?? []).map(m => (
                  <span
                    key={m}
                    className="text-xs bg-slate-100 dark:bg-slate-700 text-slate-600 dark:text-slate-300 px-2 py-0.5 rounded-full"
                  >
                    {m.replace('claude-', '')}
                  </span>
                ))}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
