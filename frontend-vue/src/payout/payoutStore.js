/**
 * payout/payoutStore.js - 台账独立登录态（pinia，独立命名空间）
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import payoutApi from './api'

export const usePayoutStore = defineStore('payout-auth', () => {
  const user = ref(null)
  const checked = ref(false)

  const isAuthed = computed(() => !!user.value)
  const username = computed(() => user.value?.username || '')
  // 顶栏展示名：优先 display_name（V2.8.0），无则回退 username
  const displayName = computed(() => user.value?.display_name || user.value?.username || '')

  async function checkSession() {
    const data = await payoutApi.get('/api/payout/auth/me')
    checked.value = true
    user.value = data?.logged_in
      ? { id: data.id, username: data.username, display_name: data.display_name }
      : null
    return { loggedIn: !!data?.logged_in, hasUser: !!data?.has_user }
  }

  async function login(u, p) {
    const data = await payoutApi.post('/api/payout/auth/login', { username: u, password: p })
    user.value = data
    checked.value = true
    return true
  }

  async function logout() {
    try {
      await payoutApi.post('/api/payout/auth/logout')
    } catch { /* 网络异常也继续 */ }
    user.value = null
    checked.value = false
  }

  return { user, checked, isAuthed, username, displayName, checkSession, login, logout }
})
