import request from './request'
import { buildQuery } from '@/utils/format'

export const materialApi = {
  list: (projectId, params) => request.get(`/api/projects/${projectId}/materials${buildQuery(params)}`),
  stats: (projectId) => request.get(`/api/projects/${projectId}/materials/stats`),
  get: (id) => request.get(`/api/materials/${id}`),
  create: (projectId, data) => request.post(`/api/projects/${projectId}/materials`, data),
  update: (id, data) => request.put(`/api/materials/${id}`, data),
  delete: (id) => request.delete(`/api/materials/${id}`),
}
