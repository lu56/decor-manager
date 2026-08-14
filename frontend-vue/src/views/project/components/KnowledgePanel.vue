<template>
  <div class="knowledge-panel">
    <el-empty v-if="!hasContent" description="当前阶段暂无知识推荐" :image-size="60" />

    <template v-else>
      <!-- 阶段知识 -->
      <div v-if="stageKnowledge?.recommendations?.length > 0" class="kp-section">
        <div class="section-title">{{ stageKnowledge.stage_name }}阶段知识</div>
        <div v-for="(n, i) in stageKnowledge.recommendations" :key="i" class="kp-item">
          <span class="risk-dot" :class="riskClass(n.risk)">{{ riskIcon(n.risk) }}</span>
          <div class="kp-content">
            <div class="kp-title">{{ n.title }}</div>
            <div class="kp-meta">{{ n.category }}<span v-if="n.source_level"> · 可信度 {{ n.source_level }}</span><span v-if="n.question_tags?.length"> · {{ n.question_tags.join('、') }}</span></div>
          </div>
        </div>
      </div>

      <!-- 任务知识 -->
      <div v-if="tasksWithKnowledge.length > 0" class="kp-section">
        <div class="section-title">当前任务知识</div>
        <div v-for="(t, i) in tasksWithKnowledge" :key="i" class="task-block">
          <div class="task-name">{{ t.task_status === 'pending_inspection' ? '🔍' : '🔨' }} {{ t.task_name }}</div>
          <div v-for="(n, j) in t.related_knowledge" :key="j" class="task-kn-item">
            <span class="risk-dot small" :class="riskClass(n.risk)">●</span>
            {{ n.title }}
          </div>
        </div>
      </div>

      <!-- 验收知识提醒 -->
      <div v-if="inspectionReminders.length > 0" class="kp-section">
        <div class="section-title warning">验收知识提醒</div>
        <div v-for="(item, i) in inspectionReminders" :key="i" class="inspection-block">
          <div class="inspection-header">
            <span>🔍 {{ item.task_name }} — 验收前提醒</span>
          </div>
          <div v-if="resourceBadges(item.resource_summary)" class="inspection-badges">{{ resourceBadges(item.resource_summary) }}</div>
          <div v-if="item.inspection_tips?.length > 0" class="inspection-tips">
            <div v-for="(tip, j) in item.inspection_tips" :key="j" class="inspection-tip">
              ✓ {{ tip.title }}<span v-if="tip.risk" class="tip-risk">[{{ tip.risk }}风险]</span>
            </div>
          </div>
          <div v-else class="no-tips">暂无验收知识提醒</div>
        </div>
      </div>

      <!-- 阶段注意事项 -->
      <div v-if="stageTips.length > 0" class="kp-section">
        <div class="section-title">阶段注意事项</div>
        <div v-for="(t, i) in stageTips" :key="i" class="kp-item">
          <span class="risk-dot" :class="riskClass(t.risk)">{{ riskIcon(t.risk) }}</span>
          <div class="kp-content">
            <div class="kp-title">{{ t.tip }}</div>
            <div v-if="t.source_title" class="kp-meta">来源：{{ t.source_title }}</div>
          </div>
        </div>
      </div>

      <!-- 今日装修关注 -->
      <div v-if="todayFocus.length > 0" class="kp-section">
        <div class="section-title">今日装修关注</div>
        <div v-for="(f, i) in todayFocus" :key="i" class="kp-item">
          <span class="risk-dot">{{ focusIcon(f.type) }}</span>
          <div class="kp-content">
            <div class="kp-title" :style="{ color: focusColor(f.type) }">{{ f.title }}</div>
            <div v-if="f.detail" class="kp-meta">{{ f.detail }}</div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  knowledge: { type: Object, default: null },
  tipsData: { type: Object, default: null },
})

// 阶段知识
const stageKnowledge = computed(() => props.knowledge?.stage || null)

// 任务知识（只取有 related_knowledge 的）
const tasksWithKnowledge = computed(() => {
  const tasks = props.knowledge?.tasks || []
  return tasks.filter(t => t.related_knowledge && t.related_knowledge.length > 0)
})

// 验收提醒
const inspectionReminders = computed(() => props.knowledge?.inspection || [])

// 阶段注意事项
const stageTips = computed(() => props.tipsData?.stage_tips || [])

// 今日关注
const todayFocus = computed(() => props.tipsData?.today_focus || [])

// 是否有内容
const hasContent = computed(() => {
  return (stageKnowledge.value?.recommendations?.length > 0) ||
    (tasksWithKnowledge.value.length > 0) ||
    (inspectionReminders.value.length > 0) ||
    (stageTips.value.length > 0) ||
    (todayFocus.value.length > 0)
})

function riskClass(risk) {
  if (risk === '高') return 'risk-high'
  if (risk === '中') return 'risk-medium'
  return 'risk-low'
}

function riskIcon(risk) {
  if (risk === '高') return '🔴'
  if (risk === '中') return '🟡'
  return '🟢'
}

const focusIconMap = {
  overdue: '🔴', pending_inspection: '🔍', next_stage_prep: '📋',
  upcoming_start: '⏰', stale_update: '💤', need_records: '📎',
}

const focusColorMap = {
  overdue: '#ef4444', pending_inspection: '#f59e0b', next_stage_prep: '#2f6fed',
  upcoming_start: '#3b82f6', stale_update: '#6b7280', need_records: '#f59e0b',
}

function focusIcon(type) {
  return focusIconMap[type] || '📌'
}

function focusColor(type) {
  return focusColorMap[type] || '#2f6fed'
}

function resourceBadges(rs) {
  if (!rs) return ''
  const badges = []
  if (rs.image_count > 0) badges.push(`📷 ${rs.image_count}`)
  if (rs.event_count > 0) badges.push(`📋 ${rs.event_count}`)
  if (rs.expense_amount > 0) badges.push(`💰 ¥${Number(rs.expense_amount).toLocaleString()}`)
  if (rs.log_count > 0) badges.push(`📝 ${rs.log_count}`)
  return badges.join(' · ')
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.knowledge-panel {
  .kp-section {
    margin-bottom: $spacing-4;

    &:last-child {
      margin-bottom: 0;
    }

    .section-title {
      font-size: $font-size-sm;
      font-weight: 600;
      margin-bottom: $spacing-2;
      color: $color-primary;

      &.warning {
        color: $color-warning;
      }
    }
  }

  .kp-item {
    display: flex;
    align-items: flex-start;
    gap: $spacing-2;
    padding: $spacing-2 0;
    border-bottom: 1px solid $color-border;

    &:last-child {
      border-bottom: none;
    }

    .risk-dot {
      font-size: $font-size;
      flex-shrink: 0;

      &.small {
        font-size: 10px;
      }

      &.risk-high { color: $color-danger; }
      &.risk-medium { color: $color-warning; }
      &.risk-low { color: $color-success; }
    }

    .kp-content {
      flex: 1;
      min-width: 0;

      .kp-title {
        font-weight: 600;
        font-size: $font-size-sm;
      }

      .kp-meta {
        font-size: $font-size-xs;
        color: $color-text-secondary;
        margin-top: 2px;
      }
    }
  }

  .task-block {
    margin-bottom: $spacing-2;
    padding: $spacing-2;
    background: $color-bg-secondary;
    border-radius: $radius-sm;

    .task-name {
      font-size: $font-size-sm;
      font-weight: 600;
      margin-bottom: $spacing-1;
    }

    .task-kn-item {
      padding: 2px 0;
      font-size: $font-size-xs;
    }
  }

  .inspection-block {
    margin-bottom: $spacing-2;
    padding: $spacing-2;
    background: $color-warning-light;
    border-left: 3px solid $color-warning;
    border-radius: 0 $radius-sm $radius-sm 0;

    .inspection-header {
      font-size: $font-size-sm;
      font-weight: 600;
      margin-bottom: $spacing-1;
    }

    .inspection-badges {
      font-size: $font-size-xs;
      color: $color-text-secondary;
      margin-bottom: $spacing-1;
    }

    .inspection-tips {
      .inspection-tip {
        padding: 2px 0;
        font-size: $font-size-xs;

        .tip-risk {
          color: $color-text-secondary;
          margin-left: 4px;
        }
      }
    }

    .no-tips {
      font-size: $font-size-xs;
      color: $color-text-secondary;
    }
  }
}
</style>
