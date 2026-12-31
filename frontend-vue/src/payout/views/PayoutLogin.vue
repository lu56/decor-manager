<template>
  <div class="payout-app po-login-wrap">
    <div class="po-login-card">
      <div class="po-login-brand">
        <svg viewBox="0 0 24 24" width="40" height="40" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-8 9 8"/><path d="M5 9.5V21h14V9.5"/><path d="M9.5 21v-6h5v6"/></svg>
        <h1>家庭装修费用台账</h1>
        <p>{{ isInit ? '首次使用 · 创建台账账号' : '奶油中古风 · 装修季费用管家' }}</p>
      </div>
      <form @submit.prevent="submit">
        <label v-if="isInit" class="po-field">
          <span class="po-label">显示名（可选，展示在界面右上角）</span>
          <input v-model.trim="displayName" class="po-input" maxlength="100" placeholder="例：陆老师">
        </label>
        <label class="po-field">
          <span class="po-label">账号</span>
          <input v-model.trim="username" class="po-input" autocomplete="username" :disabled="loading" placeholder="台账账号">
        </label>
        <label class="po-field">
          <span class="po-label">密码</span>
          <input v-model="password" type="password" class="po-input" autocomplete="current-password" :disabled="loading" placeholder="密码">
        </label>
        <p v-if="hint" class="po-login-hint">{{ hint }}</p>
        <button class="po-btn po-login-btn" type="submit" :disabled="loading">
          {{ loading ? '请稍候…' : (isInit ? '创建并进入' : '进入台账') }}
        </button>
        <p v-if="!isInit" class="po-login-tip">忘记密码？在 NAS 上执行<br><code>docker exec decor-assistant python reset_password.py list</code></p>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import payoutApi from '@/payout/api'
import { usePayoutStore } from '@/payout/payoutStore'

const router = useRouter()
const store = usePayoutStore()

const username = ref('')
const password = ref('')
const displayName = ref('')
const loading = ref(false)
const isInit = ref(false)
const hint = ref('')

onMounted(async () => {
  try {
    const s = await store.checkSession()
    if (s.loggedIn) { router.replace('/payout'); return }
    isInit.value = !s.hasUser
  } catch { /* 停留本页 */ }
})

async function submit() {
  const u = username.value.trim(), p = password.value
  if (!u || !p) { hint.value = '请输入账号和密码'; return }
  if (isInit.value && p.length < 6) { hint.value = '初始密码至少 6 位'; return }
  loading.value = true
  hint.value = ''
  try {
    if (isInit.value) {
      await payoutApi.post('/api/payout/auth/init', {
        username: u, password: p, display_name: displayName.value || null,
      })
    }
    await store.login(u, p)
    router.replace('/payout')
  } catch (e) {
    hint.value = e?.response?.data?.msg || e?.message || '登录失败'
  } finally { loading.value = false }
}
</script>

<style scoped>
.po-login-wrap {
  min-height: 100vh; min-height: 100dvh;
  display: flex; align-items: center; justify-content: center;
  padding: 24px 16px;
  background:
    radial-gradient(circle at 15% 20%, rgba(216, 197, 172, .25), transparent 55%),
    radial-gradient(circle at 85% 80%, rgba(185, 120, 92, .12), transparent 50%),
    var(--po-bg);
}
.po-login-card {
  width: 100%; max-width: 380px; padding: 34px 30px 26px;
  background: var(--po-card); border-radius: 22px;
  box-shadow: 0 10px 40px rgba(122, 103, 81, .16);
  border: 1px solid rgba(232, 223, 209, .9);
}
.po-login-brand { text-align: center; margin-bottom: 26px;
  svg { color: var(--po-accent); }
  h1 { font-size: 20px; margin: 10px 0 4px; letter-spacing: .5px; color: var(--po-text); }
  p { margin: 0; font-size: 12px; color: var(--po-text-sub); } }
.po-login-hint { color: var(--po-red); font-size: 12.5px; margin: 0 0 10px; }
.po-login-btn { width: 100%; justify-content: center; padding: 12px; font-size: 15px; margin-top: 4px; }
.po-login-tip { margin: 16px 0 0; font-size: 11.5px; color: var(--po-text-sub); text-align: center; line-height: 17px;
  code { background: rgba(216,197,172,.25); padding: 1px 5px; border-radius: 6px; font-size: 10.5px; user-select: all; } }
</style>
