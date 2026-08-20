<template>
  <div class="global-search-page">
    <!-- 面包屑 -->
    <el-breadcrumb separator="/" class="page-breadcrumb">
      <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
      <el-breadcrumb-item>全局搜索</el-breadcrumb-item>
    </el-breadcrumb>

    <!-- 搜索区域 -->
    <el-card shadow="never" class="search-card">
      <div class="search-row">
        <el-input
          v-model="query"
          placeholder="搜索装修记录（事件、图片、材料、费用、问题）"
          size="large"
          clearable
          @keyup.enter="doSearch"
        >
          <template #append>
            <el-button @click="doSearch">搜索</el-button>
          </template>
        </el-input>
      </div>
      <div class="filter-row">
        <el-radio-group v-model="filterType" size="small" @change="doSearch">
          <el-radio-button label="all">全部</el-radio-button>
          <el-radio-button label="event">事件</el-radio-button>
          <el-radio-button label="image">图片</el-radio-button>
          <el-radio-button label="material">材料</el-radio-button>
          <el-radio-button label="expense">费用</el-radio-button>
          <el-radio-button label="issue">问题</el-radio-button>
        </el-radio-group>
      </div>
    </el-card>

    <!-- 结果区域 -->
    <el-card shadow="never" class="result-card">
      <template #header>
        <div class="card-header-flex">
          <span class="card-title">搜索结果</span>
          <span v-if="total > 0" class="header-count">共 {{ total }} 条</span>
        </div>
      </template>

      <!-- 加载中 -->
      <div v-if="loading" class="loading-wrapper">
        <el-skeleton :rows="6" animated />
      </div>

      <!-- 无结果 -->
      <EmptyState
        v-else-if="total === 0"
        mode="empty"
        icon="🔍"
        title="暂无搜索结果"
        description="输入关键词搜索装修记录"
      />

      <!-- 结果列表 -->
      <template v-else>
        <div v-for="typeGroup in groupedResults" :key="typeGroup.type" class="type-group">
          <div class="type-header">
            <el-icon><component :is="typeIcon(typeGroup.type)" /></el-icon>
            <span class="type-name">{{ typeLabel(typeGroup.type) }}</span>
            <el-tag size="small" round>{{ typeGroup.items.length }}</el-tag>
          </div>
          <div class="result-list">
            <div
              v-for="item in typeGroup.items"
              :key="item.id"
              class="result-item"
              @click="goToItem(typeGroup.type, item)"
            >
              <div class="item-main">
                <span class="item-title">{{ item.title }}</span>
                <span v-if="item.description" class="item-desc">{{ item.description }}</span>
              </div>
              <div class="item-meta">
                <span v-if="item.project_name" class="meta-project">{{ item.project_name }}</span>
                <span v-if="item.time" class="meta-time">{{ formatDate(item.time) }}</span>
                <el-tag v-if="item.status" :type="statusTagType(item.status)" size="small" effect="plain">{{ item.status }}</el-tag>
                <el-tag v-if="item.category" size="small" effect="plain">{{ item.category }}</el-tag>
                <span v-if="item.amount !== undefined" class="meta-amount">{{ formatMoney(item.budget_amount ?? item.amount) }}</span>
              </div>
            </div>
          </div>
        </div>
      </template>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { searchApi } from '@/api/search'
import { formatDate, formatMoney } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'

const router = useRouter()

const query = ref('')
const filterType = ref('all')
const loading = ref(false)
const results = ref({})
const total = ref(0)

const TYPE_LABELS = {
  event: '事件',
  image: '图片',
  material: '材料',
  expense: '费用',
  issue: '问题',
}

const TYPE_ICONS = {
  event: 'Clock',
  image: 'Picture',
  material: 'Box',
  expense: 'Money',
  issue: 'Warning',
}

function typeLabel(type) {
  return TYPE_LABELS[type] || type
}

function typeIcon(type) {
  return TYPE_ICONS[type] || 'Document'
}

function statusTagType(status) {
  const map = {
    closed: 'success',
    resolved: 'success',
    pending: 'warning',
    in_rework: 'danger',
    pending_review: 'info',
  }
  return map[status] || ''
}

// 按类型分组的结果（保持类型顺序）
const groupedResults = ref([])

function buildGrouped(raw) {
  const order = ['event', 'image', 'material', 'expense', 'issue']
  const groups = []
  for (const t of order) {
    if (raw[t] && raw[t].length > 0) {
      groups.push({ type: t, items: raw[t] })
    }
  }
  return groups
}

async function doSearch() {
  if (!query.value.trim()) {
    results.value = {}
    total.value = 0
    groupedResults.value = []
    return
  }
  loading.value = true
  try {
    const data = await searchApi.global({
      q: query.value.trim(),
      type: filterType.value,
    })
    results.value = data?.results || {}
    total.value = data?.total || 0
    groupedResults.value = buildGrouped(results.value)
  } catch {
    results.value = {}
    total.value = 0
    groupedResults.value = []
  } finally {
    loading.value = false
  }
}

function goToItem(type, item) {
  if (!item.project_id) return
  // 跳转到对应项目详情页
  router.push({ path: `/project/${item.project_id}` })
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.global-search-page {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.page-breadcrumb { margin-bottom: $spacing-2; }

.search-card {
  .search-row {
    margin-bottom: $spacing-3;
  }

  .filter-row {
    display: flex;
    gap: $spacing-2;
    align-items: center;
  }
}

.card-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: center;

  .card-title {
    font-size: $font-size-lg;
    font-weight: 600;
  }

  .header-count {
    font-size: $font-size-sm;
    color: $color-text-secondary;
  }
}

.loading-wrapper { padding: $spacing-4; }

.type-group {
  margin-bottom: $spacing-4;

  &:last-child { margin-bottom: 0; }

  .type-header {
    display: flex;
    align-items: center;
    gap: $spacing-2;
    margin-bottom: $spacing-2;
    padding-bottom: $spacing-1;
    border-bottom: 1px solid $color-border;

    .type-name {
      font-size: $font-size;
      font-weight: 600;
      color: $color-text;
    }
  }
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.result-item {
  padding: $spacing-3;
  border-radius: $radius-sm;
  background: $color-bg-secondary;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    background: $color-primary-light;
    transform: translateX(2px);
  }

  .item-main {
    display: flex;
    flex-direction: column;
    gap: 2px;
    margin-bottom: $spacing-1;

    .item-title {
      font-size: $font-size;
      font-weight: 500;
      color: $color-text;
    }

    .item-desc {
      font-size: $font-size-xs;
      color: $color-text-secondary;
    }
  }

  .item-meta {
    display: flex;
    align-items: center;
    gap: $spacing-2;
    flex-wrap: wrap;
    font-size: $font-size-xs;
    color: $color-text-secondary;

    .meta-project {
      font-weight: 500;
    }

    .meta-amount {
      color: $color-danger;
      font-weight: 500;
    }
  }
}
</style>
