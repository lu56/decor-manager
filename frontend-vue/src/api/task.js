import request from './request'

export const taskApi = {
  // 获取阶段下任务列表
  getTasks: (stageId) => request.get(`/api/stages/${stageId}/tasks`),
  // 获取任务详情
  getTask: (id) => request.get(`/api/tasks/${id}`),
  // 启动任务
  startTask: (id, data) => request.post(`/api/tasks/${id}/start`, data),
  // 暂停任务
  pauseTask: (id, data) => request.post(`/api/tasks/${id}/pause`, data),
  // 恢复任务
  resumeTask: (id, data) => request.post(`/api/tasks/${id}/resume`, data),
  // 提交验收
  submitTask: (id, data) => request.post(`/api/tasks/${id}/submit`, data),
  // 整改重新提交
  resubmitTask: (id, data) => request.post(`/api/tasks/${id}/resubmit`, data),
}
