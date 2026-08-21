<template>
  <div class="report-page">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-wrapper">
      <el-skeleton :rows="12" animated />
    </div>

    <!-- 错误状态 -->
    <EmptyState
      v-else-if="error"
      mode="error"
      icon="⚠️"
      title="加载失败"
      :description="error"
      action-text="刷新重试"
      @action="loadReport"
    />

    <!-- 缺少参数 -->
    <EmptyState
      v-else-if="!projectId"
      mode="error"
      icon="⚠️"
      title="请先选择项目"
      description="请从首页选择一个装修项目"
      action-text="返回首页"
      @action="router.push('/home')"
    />

    <!-- 正常渲染 -->
    <template v-else>
      <!-- 面包屑 -->
      <el-breadcrumb separator="/" class="page-breadcrumb">
        <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: '/archive', query: { id: projectId } }">装修档案</el-breadcrumb-item>
        <el-breadcrumb-item>装修总结报告</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 1. 装修概况 -->
      <el-card shadow="never">
        <template #header><span class="card-title">🏠 装修概况</span></template>
        <div class="overview-grid">
          <div class="overview-stat">
            <div class="overview-icon">📅</div>
            <div class="overview-num" style="color: var(--el-color-primary)">{{ report.duration?.days || 0 }}</div>
            <div class="overview-label">装修天数</div>
          </div>
          <div class="overview-stat">
            <div class="overview-icon">📸</div>
            <div class="overview-num" style="color: var(--el-color-info)">{{ report.resource?.image_count || 0 }}</div>
            <div class="overview-label">记录照片</div>
          </div>
          <div class="overview-stat">
            <div class="overview-icon">📝</div>
            <div class="overview-num" style="color: var(--el-color-success)">{{ report.resource?.event_count || 0 }}</div>
            <div class="overview-label">记录事件</div>
          </div>
          <div class="overview-stat">
            <div class="overview-icon">💰</div>
            <div class="overview-num" style="color: var(--el-color-warning)">{{ report.resource?.expense_count || 0 }}</div>
            <div class="overview-label">费用笔数</div>
          </div>
        </div>
        <div class="date-range">
          起止日期：{{ report.duration?.start_date || '未开始' }} ~ {{ report.duration?.end_date || '进行中' }}
        </div>
      </el-card>

      <!-- 2. 进度总结 -->
      <el-card shadow="never">
        <template #header><span class="card-title">📊 进度总结</span></template>
        <div class="progress-section">
          <div class="progress-label-row">
            <span class="progress-label">阶段进度</span>
            <span class="progress-count">{{ report.progress?.stage_completed || 0 }}/{{ report.progress?.stage_total || 0 }} ({{ stagePct }}%)</span>
          </div>
          <el-progress :percentage="stagePct" :stroke-width="12" :show-text="false" color="var(--el-color-primary)" />
        </div>
        <div class="progress-section">
          <div class="progress-label-row">
            <span class="progress-label">任务进度</span>
            <span class="progress-count">{{ report.progress?.task_completed || 0 }}/{{ report.progress?.task_total || 0 }} ({{ taskPct }}%)</span>
          </div>
          <el-progress :percentage="taskPct" :stroke-width="12" :show-text="false" color="var(--el-color-success)" />
        </div>
      </el-card>

      <!-- 3. 费用总结 -->
      <el-card shadow="never">
        <template #header><span class="card-title">💰 费用总结</span></template>
        <div class="expense-total">
          <div class="expense-label">总费用</div>
          <div class="expense-amount">{{ formatMoney(report.expense?.total_amount || 0) }}</div>
        </div>
        <div v-if="report.expense?.max_category" class="max-expense-tip">
          <div class="max-tip-title">💡 最大支出</div>
          <div class="max-tip-text">{{ report.expense.max_category.name }}：{{ formatMoney(report.expense.max_category.amount || 0) }}</div>
        </div>
        <div v-if="(report.expense?.top5 || []).length > 0" class="top5-section">
          <h3 class="top5-title">TOP5 费用分类</h3>
          <el-table :data="report.expense.top5" stripe size="small">
            <el-table-column label="分类" prop="category" min-width="120" />
            <el-table-column label="金额" width="120" align="right">
              <template #default="{ row }">{{ formatMoney(row.amount || 0) }}</template>
            </el-table-column>
            <el-table-column label="占比" width="200" align="right">
              <template #default="{ row }">
                <div class="top5-bar-wrap">
                  <div class="top5-bar-track">
                    <div class="top5-bar-fill" :style="{ width: row.percent + '%' }"></div>
                  </div>
                  <span class="top5-pct">{{ row.percent }}%</span>
                </div>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- V2.4.3: 按阶段统计 -->
        <div v-if="(report.expense?.by_stage || []).length > 0" class="dim-section">
          <h3 class="dim-title">🏗️ 按阶段统计</h3>
          <div class="dim-list">
            <div v-for="(s, i) in report.expense.by_stage" :key="s.stage_name" class="dim-row">
              <span class="dim-rank">{{ i + 1 }}</span>
              <span class="dim-name">{{ s.stage_name }}</span>
              <span class="dim-amount">{{ formatMoney(s.amount) }}</span>
              <div class="dim-bar-track">
                <div class="dim-bar-fill" :style="{ width: stageBarPct(s) + '%' }"></div>
              </div>
            </div>
          </div>
        </div>

        <!-- V2.4.3: 按月份统计 -->
        <div v-if="(report.expense?.by_month || []).length > 0" class="dim-section">
          <h3 class="dim-title">📅 按月份统计</h3>
          <div class="dim-list">
            <div v-for="(m, i) in report.expense.by_month" :key="m.month" class="dim-row">
              <span class="dim-rank">{{ i + 1 }}</span>
              <span class="dim-name">{{ m.month }}</span>
              <span class="dim-amount">{{ formatMoney(m.amount) }}</span>
              <div class="dim-bar-track">
                <div class="dim-bar-fill" :style="{ width: monthBarPct(m) + '%' }"></div>
              </div>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 4. 问题总结 -->
      <el-card shadow="never">
        <template #header><span class="card-title">⚠️ 问题总结</span></template>
        <div class="issue-grid">
          <div class="issue-stat">
            <div class="issue-num">{{ report.issue?.total || 0 }}</div>
            <div class="issue-label">问题总数</div>
          </div>
          <div class="issue-stat">
            <div class="issue-num" style="color: var(--el-color-success)">{{ report.issue?.closed || 0 }}</div>
            <div class="issue-label">已解决</div>
          </div>
          <div class="issue-stat">
            <div class="issue-num" :style="{ color: issueRateColor }">{{ issueRate }}%</div>
            <div class="issue-label">闭环率</div>
          </div>
        </div>
      </el-card>

      <!-- 5. 图片归档 -->
      <el-card shadow="never">
        <template #header><span class="card-title">🖼️ 图片归档</span></template>
        <template v-if="imageArchive.length > 0">
          <div class="image-archive-grid">
            <div v-for="stage in imageArchive" :key="stage.name || stage.stage_name" class="archive-stat-mini">
              <div class="archive-mini-name">{{ stage.name || stage.stage_name }}</div>
              <div class="archive-mini-count">{{ stage.count || stage.image_count || 0 }}</div>
              <div class="archive-mini-unit">张</div>
            </div>
          </div>
        </template>
        <EmptyState v-else mode="empty" icon="📸" title="暂未上传装修照片" description="记录施工过程，方便以后复盘。点击「照片档案」上传第一张现场照片" />
      </el-card>

      <!-- 6. 我的经验 -->
      <el-card shadow="never">
        <template #header><span class="card-title">💡 我的经验</span></template>
        <div class="experience-list">
          <template v-if="(report.experience || []).length > 0">
            <div v-for="(text, idx) in report.experience" :key="idx" class="experience-item">
              <div class="experience-num">{{ idx + 1 }}</div>
              <div class="experience-text">{{ text }}</div>
            </div>
          </template>
          <EmptyState v-else mode="empty" icon="💡" title="暂无经验总结" description="装修完成后，在装修总结页写下你的经验心得" />
        </div>
      </el-card>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { dashboardApi } from '@/api/dashboard'
import { useProjectStore } from '@/stores/project'
import { formatMoney } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

const projectId = computed(() => route.query.project_id || route.query.id || projectStore.currentProjectId || '')

const loading = ref(true)
const error = ref('')
const report = ref({})
const imageArchive = ref([])

const stagePct = computed(() => {
  const p = report.value.progress || {}
  return p.stage_total > 0 ? Math.round((p.stage_completed / p.stage_total) * 100) : 0
})

const taskPct = computed(() => {
  const p = report.value.progress || {}
  return p.task_total > 0 ? Math.round((p.task_completed / p.task_total) * 100) : 0
})

const issueRate = computed(() => {
  const i = report.value.issue || {}
  return i.total > 0 ? Math.round((i.closed / i.total) * 100) : 0
})

const issueRateColor = computed(() => {
  const r = issueRate.value
  if (r >= 80) return 'var(--el-color-success)'
  if (r >= 50) return 'var(--el-color-warning)'
  return 'var(--el-color-danger)'
})

// V2.4.3: 按阶段 / 按月进度条宽度（相对各自最大值）
const maxStageAmount = computed(() => {
  const list = report.value.expense?.by_stage || []
  return list.length > 0 ? Math.max(...list.map(s => s.amount || 0)) : 0
})
const maxMonthAmount = computed(() => {
  const list = report.value.expense?.by_month || []
  return list.length > 0 ? Math.max(...list.map(m => m.amount || 0)) : 0
})
function stageBarPct(s) {
  if (!maxStageAmount.value) return 0
  return Math.round((s.amount || 0) / maxStageAmount.value * 100)
}
function monthBarPct(m) {
  if (!maxMonthAmount.value) return 0
  return Math.round((m.amount || 0) / maxMonthAmount.value * 100)
}

async function loadReport() {
  loading.value = true
  error.value = ''
  try {
    const dash = await dashboardApi.getStats(projectId.value)
    if (!dash) {
      error.value = '项目不存在或加载失败'
      return
    }
    report.value = dash.archive_report || {}
    imageArchive.value = dash.image_archive || []
  } catch (err) {
    error.value = '加载异常：' + (err.message || '未知错误')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  if (projectId.value) {
    loadReport()
  } else {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.report-page {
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

// 1. 概况
.overview-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: $spacing-4;
  text-align: center;

  @include respond-to(mobile) {
    grid-template-columns: repeat(2, 1fr);
  }
}

.overview-stat {
  .overview-icon { font-size: $font-size-2xl; margin-bottom: $spacing-1; }
  .overview-num { font-size: $font-size-2xl; font-weight: 700; }
  .overview-label { font-size: $font-size-xs; color: $color-text-secondary; }
}

.date-range {
  margin-top: $spacing-3;
  padding: $spacing-3;
  background: $color-bg;
  border-radius: $radius-sm;
  font-size: $font-size-sm;
  color: $color-text-secondary;
}

// 2. 进度
.progress-section {
  margin-bottom: $spacing-4;

  &:last-child { margin-bottom: 0; }

  .progress-label-row {
    display: flex;
    justify-content: space-between;
    margin-bottom: 4px;

    .progress-label { font-weight: 600; font-size: $font-size; }
    .progress-count { color: $color-text-secondary; font-size: $font-size-sm; }
  }
}

// 3. 费用
.expense-total {
  text-align: center;
  padding: $spacing-3 0;

  .expense-label {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-bottom: 4px;
  }

  .expense-amount {
    font-size: $font-size-2xl;
    font-weight: 700;
    color: $color-primary;
  }
}

.max-expense-tip {
  margin-top: $spacing-3;
  padding: $spacing-3;
  background: #fff8e1;
  border-radius: $radius-sm;
  border-left: 4px solid $color-warning;

  .max-tip-title { font-weight: 600; margin-bottom: 4px; }
  .max-tip-text { font-size: $font-size-sm; }
}

.top5-section {
  margin-top: $spacing-3;

  .top5-title {
    font-size: $font-size-sm;
    font-weight: 600;
    margin-bottom: $spacing-2;
  }
}

.top5-bar-wrap {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  justify-content: flex-end;

  .top5-bar-track {
    flex: 1;
    max-width: 120px;
    height: 8px;
    background: $color-bg;
    border-radius: 4px;
    overflow: hidden;
  }

  .top5-bar-fill {
    height: 100%;
    background: $color-primary;
    border-radius: 4px;
  }

  .top5-pct {
    min-width: 36px;
    text-align: right;
    font-size: $font-size-xs;
  }
}

// V2.4.3: 按阶段 / 按月统计
.dim-section {
  margin-top: $spacing-4;

  .dim-title {
    font-size: $font-size-sm;
    font-weight: 600;
    margin-bottom: $spacing-2;
  }
}

.dim-list {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.dim-row {
  display: grid;
  grid-template-columns: 28px 1fr auto;
  align-items: center;
  gap: $spacing-2;

  .dim-rank {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: $color-bg;
    color: $color-text-secondary;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: $font-size-xs;
    font-weight: 700;
    flex-shrink: 0;
  }

  .dim-name {
    font-size: $font-size-sm;
    color: $color-text;
  }

  .dim-amount {
    font-size: $font-size-sm;
    font-weight: 600;
    color: $color-text;
    white-space: nowrap;
  }

  .dim-bar-track {
    grid-column: 1 / -1;
    height: 6px;
    background: $color-bg;
    border-radius: 3px;
    overflow: hidden;
    margin-top: 2px;
  }

  .dim-bar-fill {
    height: 100%;
    background: $color-primary;
    border-radius: 3px;
    transition: width 0.3s ease;
  }
}

// 4. 问题
.issue-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: $spacing-4;
  text-align: center;

  @include respond-to(mobile) {
    grid-template-columns: 1fr;
  }
}

.issue-stat {
  .issue-num { font-size: $font-size-2xl; font-weight: 700; }
  .issue-label { font-size: $font-size-xs; color: $color-text-secondary; }
}

// 5. 图片归档
.image-archive-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: $spacing-3;
}

.archive-stat-mini {
  text-align: center;

  .archive-mini-name { font-weight: 600; font-size: $font-size-sm; margin-bottom: 4px; }
  .archive-mini-count { font-size: $font-size-lg; font-weight: 700; color: $color-primary; }
  .archive-mini-unit { font-size: $font-size-xs; color: $color-text-secondary; }
}

// 6. 经验
.experience-list {
  display: flex;
  flex-direction: column;
}

.experience-item {
  display: flex;
  gap: $spacing-3;
  padding: $spacing-3 0;
  border-bottom: 1px solid $color-border;

  &:last-child { border-bottom: none; }

  .experience-num {
    min-width: 28px;
    height: 28px;
    border-radius: 50%;
    background: $color-primary;
    color: white;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: $font-size-xs;
    font-weight: 700;
    flex-shrink: 0;
  }

  .experience-text {
    font-size: $font-size-sm;
    line-height: 1.6;
    padding-top: 4px;
  }
}
</style>
