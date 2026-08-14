<template>
  <div class="app-wrapper">
    <!-- 移动端遮罩 -->
    <div
      v-if="isMobileSidebarOpen"
      class="sidebar-overlay"
      @click="isCollapsed = true"
    />

    <!-- 侧边栏 -->
    <div class="sidebar-container">
      <AppSidebar :collapsed="isCollapsed" @toggle="isCollapsed = !isCollapsed" />
    </div>

    <!-- 主区域 -->
    <div class="main-container">
      <!-- 顶栏 -->
      <div class="app-header">
        <div class="header-left">
          <el-button text @click="isCollapsed = !isCollapsed">
            <el-icon :size="20"><Fold v-if="!isCollapsed" /><Expand v-else /></el-icon>
          </el-button>
        </div>
        <div class="header-right">
          <span class="version-badge">v{{ appVersion }} <span class="git-hash">{{ gitHash }}</span></span>
          <el-button text @click="handleLogout">
            <el-icon><SwitchButton /></el-icon>
            退出
          </el-button>
        </div>
      </div>

      <!-- 面包屑 -->
      <AppBreadcrumb />

      <!-- 内容区 -->
      <div class="app-content">
        <router-view />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import AppSidebar from '@/components/AppSidebar.vue'
import AppBreadcrumb from '@/components/AppBreadcrumb.vue'

const MOBILE_BP = 768

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const isCollapsed = ref(false)

// 版本号和 Git 号（构建时注入）
const appVersion = __APP_VERSION__
const gitHash = __GIT_HASH__

// 移动端遮罩：仅在移动端 + 侧边栏展开时显示
const isMobileSidebarOpen = computed(() =>
  !isCollapsed.value && typeof window !== 'undefined' && window.innerWidth <= MOBILE_BP,
)

// 移动端自动收起侧边栏
function checkViewport() {
  isCollapsed.value = window.innerWidth <= MOBILE_BP
}

onMounted(() => {
  checkViewport()
  window.addEventListener('resize', checkViewport)
})

onUnmounted(() => {
  window.removeEventListener('resize', checkViewport)
})

// 路由切换时移动端自动收起侧边栏
watch(() => route.path, () => {
  if (typeof window !== 'undefined' && window.innerWidth <= MOBILE_BP) {
    isCollapsed.value = true
  }
})

function handleLogout() {
  authStore.logout()
  router.push('/home')
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.app-header {
  height: $nav-height;
  background: $color-card;
  border-bottom: 1px solid $color-border;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 $spacing-4;
  flex-shrink: 0;

  .header-right {
    display: flex;
    align-items: center;
    gap: $spacing-3;
  }

  .version-badge {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    padding: 2px 8px;
    border-radius: $radius-sm;
    background: $color-bg-secondary;

    .git-hash {
      color: $color-text-secondary;
      opacity: 0.6;
      font-family: monospace;
    }
  }

  @include respond-to(mobile) {
    .header-left .el-button { padding: 4px; }
  }
}

.app-content {
  flex: 1;
  overflow-y: auto;
}

.sidebar-overlay {
  display: none;
}

@include respond-to(mobile) {
  .sidebar-overlay {
    display: block;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(0, 0, 0, 0.4);
    z-index: 1999;
  }
}
</style>
