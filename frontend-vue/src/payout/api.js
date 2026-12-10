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
