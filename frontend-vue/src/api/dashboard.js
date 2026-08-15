import request from './request'

export const dashboardApi = {
  getStats: (projectId) => request.get(`/api/projects/${projectId}/dashboard/stats`),
  getSummary: () => request.get('/api/dashboard/summary'),
  getSmartSuggestions: (projectId) => request.get(`/api/dashboard/smart-suggestions?project_id=${projectId}`),
  getTemplates: () => request.get('/api/templates/stages'),
  getTaskTemplates: (stageId) => request.get(`/api/templates/stages/${stageId}/tasks`),
  health: () => request.get('/api/health'),
  getInitStatus: () => request.get('/api/init/status'),
}
