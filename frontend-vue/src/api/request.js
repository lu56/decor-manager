import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '',
  timeout: 30000,
})

// 请求拦截：自动加 X-API-Key
request.interceptors.request.use(
  (config) => {
    const auth = useAuthStore()
    if (auth.apiKey) {
      config.headers['X-API-Key'] = auth.apiKey
    }
    return config
  },
  (error) => Promise.reject(error),
)

// 响应拦截：统一解包 { code, msg, data }
request.interceptors.response.use(
  (response) => {
    const { code, msg, data } = response.data
    if (code === 0) return data
    ElMessage.error(msg || '操作失败')
    return Promise.reject(new Error(msg || '操作失败'))
  },
  (error) => {
    if (error.response?.status === 401) {
      const auth = useAuthStore()
      auth.logout()
      ElMessage.error('API Key 无效，请重新登录')
      return Promise.reject(error)
    }
    ElMessage.error('网络连接失败，请检查网络')
    return Promise.reject(error)
  },
)

export default request
