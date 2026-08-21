import request from './request'
import { buildQuery } from '@/utils/format'

export const projectApi = {
  list: () => request.get('/api/projects'),
  get: (id) => request.get(`/api/projects/${id}`),
  create: (data) => request.post('/api/projects', data),
  update: (id, data) => request.put(`/api/projects/${id}`, data),
  updateBudget: (id, budget_total) => request.patch(`/api/projects/${id}/budget`, { budget_total }),
  updateStatus: (id, status) => request.patch(`/api/projects/${id}/status`, { status }),
  getProgress: (id) => request.get(`/api/projects/${id}/progress`),
  getStages: (projectId) => request.get(`/api/projects/${projectId}/stages`),
  getDashboardStats: (projectId) => request.get(`/api/projects/${projectId}/dashboard/stats`),
  delete: (id) => request.delete(`/api/projects/${id}`),
}
