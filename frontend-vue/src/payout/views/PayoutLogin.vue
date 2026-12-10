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
.p-login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #2c3e50;
}

.p-login-card {
  width: 360px;
  padding: 36px 32px 28px;
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.25);
}

.p-title { text-align: center; margin-bottom: 24px; }
.p-title h2 { margin: 0 0 6px; font-size: 21px; color: #2c3e50; }
.p-title p { margin: 0; font-size: 13px; color: #909399; }

.p-btn { width: 100%; margin-top: 6px; }
</style>
