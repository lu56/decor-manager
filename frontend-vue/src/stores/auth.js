import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

// 默认 API Key（构建时可用 VITE_API_KEY 覆盖）
// 注意：此值与后端 .env / compose 中的 API_KEY 必须完全一致
const DEFAULT_API_KEY = import.meta.env.VITE_API_KEY || 'Decor2026a7F3kQ9mZ2pL5wR8tY4nB6'
const STORAGE_KEY = 'decor_api_key_v2'

export const useAuthStore = defineStore('auth', () => {
  // 从 localStorage 读取 API Key（v2 key，避免旧缓存干扰）
  const apiKey = ref(localStorage.getItem(STORAGE_KEY) || DEFAULT_API_KEY)

  const isAuthenticated = computed(() => !!apiKey.value)

  function setApiKey(key) {
    apiKey.value = key
    localStorage.setItem(STORAGE_KEY, key)
  }

  function logout() {
    apiKey.value = ''
    localStorage.removeItem(STORAGE_KEY)
  }

  return { apiKey, isAuthenticated, setApiKey, logout }
})
