import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import * as api from './client'

export const useTasks = () => useQuery({ queryKey: ['tasks'], queryFn: api.getTasks })
export const useTask = (id: number) =>
  useQuery({ queryKey: ['task', id], queryFn: () => api.getTask(id), enabled: !!id })

export const useVariants = (taskId: number) =>
  useQuery({ queryKey: ['variants', taskId], queryFn: () => api.getVariants(taskId), enabled: !!taskId })

export const useTestCases = (taskId: number, page = 1) =>
  useQuery({
    queryKey: ['testcases', taskId, page],
    queryFn: () => api.getTestCases(taskId, page),
    enabled: !!taskId,
  })

export const useRun = (id: number) =>
  useQuery({ queryKey: ['run', id], queryFn: () => api.getRun(id), enabled: !!id })

export const useHistory = (taskId: number) =>
  useQuery({ queryKey: ['history', taskId], queryFn: () => api.getHistory(taskId), enabled: !!taskId })

export const useCreateTask = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: api.createTask,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['tasks'] }),
  })
}

export const useUpdateTask = (id: number) => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: Parameters<typeof api.updateTask>[1]) => api.updateTask(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['tasks'] })
      qc.invalidateQueries({ queryKey: ['task', id] })
    },
  })
}

export const useDeleteTask = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: api.deleteTask,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['tasks'] }),
  })
}

export const useCreateVariant = (taskId: number) => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: Parameters<typeof api.createVariant>[1]) => api.createVariant(taskId, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['variants', taskId] }),
  })
}

export const useUpdateVariant = (taskId: number) => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Parameters<typeof api.updateVariant>[1] }) =>
      api.updateVariant(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['variants', taskId] }),
  })
}

export const useDeleteVariant = (taskId: number) => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: api.deleteVariant,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['variants', taskId] }),
  })
}

export const useImportCsv = (taskId: number) => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => api.importCsv(taskId, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['testcases', taskId] }),
  })
}

export const useTriggerRun = (taskId: number) => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (cfg: Parameters<typeof api.triggerRun>[1]) => api.triggerRun(taskId, cfg),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['history', taskId] }),
  })
}

export const useSuggestions = () =>
  useMutation({
    mutationFn: ({ runId, variantIds }: { runId: number; variantIds: number[] }) =>
      api.getSuggestions(runId, variantIds),
  })
