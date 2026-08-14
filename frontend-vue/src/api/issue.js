import request from './request'
import { buildQuery } from '@/utils/format'

export const issueApi = {
  // 获取问题列表（支持状态筛选）
  getIssues: (projectId, params) =>
    request.get(`/api/projects/${projectId}/issues` + buildQuery(params)),
  // 获取问题详情
  getIssue: (id) => request.get(`/api/issues/${id}`),
  // 创建问题
  createIssue: (projectId, data) =>
    request.post(`/api/projects/${projectId}/issues`, data),
  // 指派整改
  assignIssue: (id, data) => request.post(`/api/issues/${id}/assign`, data),
  // 提交复核
  submitIssueReview: (id, data) => request.post(`/api/issues/${id}/submit-review`, data),
  // 审核通过
  approveIssue: (id, data) => request.post(`/api/issues/${id}/approve`, data),
  // 审核驳回
  rejectIssue: (id, data) => request.post(`/api/issues/${id}/reject`, data),
}
