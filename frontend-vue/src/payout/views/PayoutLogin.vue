<template>
  <div class="p-login-page">
    <div class="p-login-card">
      <div class="p-title">
        <h2>💰 装修支出台账</h2>
        <p>{{ isInit ? '创建台账账号（首个）' : '台账登录' }}</p>
      </div>

      <el-form :model="form" label-position="top" @submit.prevent="handleSubmit">
        <el-form-item v-if="isInit" label="昵称（可选）">
          <el-input v-model="form.displayName" placeholder="如：陆老师" maxlength="100" />
        </el-form-item>
        <el-form-item label="用户名">
          <el-input v-model="form.username" maxlength="50" :disabled="loading" @keyup.enter="handleSubmit" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password maxlength="128"
                    :disabled="loading" @keyup.enter="handleSubmit" />
        </el-form-item>
        <el-button type="primary" class="p-btn" :loading="loading" @click="handleSubmit">
          {{ isInit ? '创建并登录' : '登 录' }}
        </el-button>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import payoutApi from '@/payout/api'
import { usePayoutStore } from '@/payout/payoutStore'

const router = useRouter()
const store = usePayoutStore()

const loading = ref(false)
const isInit = ref(false)
const form = reactive({ username: '', password: '', displayName: '' })

onMounted(async () => {
  try {
    const s = await store.checkSession()
    if (s.loggedIn) {
      router.replace('/payout')
      return
    }
    isInit.value = !s.hasUser
  } catch { /* 停留本页 */ }
})

async function handleSubmit() {
  if (!form.username.trim() || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    if (isInit.value) {
      await payoutApi.post('/api/payout/auth/init', {
        username: form.username.trim(),
        password: form.password,
        display_name: form.displayName.trim() || null,
      })
    }
    await store.login(form.username.trim(), form.password)
    ElMessage.success('登录成功')
    router.replace('/payout')
  } catch { /* 拦截器已提示 */ } finally {
    loading.value = false
  }
}
</script>

<style scoped>
/* 深色金融风 · 与台账主页一致（移动优先） */
.p-login-page {
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: #0f172a;
}

.p-login-card {
  width: 100%;
  max-width: 360px;
  padding: 36px 28px 28px;
  background: #1e293b;
  border: 1px solid rgba(148, 163, 184, 0.14);
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
}

.p-title { text-align: center; margin-bottom: 24px; }
.p-title h2 { margin: 0 0 6px; font-size: 21px; color: #f8fafc; }
.p-title p { margin: 0; font-size: 13px; color: #94a3b8; }

.p-btn { width: 100%; margin-top: 6px; }
</style>

<style>
/* 台账登录页的 el-input 暗色适配（组件挂载在页面内但非 scoped 元素） */
.p-login-card .el-input__wrapper { background: #0f172a; box-shadow: 0 0 0 1px rgba(148, 163, 184, 0.2) inset; }
.p-login-card .el-input__inner { color: #e2e8f0; }
.p-login-card .el-input__inner::placeholder { color: #64748b; }
.p-login-card .el-form-item__label { color: #cbd5e1; }
.p-login-card .el-button--primary { background: #3b82f6; border-color: #3b82f6; }
</style>
