import request from './request'

export const searchApi = {
  global: (params) => request.get('/api/search', { params }),
}
