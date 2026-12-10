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

          <!-- 当前项目标识 -->
          <div
            v-if="projectStore.currentProjectId && displayProjectName"
            class="current-project"
            @click="goToProjectDetail"
          >
            <el-icon :size="14"><HomeFilled /></el-icon>
            <span class="project-name">{{ displayProjectName }}</span>
          </div>
        </div>
        <div class="header-right">
          <!-- 知识搜索入口 -->
          <el-tooltip content="知识搜索" placement="bottom" :show-after="300">
            <el-button text class="search-btn" :class="{ active: isKnowledgeActive }" @click="goToKnowledge">
              <el-icon :size="18"><Document /></el-icon>
            </el-button>
          </el-tooltip>

          <!-- 全局搜索入口 -->
          <el-tooltip content="全局搜索" placement="bottom" :show-after="300">
            <el-button text class="search-btn" :class="{ active: isGlobalSearchActive }" @click="goToGlobalSearch">
              <el-icon :size="18"><Search /></el-icon>
            </el-button>
          </el-tooltip>

          <span class="version-badge">v{{ appVersion }} <span class="git-hash">{{ gitHash }}</span></span>

          <!-- V2.5.0 当前登录用户 -->
          <el-tooltip :content="'当前登录：' + (authStore.displayName || '未登录')" placement="bottom" :show-after="300">
            <span class="user-badge">
              <el-icon :size="14"><User /></el-icon>
              {{ authStore.displayName || '未登录' }}
            </span>
          </el-tooltip>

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
import { useProjectStore } from '@/stores/project'
import { projectApi } from '@/api/project'
import AppSidebar from '@/components/AppSidebar.vue'
import AppBreadcrumb from '@/components/AppBreadcrumb.vue'

const MOBILE_BP = 768

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const projectStore = useProjectStore()
const isCollapsed = ref(false)

// 版本号和 Git 号（构建时注入）
const appVersion = __APP_VERSION__
const gitHash = __GIT_HASH__

// ── 当前项目名称 ──
const projectNameLoading = ref(false)

// 展示用项目名：优先从 store.currentProject.name 读取
const displayProjectName = computed(() => projectStore.currentProject?.name || '')

// 搜索按钮高亮
const isKnowledgeActive = computed(() => route.path.startsWith('/knowledge'))
const isGlobalSearchActive = computed(() => route.path.startsWith('/global-search'))

/**
 * 补全项目信息：当 currentProjectId 存在但 currentProject 缺 name 时，
 * 调用 projectApi.get(id) 获取详情并更新 store。
 * 用 loading flag 防并发；失败静默不阻塞页面。
 */
async function ensureProjectName(id) {
  if (!id) return
  if (projectStore.currentProject?.name) return  // 已有 name
  if (projectNameLoading.value) return            // 防并发
  projectNameLoading.value = true
  try {
    const data = await projectApi.get(id)
    if (data && data.name && projectStore.currentProjectId === id) {
      projectStore.setCurrentProject(data)
    }
  } catch {
    // 静默失败，不影响页面正常使用
  } finally {
    projectNameLoading.value = false
  }
}

// 监听 currentProjectId：处理浏览器刷新 / 直接 URL 访问场景
// 此场景下 currentProject=null 但 currentProjectId 从 localStorage 恢复有值
watch(
  () => projectStore.currentProjectId,
  (id) => { if (id && !projectStore.currentProject?.name) ensureProjectName(id) },
  { immediate: true },
)

// 监听 currentProject 对象：处理 HomeView onMounted 用 { id } 覆盖完整数据的场景
// 此时 currentProjectId 不变但 currentProject 被 replaces，需要重新补全
watch(
  () => projectStore.currentProject,
  (proj) => {
    const id = proj?.id
    if (id && !proj.name) ensureProjectName(id)
  },
  { immediate: true, deep: false },
)

// 跳转项目详情页
function goToProjectDetail() {
  const pid = projectStore.currentProjectId
  if (pid) {
    router.push(`/project/${pid}`)
  }
}

// 跳转知识搜索
function goToKnowledge() {
  router.push('/knowledge')
}

// 跳转全局搜索
function goToGlobalSearch() {
  router.push('/global-search')
}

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
  // V2.5.0：调后端清除 Cookie 后回登录页
  authStore.doLogout()
  router.push('/login')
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

  .header-left {
    display: flex;
    align-items: center;
    gap: $spacing-2;
  }

  .current-project {
    display: flex;
    align-items: center;
    gap: $spacing-1;
    cursor: pointer;
    padding: 2px $spacing-2;
    border-radius: $radius-sm;
    background: $color-primary-light;
    color: $color-primary;
    transition: background 0.2s, color 0.2s;

    .project-name {
      font-size: $font-size-sm;
      font-weight: 500;
      max-width: 200px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    &:hover {
      background: $color-primary;
      color: #fff;
    }
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: $spacing-2;

    .search-btn {
      padding: 6px;
      color: $color-text-secondary;

      &:hover {
        color: $color-primary;
      }

      &.active {
        color: $color-primary;
      }
    }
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

  // V2.5.0 当前登录用户标识
  .user-badge {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: $font-size-xs;
    color: $color-text-secondary;
    padding: 2px 8px;
    border-radius: $radius-sm;
    background: $color-bg-secondary;
  }

  @include respond-to(mobile) {
    .header-left .el-button { padding: 4px; }

    .current-project {
      .project-name {
        max-width: 80px;
      }
    }

    .header-right {
      gap: 2px;
    }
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
