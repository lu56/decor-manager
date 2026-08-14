import request from './request'

export const stageApi = {
  get: (id) => request.get(`/api/stages/${id}`),
  start: (id, data) => request.post(`/api/stages/${id}/start`, data),
  complete: (id) => request.post(`/api/stages/${id}/complete`),
  update: (id, data) => request.put(`/api/stages/${id}`, data),
}
