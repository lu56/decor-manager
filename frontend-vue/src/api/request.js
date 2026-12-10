import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import router from '@/router'

const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '',
  timeout: 30000,
  withCredentials: true, // V2.5.0：Cookie JWT 会话认证
})

// 请求拦截：登录态时附加 X-API-Key（双轨兜底，脚本/浏览器共用）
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
      // V2.5.0：跳转登录页（login/init 自身除外，避免循环）
      if (!router.currentRoute.value.path.startsWith('/login')) {
        ElMessage.error('请先登录')
        router.push('/login')
      }
      return Promise.reject(error)
    }
    ElMessage.error('网络连接失败，请检查网络')
    return Promise.reject(error)
  },
)

export default request
