/**
 * payout/api.js - 支出台账独立 axios 实例（V2.6.0）
 * 隔离：不 import 现有 request.js / auth store；Cookie 用 payout_session（后端独立签发）
 * 401 → 跳 /payout/login
 */
import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const payoutApi = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '',
  timeout: 30000,
  withCredentials: true,
})

payoutApi.interceptors.response.use(
  (response) => {
    const { code, msg, data } = response.data
    if (code === 0) return data
    ElMessage.error(msg || '操作失败')
    return Promise.reject(new Error(msg || '操作失败'))
  },
  (error) => {
    const url = error.config?.url || ''
    if (error.response?.status === 401 && !url.includes('/auth/')) {
      ElMessage.error('请先登录台账')
      router.push('/payout/login')
      return Promise.reject(error)
    }
    const msg = error.response?.data?.msg
    if (msg) ElMessage.error(msg)
    else ElMessage.error('网络连接失败，请检查网络')
    return Promise.reject(error)
  },
)

export default payoutApi

/**
 * V3.0.0 家庭装修费用管理 API（/api/payout/v2）
 * 图片文件访问沿用 v2.7 路由 /api/payout/images/{id}/file（按 id 通查新旧图片）
 */
export const baseUrl = payoutApi.defaults.baseURL || ''

export const imgUrl = (id) => `${baseUrl}/api/payout/images/${id}/file`

export const payoutV2 = {
  // 阶段 / 分类
  stages: (includeInactive) => payoutApi.get('/api/payout/v2/stages', { params: includeInactive ? { include_inactive: true } : {} }),
  createStage: (d) => payoutApi.post('/api/payout/v2/stages', d),
  updateStage: (id, d) => payoutApi.put(`/api/payout/v2/stages/${id}`, d),
  deleteStage: (id) => payoutApi.delete(`/api/payout/v2/stages/${id}`),
  createCategory: (d) => payoutApi.post('/api/payout/v2/categories', d),
  updateCategory: (id, d) => payoutApi.put(`/api/payout/v2/categories/${id}`, d),
  deleteCategory: (id) => payoutApi.delete(`/api/payout/v2/categories/${id}`),
  // 费用
  expenses: (params) => payoutApi.get('/api/payout/v2/expenses', { params }),
  expense: (id) => payoutApi.get(`/api/payout/v2/expenses/${id}`),
  createExpense: (d) => payoutApi.post('/api/payout/v2/expenses', d),
  updateExpense: (id, d) => payoutApi.put(`/api/payout/v2/expenses/${id}`, d),
  deleteExpense: (id) => payoutApi.delete(`/api/payout/v2/expenses/${id}`),
  // 付款
  createPayment: (eid, d) => payoutApi.post(`/api/payout/v2/expenses/${eid}/payments`, d),
  updatePayment: (id, d) => payoutApi.put(`/api/payout/v2/payments/${id}`, d),
  deletePayment: (id) => payoutApi.delete(`/api/payout/v2/payments/${id}`),
  // 退款
  refunds: (params) => payoutApi.get('/api/payout/v2/refunds', { params }),
  createRefund: (d) => payoutApi.post('/api/payout/v2/refunds', d),
  updateRefund: (id, d) => payoutApi.put(`/api/payout/v2/refunds/${id}`, d),
  deleteRefund: (id) => payoutApi.delete(`/api/payout/v2/refunds/${id}`),
  // 图片（上传 owner 模式；访问/删除走 v2.7 路由）
  uploadImage: (ownerType, ownerId, fd) =>
    payoutApi.post(`/api/payout/v2/images?owner_type=${ownerType}&owner_id=${ownerId}`, fd),
  deleteImage: (id) => payoutApi.delete(`/api/payout/images/${id}`),
  // 汇总
  dashboard: () => payoutApi.get('/api/payout/v2/dashboard'),
  stats: () => payoutApi.get('/api/payout/v2/stats'),
  exportUrl: () => `${baseUrl}/api/payout/v2/export`,
}

/**
 * 总预算读写（写入走 v2.6 既有路由 /api/payout/settings/budget；读取从 dashboard 聚合接口取）
 */
export const usePayoutBudget = {
  async get() {
    const d = await payoutV2.dashboard()
    return d?.budget_total ?? 650000
  },
  set(v) { return payoutApi.put('/api/payout/settings/budget', { budget_total: Number(v) }) },
}

