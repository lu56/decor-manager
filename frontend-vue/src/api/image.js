import request from './request'
import { buildQuery } from '@/utils/format'

export const imageApi = {
  list: (projectId, params) => request.get(`/api/projects/${projectId}/images${buildQuery(params)}`),
  stats: (projectId) => request.get(`/api/projects/${projectId}/images/stats`),
  get: (id) => request.get(`/api/images/${id}`),
  update: (id, data) => request.put(`/api/images/${id}`, data),
  delete: (id) => request.delete(`/api/images/${id}`),
  fileUrl: (id) => `/api/images/${id}/file`,
  uploadUrl: (projectId) => `/api/projects/${projectId}/images/upload`,
}
