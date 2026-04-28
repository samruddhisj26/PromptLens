import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import AppShell from './components/layout/AppShell'
import Changelog from './pages/Changelog'
import Dashboard from './pages/Dashboard'
import NewTask from './pages/NewTask'
import RunView from './pages/RunView'
import TaskDetail from './pages/TaskDetail'

const qc = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 30_000 } } })

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<Dashboard />} />
            <Route path="tasks/new" element={<NewTask />} />
            <Route path="tasks/:id" element={<TaskDetail />} />
            <Route path="runs/:id" element={<RunView />} />
            <Route path="tasks/:id/changelog" element={<Changelog />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
