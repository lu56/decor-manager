<template>
  <nav class="breadcrumb-nav">
    <template v-for="(item, index) in items" :key="index">
      <span v-if="index > 0" class="sep">/</span>
      <el-link v-if="item.to" :href="item.to" underline="never" type="default">
        {{ item.label }}
      </el-link>
      <span v-else class="current">{{ item.label }}</span>
    </template>
  </nav>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

// 根据路由自动生成面包屑
const items = computed(() => {
  const crumbs = [{ label: '首页', to: '/home' }]
  
  const title = route.meta?.title
  if (!title || route.name === 'Home') return crumbs

  // 项目详情
  if (route.name === 'ProjectDetail') {
    crumbs.push({ label: '项目详情' })
    return crumbs
  }

  // 装修总结（档案子页面）
  if (route.name === 'ArchiveReport') {
    crumbs.push({ label: '装修档案', to: '/archive' })
    crumbs.push({ label: '装修总结' })
    return crumbs
  }

  // 其他页面
  crumbs.push({ label: title })
  return crumbs
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.breadcrumb-nav {
  max-width: $max-width;
  margin: 0 auto;
  padding: $spacing-3 $spacing-6 0;
  font-size: $font-size-sm;
  display: flex;
  align-items: center;
  gap: $spacing-1;

  .sep { color: $color-border; }
  .current { color: $color-text-secondary; }
  .el-link { font-size: $font-size-sm; }

  @include respond-to(mobile) {
    padding: $spacing-2 $spacing-3 0;
  }
}
</style>
