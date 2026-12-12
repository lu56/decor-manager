import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import request from '@/api/request'

// 默认 API Key（构建时可用 VITE_API_KEY 覆盖）
// 注意：此值与后端 .env / compose 中的 API_KEY 必须完全一致
const DEFAULT_API_KEY = import.meta.env.VITE_API_KEY || 'Decor2026a7F3kQ9mZ2pL5wR8tY4nB6'
const STORAGE_KEY = 'decor_api_key_v2'

export const useAuthStore = defineStore('auth', () => {
  const apiKey = ref(localStorage.getItem(STORAGE_KEY) || DEFAULT_API_KEY)
  // V2.5.0：登录会话用户
  const user = ref(null) // { id, username, display_name } | null
  const loginChecked = ref(false) // 是否已向后端确认过登录态

  const isAuthenticated = computed(() => !!user.value)
  // 顶栏展示名：优先 display_name（V2.8.0），无则回退 username
  const displayName = computed(() => user.value?.display_name || user.value?.username || '')

  function setApiKey(key) {
    apiKey.value = key
    localStorage.setItem(STORAGE_KEY, key)
  }

  function setUser(u) {
    user.value = u
  }

  function logout() {
    user.value = null
    loginChecked.value = false
    localStorage.removeItem(STORAGE_KEY)
  }

  /** 登录：成功返回 true（JWT 已写入 httpOnly Cookie，由浏览器自动携带） */
  async function login(username, password) {
    const data = await request.post('/api/auth/login', { username, password })
    setUser(data)
    loginChecked.value = true
    return true
  }

  /** 查询当前会话；返回 { logged_in, has_user } */
  async function checkSession() {
    const data = await request.get('/api/auth/me')
    loginChecked.value = true
    if (data?.logged_in) {
      setUser({ id: data.id, username: data.username, display_name: data.display_name })
      return { loggedIn: true, hasUser: true }
    }
    setUser(null)
    return { loggedIn: false, hasUser: !!data?.has_user }
  }

  /** 退出登录 */
  async function doLogout() {
    try {
      await request.post('/api/auth/logout')
    } catch {
      /* 网络异常也继续本地清理 */
    }
    logout()
  }

  return {
    apiKey, isAuthenticated, displayName,
    user, loginChecked,
    setApiKey, setUser, logout, login, checkSession, doLogout,
  }
})
