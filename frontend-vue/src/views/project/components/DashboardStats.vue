<template>
  <el-card class="dashboard-stats" shadow="never">
    <div class="stat-grid">
      <StatCard label="阶段完成" :value="`${stageCompleted}/${stageTotal}`" subtext="个阶段" />
      <StatCard label="任务完成" :value="`${taskCompleted}/${taskTotal}`" subtext="个任务" />
      <StatCard label="完成率" :value="`${taskPct}%`" :color="taskPct === 100 ? '#10b981' : '#2f6fed'" />
      <StatCard label="图片" :value="imageCount" subtext="张" clickable @click="$emit('navigate', '/gallery')" />
      <StatCard label="事件" :value="eventCount" subtext="条" clickable @click="$emit('navigate', '/event')" />
      <StatCard label="费用总额" :value="formatMoney(expenseAmount)" :color="'#f59e0b'" clickable @click="$emit('navigate', '/expense')" />
    </div>

    <div class="indicator-row">
      <span class="indicator-item">
        问题闭环率 <strong :style="{ color: issueRate >= 80 ? '#10b981' : issueRate >= 60 ? '#f59e0b' : '#ef4444' }">{{ issueRate }}%</strong>
        <span class="indicator-sub">{{ issueClosed }}/{{ issueTotal }} 已闭环</span>
      </span>
      <span class="indicator-divider">|</span>
      <span class="indicator-item">
        验收通过率 <strong class="rate-success">{{ checkRate }}%</strong>
        <span class="indicator-sub">{{ checkPass }}/{{ checkTotal }} 通过</span>
      </span>
      <span class="indicator-divider">|</span>
      <span class="indicator-item">
        健康度 <strong :style="{ color: healthColor }">{{ healthScore }}</strong>
        <span class="indicator-sub">{{ healthText }}</span>
      </span>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'
import StatCard from '@/components/StatCard.vue'
import { safeNumber, formatMoney } from '@/utils/format'

const props = defineProps({
  stats: { type: Object, default: null },
  project: { type: Object, default: null },
})

defineEmits(['navigate'])

// 进度数据 — 优先从 dashboard.stats.progress 取，兜底从 project.progress 取
const progressData = computed(() => {
  return props.stats?.progress || props.project?.progress || {}
})

const stageCompleted = computed(() => safeNumber(progressData.value.stage_completed))
const stageTotal = computed(() => safeNumber(progressData.value.stage_total))
const taskCompleted = computed(() => safeNumber(progressData.value.task_completed))
const taskTotal = computed(() => safeNumber(progressData.value.task_total))
const taskPct = computed(() => {
  return taskTotal.value > 0 ? Math.round((taskCompleted.value / taskTotal.value) * 100) : 0
})

// 资源统计 — 从 dashboard.stats.archive_summary.resource 取（V1.0 实际数据源）
const resourceData = computed(() => props.stats?.archive_summary?.resource || {})
const imageCount = computed(() => safeNumber(resourceData.value.image_count))
const eventCount = computed(() => safeNumber(resourceData.value.event_count))
const materialCount = computed(() => safeNumber(resourceData.value.material_count))
const expenseAmount = computed(() => safeNumber(resourceData.value.expense_amount))

// 风险/验收/健康度 — 从 dashboard.stats 顶层取
const issueRate = computed(() => safeNumber(props.stats?.issue_rate))
const issueClosed = computed(() => safeNumber(props.stats?.issue_closed))
const issueTotal = computed(() => safeNumber(props.stats?.issue_total))
const checkRate = computed(() => safeNumber(props.stats?.check_rate))
const checkPass = computed(() => safeNumber(props.stats?.check_pass))
const checkTotal = computed(() => safeNumber(props.stats?.check_total))
const healthScore = computed(() => safeNumber(props.stats?.health_score))

const healthColor = computed(() => {
  const h = healthScore.value
  if (h > 80) return '#10b981'
  if (h >= 60) return '#f59e0b'
  return '#ef4444'
})

const healthText = computed(() => {
  const h = healthScore.value
  if (h > 80) return '正常'
  if (h >= 60) return '存在风险'
  return '高风险'
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.dashboard-stats {
  .stat-grid {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: $spacing-3;

    @include respond-to(mobile) {
      grid-template-columns: repeat(3, 1fr);
    }
    @include respond-to(mini) {
      grid-template-columns: repeat(2, 1fr);
    }
  }

  .indicator-row {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: $spacing-3;
    margin-top: $spacing-3;
    padding-top: $spacing-3;
    border-top: 1px solid $color-border;
    font-size: $font-size-sm;

    strong {
      font-size: $font-size-lg;
    }

    .rate-success {
      color: $color-success;
    }

    .indicator-item {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 2px;

      strong {
        font-size: $font-size-lg;
      }

      .indicator-sub {
        font-size: $font-size-xs;
        color: $color-text-secondary;
      }
    }

    .indicator-divider {
      color: $color-border;
    }

    @include respond-to(mobile) {
      flex-direction: column;
      gap: $spacing-2;

      .indicator-divider {
        display: none;
      }
    }
  }
}
</style>
