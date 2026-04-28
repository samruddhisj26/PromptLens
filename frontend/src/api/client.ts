import axios from 'axios'
import type {
  PromptVariant, RunDetail, RunSummary,
  Suggestion, Task, TestCase,
} from './types'

const http = axios.create({ baseURL: '/api' })

// Tasks
export const getTasks = () => http.get<Task[]>('/tasks').then(r => r.data)
export const getTask = (id: number) => http.get<Task>(`/tasks/${id}`).then(r => r.data)
export const createTask = (data: Partial<Task>) => http.post<Task>('/tasks', data).then(r => r.data)
export const updateTask = (id: number, data: Partial<Task>) =>
  http.patch<Task>(`/tasks/${id}`, data).then(r => r.data)
export const deleteTask = (id: number) => http.delete(`/tasks/${id}`)

// Variants
export const getVariants = (taskId: number) =>
  http.get<PromptVariant[]>(`/tasks/${taskId}/variants`).then(r => r.data)
export const createVariant = (taskId: number, data: Partial<PromptVariant>) =>
  http.post<PromptVariant>(`/tasks/${taskId}/variants`, data).then(r => r.data)
export const updateVariant = (id: number, data: Partial<PromptVariant>) =>
  http.patch<PromptVariant>(`/variants/${id}`, data).then(r => r.data)
export const deleteVariant = (id: number) => http.delete(`/variants/${id}`)

// Test cases
export const getTestCases = (taskId: number, page = 1, size = 10) =>
  http.get<{ items: TestCase[]; total: number }>(`/tasks/${taskId}/test-cases`, {
    params: { page, size },
  }).then(r => r.data)
export const importCsv = (taskId: number, file: File) => {
  const fd = new FormData()
  fd.append('file', file)
  return http.post(`/tasks/${taskId}/import-csv`, fd).then(r => r.data)
}

// Runs
export const triggerRun = (
  taskId: number,
  cfg: { models?: string[]; variant_ids?: number[] | 'all'; consistency_k?: number },
) => http.post<{ run_id: number; status: string }>(`/tasks/${taskId}/run`, cfg).then(r => r.data)

export const getRun = (id: number) => http.get<RunDetail>(`/runs/${id}`).then(r => r.data)
export const getHistory = (taskId: number) =>
  http.get<RunSummary[]>(`/tasks/${taskId}/history`).then(r => r.data)
export const cancelRun = (id: number) => http.delete(`/runs/${id}`)

export const getSuggestions = (runId: number, variantIds: number[]) =>
  http.post<Suggestion[]>(`/runs/${runId}/suggest`, { variant_ids: variantIds }).then(r => r.data)
