<template>
  <div class="archive-page">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-wrapper">
      <el-skeleton :rows="8" animated />
    </div>

    <!-- 错误状态 -->
    <EmptyState
      v-else-if="error"
      mode="error"
      icon="⚠️"
      title="加载失败"
      :description="error"
      action-text="刷新重试"
      @action="loadData"
    />

    <!-- 无项目ID → 项目选择 -->
    <template v-else-if="!projectId">
      <el-breadcrumb separator="/" class="page-breadcrumb">
        <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item>装修档案</el-breadcrumb-item>
      </el-breadcrumb>

      <el-card v-if="projects.length > 0" shadow="never">
        <template #header>
          <span class="card-title">📁 选择项目查看装修档案</span>
        </template>
        <el-table :data="projects" stripe @row-click="goArchive">
          <el-table-column label="项目名称" min-width="160">
            <template #default="{ row }"><strong>{{ row.name }}</strong></template>
          </el-table-column>
          <el-table-column label="装修类型" width="100">
            <template #default="{ row }">{{ renoTypeText(row.renovation_type) }}</template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <StatusBadge :status="row.status" :status-map="PROJECT_STATUS" />
            </template>
          </el-table-column>
          <el-table-column label="创建时间" width="120">
            <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="120">
            <template #default="{ row }">
              <el-button size="small" @click.stop="goArchive(row)">查看档案</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
<EmptyState v-else mode="empty" icon="📁" title="暂无项目" description="创建你的第一个装修项目，开始管理装修全流程" action-text="创建项目" @action="router.push('/project/create')" />
    </template>

    <!-- 正常渲染：档案统计 -->
    <template v-else-if="project">
      <!-- 面包屑 -->
      <el-breadcrumb separator="/" class="page-breadcrumb">
        <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: `/project/${projectId}` }">{{ project.name }}</el-breadcrumb-item>
        <el-breadcrumb-item>装修档案</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 标题区 -->
      <el-card shadow="never" class="header-card">
        <div class="header-row">
          <span class="card-title">📁 {{ project.name }} — 装修档案</span>
          <el-button type="primary" size="small" @click="router.push({ path: '/gallery', query: { id: projectId } })">
            🖼️ 进入图片浏览
          </el-button>
        </div>
      </el-card>

      <!-- 档案统计卡片 -->
      <div class="stat-grid">
        <div class="archive-stat-card" @click="router.push({ path: '/gallery', query: { id: projectId } })">
          <div class="stat-label">🖼️ 图片总数</div>
          <div class="stat-value">{{ imageStats.total || 0 }}</div>
          <div class="stat-sub">
            {{ latestImage ? '最近上传: ' + formatDate(latestImage.created_at) : '暂无图片' }}
          </div>
        </div>
        <div class="archive-stat-card" @click="router.push({ path: '/event', query: { id: projectId } })">
          <div class="stat-label">📋 事件总数</div>
          <div class="stat-value">{{ eventStats.total || 0 }}</div>
          <div class="stat-sub">
            自动: {{ autoEventCount }}{{ latestEvent ? ' | 最近: ' + formatDate(latestEvent.created_at) : '' }}
          </div>
        </div>
        <div class="archive-stat-card" @click="router.push({ path: '/material', query: { id: projectId } })">
          <div class="stat-label">📦 材料记录</div>
          <div class="stat-value">{{ materialStats.total || 0 }}</div>
          <div class="stat-sub">{{ materialCategoryCount }} 个分类</div>
        </div>
        <div class="archive-stat-card" @click="router.push({ path: '/expense', query: { id: projectId } })">
          <div class="stat-label">💰 费用记录</div>
          <div class="stat-value expense">{{ formatMoney(expenseStats.total_amount) }}</div>
          <div class="stat-sub">共 {{ expenseStats.total || 0 }} 条记录</div>
        </div>
      </div>

      <!-- 事件趋势 -->
      <el-card shadow="never">
        <template #header>
          <span class="card-title">📈 事件趋势（自动 vs 手动）</span>
        </template>
        <div v-if="trendMonths.length > 0" class="trend-chart">
          <div class="legend-row">
            <span class="legend-item"><span class="legend-dot auto"></span> 自动事件</span>
            <span class="legend-item"><span class="legend-dot manual"></span> 手动事件</span>
          </div>
          <div class="bars-area">
            <div v-for="m in trendMonths" :key="m.month" class="bar-col">
              <div class="bar-total">{{ m.auto + m.manual }}</div>
              <div class="bar-stack">
                <div
                  class="bar-segment auto"
                  :style="{ height: (m.auto / trendMax * 100) + '%' }"
                  :title="`自动 ${m.auto}`"
                ></div>
                <div
                  class="bar-segment manual"
                  :style="{ height: (m.manual / trendMax * 100) + '%' }"
                  :title="`手动 ${m.manual}`"
                ></div>
              </div>
              <div class="bar-label">{{ m.label }}</div>
            </div>
          </div>
        </div>
        <EmptyState v-else mode="empty" icon="📊" title="暂无事件数据" description="记录装修事件后，这里会展示事件趋势图" />
      </el-card>

      <!-- 分类分布 -->
      <el-card shadow="never">
        <template #header>
          <span class="card-title">📂 分类分布</span>
        </template>
        <template v-if="(imageStats.total || 0) > 0">
          <div class="category-list">
            <div
              v-for="cat in GALLERY_CATEGORIES"
              :key="cat.key"
              class="category-row"
              :class="{ 'has-data': getCategoryCount(cat.key) > 0 }"
              @click="router.push({ path: '/gallery', query: { id: projectId } })"
            >
              <span class="category-icon">{{ cat.icon }}</span>
              <span class="category-name">{{ cat.label }}</span>
              <el-tag :type="getCategoryCount(cat.key) > 0 ? 'primary' : 'info'" size="small">
                {{ getCategoryCount(cat.key) }}
              </el-tag>
              <div class="category-bar-wrap">
                <div
                  class="category-bar"
                  :style="{ width: ((imageStats.total || 0) > 0 ? (getCategoryCount(cat.key) / (imageStats.total || 1) * 100) : 0) + '%' }"
                ></div>
              </div>
            </div>
          </div>
        </template>
        <EmptyState
          v-else
          mode="empty"
          icon="📷"
          title="暂无图片"
          description="去上传第一张装修照片吧"
          action-text="进入图片浏览"
          @action="router.push({ path: '/gallery', query: { id: projectId } })"
        />
      </el-card>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/project'
import { projectApi } from '@/api/project'
import { imageApi } from '@/api/image'
import { eventApi } from '@/api/event'
import { materialApi } from '@/api/material'
import { expenseApi } from '@/api/expense'
import { GALLERY_CATEGORIES, PROJECT_STATUS, renoTypeText } from '@/utils/constants'
import { formatDate, formatMoney } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

const projectId = computed(() => route.query.project_id || route.query.id || projectStore.currentProjectId || '')

const loading = ref(true)
const error = ref('')
const project = ref(null)
const projects = ref([])

const imageStats = ref({})
const eventStats = ref({})
const materialStats = ref({})
const expenseStats = ref({})
const latestImage = ref(null)
const latestEvent = ref(null)
const eventsList = ref([])

const autoEventCount = computed(() => eventsList.value.filter(e => e.source?.startsWith('auto_')).length)
const materialCategoryCount = computed(() => materialStats.value?.by_category?.length || 0)

// 趋势图数据
const trendMonths = ref([])
const trendMax = computed(() => Math.max(...trendMonths.value.map(m => m.auto + m.manual), 1))

function getCategoryCount(key) {
  const byCat = imageStats.value?.by_category || {}
  return byCat[key] || 0
}

function goArchive(row) {
  router.push({ path: '/archive', query: { id: row.id } })
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    if (!projectId.value) {
      // 无项目 ID → 加载项目列表
      const data = await projectApi.list()
      projects.value = data?.list || []
    } else {
      // 有项目 ID → 并行加载档案数据
      const [proj, imgSt, imgList, evSt, evList, matSt, expSt] = await Promise.all([
        projectApi.get(projectId.value),
        imageApi.stats(projectId.value),
        imageApi.list(projectId.value, { page_size: 1 }),
        eventApi.stats(projectId.value),
        eventApi.list(projectId.value, {}),
        materialApi.stats(projectId.value),
        expenseApi.stats(projectId.value),
      ])

      if (!proj) {
        error.value = '项目不存在或加载失败'
        return
      }

      project.value = proj
      imageStats.value = imgSt || {}
      eventStats.value = evSt || {}
      materialStats.value = matSt || {}
      expenseStats.value = expSt || {}

      latestImage.value = imgList?.list?.[0] || null
      eventsList.value = evList?.list || []
      latestEvent.value = eventsList.value[0] || null

      // 构建趋势数据（auto vs manual 按月）
      const autoByMonth = {}
      const manualByMonth = {}
      for (const e of eventsList.value) {
        const m = (e.created_at || e.event_time || '').slice(0, 7)
        if (!m) continue
        if (e.source?.startsWith('auto_')) {
          autoByMonth[m] = (autoByMonth[m] || 0) + 1
        } else {
          manualByMonth[m] = (manualByMonth[m] || 0) + 1
        }
      }
      const allMonths = [...new Set([...Object.keys(autoByMonth), ...Object.keys(manualByMonth)])].sort()
      trendMonths.value = allMonths.map(m => ({
        month: m,
        label: m.slice(5),
        auto: autoByMonth[m] || 0,
        manual: manualByMonth[m] || 0,
      }))
    }
  } catch (err) {
    error.value = '加载异常：' + (err.message || '未知错误')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.archive-page {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.loading-wrapper { padding: $spacing-6; }
.page-breadcrumb { margin-bottom: $spacing-2; }

.card-title {
  font-size: $font-size-lg;
  font-weight: 600;
}

.header-card .header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: $spacing-3;

  @include respond-to(mobile) {
    grid-template-columns: repeat(2, 1fr);
  }
}

.archive-stat-card {
  background: $color-bg-secondary;
  border: 1px solid $color-border;
  border-radius: $radius;
  padding: $spacing-4;
  cursor: pointer;
  transition: box-shadow 0.2s, transform 0.2s;

  &:hover {
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    transform: translateY(-2px);
  }

  .stat-label {
    font-size: $font-size-sm;
    color: $color-text-secondary;
    margin-bottom: $spacing-1;
  }

  .stat-value {
    font-size: $font-size-2xl;
    font-weight: 700;
    color: $color-text;

    &.expense {
      color: $color-primary;
    }
  }

  .stat-sub {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-top: $spacing-1;
  }
}

// 趋势图
.trend-chart {
  .legend-row {
    display: flex;
    gap: $spacing-4;
    justify-content: center;
    margin-bottom: $spacing-2;

    .legend-item {
      display: flex;
      align-items: center;
      gap: 4px;
      font-size: $font-size-xs;
      color: $color-text-secondary;
    }

    .legend-dot {
      width: 12px;
      height: 12px;
      border-radius: 2px;
      display: inline-block;

      &.auto { background: $color-primary; }
      &.manual { background: $color-warning; }
    }
  }

  .bars-area {
    display: flex;
    align-items: flex-end;
    justify-content: center;
    gap: $spacing-2;
    padding: $spacing-2 0;
  }

  .bar-col {
    display: flex;
    flex-direction: column;
    align-items: center;
    min-width: 36px;

    .bar-total {
      font-size: $font-size-xs;
      color: $color-text-secondary;
    }

    .bar-stack {
      display: flex;
      flex-direction: column;
      gap: 2px;
      width: 24px;
      height: 80px;
      justify-content: flex-end;
    }

    .bar-segment {
      width: 100%;
      border-radius: 2px;
      min-height: 0;
      transition: height 0.3s;

      &.auto {
        background: $color-primary;
        border-radius: 4px 4px 0 0;
      }
      &.manual {
        background: $color-warning;
        border-radius: 0 0 4px 4px;
      }
    }

    .bar-label {
      font-size: $font-size-xs;
      color: $color-text-secondary;
      margin-top: $spacing-1;
    }
  }
}

// 分类分布
.category-list {
  display: flex;
  flex-direction: column;
  gap: $spacing-1;
}

.category-row {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  padding: 6px 0;
  cursor: pointer;

  &.has-data { opacity: 1; }
  &:not(.has-data) { opacity: 0.5; }

  .category-icon { font-size: $font-size-lg; }
  .category-name {
    width: 100px;
    font-size: $font-size-sm;
    font-weight: 600;
    flex-shrink: 0;
  }

  .category-bar-wrap {
    flex: 1;
    height: 20px;
    background: $color-bg;
    border-radius: 4px;
    overflow: hidden;
  }

  .category-bar {
    height: 100%;
    background: $color-primary;
    border-radius: 4px;
    transition: width 0.3s;
  }

  @include respond-to(mini) {
    .category-name { width: 70px; }
  }
}
</style>
