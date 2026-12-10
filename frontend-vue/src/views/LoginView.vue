<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-title">
        <h2>新房装修数字管家</h2>
        <p>{{ isInit ? '创建第一个账号' : '登录后开始记账' }}</p>
      </div>

      <el-form :model="form" label-position="top" @submit.prevent="handleSubmit">
        <el-form-item v-if="isInit" label="昵称（可选）">
          <el-input v-model="form.displayName" placeholder="如：陆老师" maxlength="100" />
        </el-form-item>
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="登录用户名" maxlength="50"
                    :disabled="loading" @keyup.enter="handleSubmit" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password
                    :placeholder="isInit ? '至少 6 位' : '密码'" maxlength="128"
                    :disabled="loading" @keyup.enter="handleSubmit" />
        </el-form-item>

        <el-button type="primary" class="login-btn" :loading="loading" @click="handleSubmit">
          {{ isInit ? '创建账号并登录' : '登 录' }}
        </el-button>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import request from '@/api/request'

const router = useRouter()
const auth = useAuthStore()

const loading = ref(false)
const isInit = ref(false) // 系统无账号时进入初始化模式
const form = reactive({ username: '', password: '', displayName: '' })

onMounted(async () => {
  // 已登录则直接进首页
  try {
    const s = await auth.checkSession()
    if (s.loggedIn) {
      router.replace('/home')
      return
    }
    isInit.value = !s.hasUser
  } catch {
    /* 后端不可用也允许停留在本页 */
  }
})

async function handleSubmit() {
  if (!form.username.trim() || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    if (isInit.value) {
      // 首账号初始化
      await request.post('/api/auth/init', {
        username: form.username.trim(),
        password: form.password,
        display_name: form.displayName.trim() || null,
      })
    }
    await auth.login(form.username.trim(), form.password)
    ElMessage.success(isInit.value ? `欢迎，${form.username}` : '登录成功')
    router.replace('/home')
  } catch (e) {
    /* 错误提示已由拦截器统一弹出 */
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
}

.login-card {
  width: 380px;
  padding: 40px 36px 32px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.08);
}

.login-title {
  text-align: center;
  margin-bottom: 28px;
}

.login-title h2 {
  margin: 0 0 8px;
  font-size: 22px;
  color: #303133;
}

.login-title p {
  margin: 0;
  font-size: 13px;
  color: #909399;
}

.login-btn {
  width: 100%;
  margin-top: 8px;
}
</style>
