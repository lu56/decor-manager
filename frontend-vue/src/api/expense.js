import request from './request'
import { buildQuery } from '@/utils/format'

export const expenseApi = {
  list: (projectId, params) => request.get(`/api/projects/${projectId}/expenses${buildQuery(params)}`),
  stats: (projectId) => request.get(`/api/projects/${projectId}/expenses/stats`),
  get: (id) => request.get(`/api/expenses/${id}`),
  create: (projectId, data) => request.post(`/api/projects/${projectId}/expenses`, data),
  update: (id, data) => request.put(`/api/expenses/${id}`, data),
  delete: (id) => request.delete(`/api/expenses/${id}`),
}
