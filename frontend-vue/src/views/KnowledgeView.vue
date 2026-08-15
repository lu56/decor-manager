<template>
  <div class="knowledge-page">
    <!-- 面包屑 -->
    <el-breadcrumb separator="/" class="page-breadcrumb">
      <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
      <el-breadcrumb-item>知识搜索</el-breadcrumb-item>
    </el-breadcrumb>

    <!-- 搜索区域 -->
    <el-card shadow="never" class="search-card">
      <div class="search-row">
        <el-input
          v-model="query"
          placeholder="搜索装修知识（如：防水、水电、验收...）"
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
        <el-select v-model="filterStage" placeholder="阶段筛选" clearable size="small" style="width: 140px">
          <el-option v-for="s in stageOptions" :key="s" :label="s" :value="s" />
        </el-select>
        <el-select v-model="filterRisk" placeholder="风险等级" clearable size="small" style="width: 120px">
          <el-option label="高风险" value="高" />
          <el-option label="中风险" value="中" />
          <el-option label="低风险" value="低" />
        </el-select>
        <el-button size="small" @click="resetFilters">重置</el-button>
      </div>
    </el-card>

    <!-- 结果区域 -->
    <el-card shadow="never" class="result-card">
      <template #header>
        <div class="card-header-flex">
          <span class="card-title">📚 装修知识库</span>
          <span v-if="total > 0" class="header-count">共 {{ total }} 条结果</span>
        </div>
      </template>

      <!-- 加载中 -->
      <div v-if="loading" class="loading-wrapper">
        <el-skeleton :rows="6" animated />
      </div>

      <!-- 无结果 -->
      <EmptyState
        v-else-if="results.length === 0"
        mode="empty"
        icon="🔍"
        title="暂无搜索结果"
        description="试试换个关键词，或清除筛选条件"
      />

      <!-- 结果列表 -->
      <template v-else>
        <div class="result-list">
          <div
            v-for="item in results"
            :key="item.id"
            class="result-item"
            @click="goToDetail(item.id)"
          >
            <div class="item-header">
              <el-tag :type="riskTagType(item.risk)" effect="dark" size="small">{{ item.risk || '未评' }}</el-tag>
              <span class="item-title">{{ item.title }}</span>
            </div>
            <div class="item-meta">
              <span class="item-stage">{{ item.stage }}</span>
              <span v-if="item.category" class="item-category">{{ item.category }}</span>
              <el-tag v-if="item.question_tags && item.question_tags.length" size="small" effect="plain" round>
                {{ item.question_tags[0] }}
              </el-tag>
            </div>
          </div>
        </div>

        <!-- 分页 -->
        <div class="pagination-row">
          <el-pagination
            v-model:current-page="page"
            :page-size="pageSize"
            :total="total"
            layout="prev, pager, next"
            @current-change="doSearch"
          />
        </div>
      </template>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { knowledgeApi } from '@/api/knowledge'
import EmptyState from '@/components/EmptyState.vue'

const router = useRouter()

const query = ref('')
const filterStage = ref('')
const filterRisk = ref('')
const loading = ref(false)
const results = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const stageOptions = [
  '毛坯房收房', '装修设计', '装修管理与合同', '施工工程',
  '家具家电', '入住维护', '验收标准',
]

function riskTagType(risk) {
  if (risk && risk.includes('高')) return 'danger'
  if (risk && risk.includes('中')) return 'warning'
  return 'info'
}

async function doSearch() {
  if (!query.value.trim() && !filterStage.value && !filterRisk.value) {
    results.value = []
    total.value = 0
    return
  }
  loading.value = true
  try {
    const data = await knowledgeApi.search({
      q: query.value.trim(),
      stage: filterStage.value,
      risk: filterRisk.value,
      page: page.value,
      page_size: pageSize.value,
    })
    results.value = data?.items || []
    total.value = data?.total || 0
  } catch {
    results.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  query.value = ''
  filterStage.value = ''
  filterRisk.value = ''
  page.value = 1
  doSearch()
}

function goToDetail(knId) {
  router.push(`/knowledge/${knId}`)
}

onMounted(() => {
  doSearch()
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.knowledge-page {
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

  .item-header {
    display: flex;
    align-items: center;
    gap: $spacing-2;
    margin-bottom: $spacing-1;

    .item-title {
      font-size: $font-size;
      font-weight: 500;
      color: $color-text;
    }
  }

  .item-meta {
    display: flex;
    align-items: center;
    gap: $spacing-2;
    font-size: $font-size-xs;
    color: $color-text-secondary;
  }
}

.pagination-row {
  display: flex;
  justify-content: center;
  margin-top: $spacing-4;
}
</style>
