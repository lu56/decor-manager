import request from './request'
import { buildQuery } from '@/utils/format'

export const eventApi = {
  list: (projectId, params) => request.get(`/api/projects/${projectId}/events${buildQuery(params)}`),
  timeline: (projectId, params) => request.get(`/api/projects/${projectId}/events/timeline${buildQuery(params)}`),
  stats: (projectId) => request.get(`/api/projects/${projectId}/events/stats`),
  get: (id) => request.get(`/api/events/${id}`),
  create: (projectId, data) => request.post(`/api/projects/${projectId}/events`, data),
  update: (id, data) => request.put(`/api/events/${id}`, data),
  delete: (id) => request.delete(`/api/events/${id}`),
}
