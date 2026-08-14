import request from './request'

export const dashboardApi = {
  getStats: (projectId) => request.get(`/api/projects/${projectId}/dashboard/stats`),
  getSummary: () => request.get('/api/dashboard/summary'),
  getTemplates: () => request.get('/api/templates/stages'),
  getTaskTemplates: (stageId) => request.get(`/api/templates/stages/${stageId}/tasks`),
  health: () => request.get('/api/health'),
  getInitStatus: () => request.get('/api/init/status'),
}
