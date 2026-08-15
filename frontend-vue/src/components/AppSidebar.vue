<template>
  <div class="sidebar" :class="{ collapsed }">
    <!-- Logo -->
    <div class="sidebar-logo">
      <span v-if="!collapsed" class="logo-text">装修管家</span>
      <span v-else class="logo-icon">🏠</span>
    </div>

    <!-- 导航菜单 -->
    <el-menu
      :default-active="activeMenu"
      :default-openeds="defaultOpeneds"
      :collapse="collapsed"
      :collapse-transition="false"
      background-color="#304156"
      text-color="#bfcbd9"
      active-text-color="#409eff"
      @select="handleSelect"
    >
      <!-- 1. 首页 -->
      <el-menu-item index="/home">
        <el-icon><House /></el-icon>
        <template #title>首页</template>
      </el-menu-item>

      <!-- 2. 装修过程 -->
      <el-menu-item index="/plan">
        <el-icon><Calendar /></el-icon>
        <template #title>装修过程</template>
      </el-menu-item>

      <!-- 3. 装修账本 -->
      <el-menu-item index="/expense">
        <el-icon><Money /></el-icon>
        <template #title>装修账本</template>
      </el-menu-item>

      <!-- 4. 装修记录（组合入口） -->
      <el-sub-menu index="record">
        <template #title>
          <el-icon><Picture /></el-icon>
          <span>装修记录</span>
        </template>
        <el-menu-item index="/gallery">
          <el-icon><PictureFilled /></el-icon>
          <template #title>图片档案</template>
        </el-menu-item>
        <el-menu-item index="/event">
          <el-icon><Clock /></el-icon>
          <template #title>事件记录</template>
        </el-menu-item>
        <el-menu-item index="/material">
          <el-icon><Box /></el-icon>
          <template #title>材料档案</template>
        </el-menu-item>
      </el-sub-menu>

      <!-- 5. 问题跟踪 -->
      <el-menu-item index="/issue">
        <el-icon><Warning /></el-icon>
        <template #title>问题跟踪</template>
      </el-menu-item>

      <!-- 6. 知识搜索 -->
      <el-menu-item index="/knowledge">
        <el-icon><Search /></el-icon>
        <template #title>知识搜索</template>
      </el-menu-item>

      <!-- 6.5 全局搜索 -->
      <el-menu-item index="/global-search">
        <el-icon><ZoomIn /></el-icon>
        <template #title>全局搜索</template>
      </el-menu-item>

      <!-- 7. 全局搜索 -->
      <el-menu-item index="/global-search">
        <el-icon><Search /></el-icon>
        <template #title>全局搜索</template>
      </el-menu-item>

      <!-- 8. 装修档案（组合入口） -->
      <el-sub-menu index="archive-group">
        <template #title>
          <el-icon><Folder /></el-icon>
          <span>装修档案</span>
        </template>
        <el-menu-item index="/archive">
          <el-icon><FolderOpened /></el-icon>
          <template #title>装修档案</template>
        </el-menu-item>
        <el-menu-item index="/archive/report">
          <el-icon><Document /></el-icon>
          <template #title>装修总结</template>
        </el-menu-item>
      </el-sub-menu>
    </el-menu>

    <!-- 折叠按钮 -->
    <div class="sidebar-footer" @click="$emit('toggle')">
      <el-icon :size="16"><Fold v-if="!collapsed" /><Expand v-else /></el-icon>
      <span v-if="!collapsed" class="footer-text">收起菜单</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/project'

defineProps({
  collapsed: { type: Boolean, default: false },
})
defineEmits(['toggle'])

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

// 子菜单默认展开（折叠模式下不生效，el-menu 自动处理）
const defaultOpeneds = ['record', 'archive-group']

// 需要携带项目 ID 的路由
const PROJECT_ROUTES = ['/plan', '/expense', '/gallery', '/event', '/material', '/issue', '/archive', '/archive/report']

const activeMenu = computed(() => {
  const path = route.path

  // 项目详情页高亮首页
  if (path.startsWith('/project/') && !path.startsWith('/project/create')) return '/home'
  if (path.startsWith('/project/create')) return '/home'

  // 装修记录子菜单路由 → 高亮对应子项
  if (path.startsWith('/gallery')) return '/gallery'
  if (path.startsWith('/event')) return '/event'
  if (path.startsWith('/material')) return '/material'

  // 装修档案子菜单路由 → 高亮对应子项
  if (path.startsWith('/archive/report')) return '/archive/report'
  if (path.startsWith('/archive')) return '/archive'

  // 知识搜索/详情路由 → 高亮知识搜索
  if (path.startsWith('/knowledge')) return '/knowledge'

  // 全局搜索路由
  if (path.startsWith('/global-search')) return '/global-search'

  // 其他路由直接返回
  return path
})

// 点击菜单项时手动导航，注入项目 ID
function handleSelect(index) {
  if (index === '/home' || index === '/about' || index === '/knowledge' || index === '/global-search') {
    router.push(index)
    return
  }

  // /plan 特殊处理：需要 stage_id + project_id，侧边栏无法提供 stage_id
  // 有项目 ID 时跳到项目详情页让用户选阶段，无项目 ID 时跳首页
  if (index === '/plan') {
    const pid = projectStore.currentProjectId
    if (pid) {
      router.push(`/project/${pid}`)
    } else {
      router.push('/home')
    }
    return
  }

  // 需要项目 ID 的路由：从 store 读取，拼到 query
  if (PROJECT_ROUTES.includes(index)) {
    const pid = projectStore.currentProjectId
    if (pid) {
      router.push({ path: index, query: { project_id: pid } })
    } else {
      router.push(index)
    }
    return
  }

  router.push(index)
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.sidebar {
  width: $sidebar-width;
  height: 100vh;
  background: $color-sidebar-bg;
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
  position: sticky;
  top: 0;

  &.collapsed { width: $sidebar-width-collapsed; }

  .sidebar-logo {
    height: $nav-height;
    display: flex;
    align-items: center;
    justify-content: center;
    border-bottom: 1px solid rgba(255,255,255,0.1);
    flex-shrink: 0;

    .logo-text {
      font-size: $font-size-lg;
      font-weight: 700;
      color: #fff;
      letter-spacing: 1px;
    }
    .logo-icon { font-size: $font-size-xl; }
  }

  :deep(.el-menu) {
    border-right: none;
    flex: 1;
    overflow-y: auto;
  }

  .sidebar-footer {
    padding: $spacing-3 $spacing-4;
    display: flex;
    align-items: center;
    gap: $spacing-2;
    color: $color-sidebar-text;
    cursor: pointer;
    border-top: 1px solid rgba(255,255,255,0.1);
    flex-shrink: 0;

    &:hover { color: #fff; }
    .footer-text { font-size: $font-size-sm; }
  }

  @include respond-to(mobile) {
    position: fixed;
    top: 0;
    left: 0;
    z-index: 2000;
    width: $sidebar-width;
    transform: translateX(0);
    transition: transform 0.3s ease;

    &.collapsed {
      width: $sidebar-width;
      transform: translateX(-100%);
    }

    .sidebar-footer { display: none; }
  }
}
</style>
