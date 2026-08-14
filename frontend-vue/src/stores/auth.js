import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useAuthStore = defineStore('auth', () => {
  // 从 localStorage 读取 API Key（兼容旧前端 key 名 decor_api_key）
  const apiKey = ref(localStorage.getItem('decor_api_key') || '<你的生产API密钥>')

  const isAuthenticated = computed(() => !!apiKey.value)

  function setApiKey(key) {
    apiKey.value = key
    localStorage.setItem('decor_api_key', key)
  }

  function logout() {
    apiKey.value = ''
    localStorage.removeItem('decor_api_key')
  }

  return { apiKey, isAuthenticated, setApiKey, logout }
})
