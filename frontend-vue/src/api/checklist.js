import request from './request'

export const checklistApi = {
  getByTask: (taskId) => request.get(`/api/tasks/${taskId}/checklists`),
  submit: (taskId, data) => request.post(`/api/tasks/${taskId}/checklists/submit`, data),
  getHistory: (taskId) => request.get(`/api/tasks/${taskId}/checklists/history`),
}
