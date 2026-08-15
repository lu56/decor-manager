<template>
  <el-card class="section-card suggestion-panel" shadow="never">
    <template #header>
      <div class="card-header-flex">
        <span class="card-title">🤖 智能建议</span>
        <span class="header-count">{{ suggestions.length > 0 ? suggestions.length + ' 条建议' : '暂无建议' }}</span>
      </div>
    </template>
    <!-- 有建议时 -->
    <div v-if="suggestions.length > 0" class="suggestion-list">
      <div
        v-for="(s, i) in suggestions"
        :key="i"
        class="suggestion-item"
        :class="'rule-' + s.rule"
      >
        <div class="suggestion-header">
          <el-tag
            :type="priorityTagType(s.priority)"
            effect="dark"
            size="small"
            class="suggestion-priority"
          >{{ s.priority }}</el-tag>
          <span class="suggestion-rule-label">{{ s.rule_label }}</span>
          <span v-if="s.risk_level" class="suggestion-risk">{{ s.risk_level }}</span>
        </div>
        <div class="suggestion-message">{{ s.message }}</div>
        <div class="suggestion-knowledge-list">
          <div
            v-for="kn in (s.knowledge || [])"
            :key="kn.id"
            class="knowledge-item"
            @click="goToDetail(kn.id)"
          >
            <el-tag
              :type="riskTagType(kn.risk)"
              effect="plain"
              size="small"
              class="knowledge-risk"
            >{{ kn.risk }}</el-tag>
            <div class="knowledge-body">
              <div class="knowledge-title">{{ kn.title }}</div>
              <div v-if="kn.reason" class="knowledge-reason">{{ kn.reason }}</div>
            </div>
            <el-icon class="knowledge-arrow"><ArrowRight /></el-icon>
          </div>
        </div>
      </div>
    </div>
    <!-- 无建议时 -->
    <div v-else class="suggestion-empty">
      <span class="empty-icon">💡</span>
      <span class="empty-text">当前暂无智能建议，当有进行中任务、待验收任务或未解决问题时将自动推荐相关知识</span>
    </div>
  </el-card>
</template>

<script setup>
import { useRouter } from 'vue-router'

const props = defineProps({
  suggestions: { type: Array, default: () => [] },
})

const router = useRouter()

function priorityTagType(priority) {
  if (priority === 'P0') return 'danger'
  if (priority === 'P1') return 'warning'
  return 'info'
}

function riskTagType(risk) {
  if (!risk) return 'info'
  if (risk.includes('高')) return 'danger'
  if (risk.includes('中')) return 'warning'
  return 'info'
}

function goToDetail(knId) {
  router.push(`/knowledge/${knId}`)
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.suggestion-panel {
  border-left: 3px solid $color-primary;

  .card-header-flex {
    display: flex;
    align-items: center;
    justify-content: space-between;

    .header-count {
      font-size: $font-size-sm;
      color: $color-text-secondary;
    }
  }
}

.suggestion-list {
  display: flex;
  flex-direction: column;
  gap: $spacing-4;
}

.suggestion-item {
  padding: $spacing-4;
  border-radius: $radius-sm;
  background: $color-bg-secondary;

  &.rule_1 {
    border-left: 3px solid $color-warning;
  }
  &.rule_2 {
    border-left: 3px solid $color-danger;
  }
  &.rule_3 {
    border-left: 3px solid $color-info;
  }
}

.suggestion-header {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  margin-bottom: $spacing-2;

  .suggestion-rule-label {
    font-size: $font-size;
    font-weight: 500;
    color: $color-text;
  }

  .suggestion-risk {
    font-size: $font-size-xs;
    color: $color-text-secondary;
  }
}

.suggestion-message {
  font-size: $font-size-sm;
  color: $color-text-secondary;
  margin-bottom: $spacing-3;
}

.suggestion-knowledge-list {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.knowledge-item {
  display: flex;
  align-items: center;
  gap: $spacing-3;
  padding: $spacing-2 $spacing-3;
  border-radius: $radius-sm;
  background: $color-card;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    background: $color-primary-light;
  }

  .knowledge-risk {
    flex-shrink: 0;
    min-width: 32px;
    text-align: center;
  }

  .knowledge-body {
    flex: 1;
    min-width: 0;

    .knowledge-title {
      font-size: $font-size;
      font-weight: 500;
      color: $color-text;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .knowledge-reason {
      font-size: $font-size-xs;
      color: $color-primary;
      margin-top: 2px;
    }
  }

  .knowledge-arrow {
    flex-shrink: 0;
    color: $color-text-secondary;
    font-size: $font-size-sm;
  }
}

@include respond-to(mobile) {
  .knowledge-item {
    .knowledge-body .knowledge-title {
      white-space: normal;
    }
  }
}

.suggestion-empty {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  padding: $spacing-4;
  color: $color-text-secondary;

  .empty-icon {
    font-size: $font-size-lg;
  }

  .empty-text {
    font-size: $font-size-sm;
    line-height: 1.5;
  }
}
</style>
