import request from './request'

export const knowledgeApi = {
  search: (params) => request.get('/api/knowledge/search', { params }),
  detail: (knId) => request.get(`/api/knowledge/${knId}`),
}
