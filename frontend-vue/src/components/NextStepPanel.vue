<template>
  <el-card class="section-card next-step-panel" shadow="never">
    <template #header>
      <div class="card-header-flex">
        <span class="card-title">🎯 下一步</span>
        <span v-if="sortedItems.length > 0" class="header-count">{{ p0Count }} 项紧急 · 共 {{ sortedItems.length }} 项</span>
      </div>
    </template>

    <!-- 有数据 -->
    <div v-if="sortedItems.length > 0" class="step-list">
      <div
        v-for="(item, i) in sortedItems"
        :key="i"
        class="step-item"
        :class="'level-' + item.level"
      >
        <span class="step-priority" :class="'priority-' + item.level">{{ item.level }}</span>
        <div class="step-body">
          <div class="step-title">{{ item.title }}</div>
          <div v-if="item.description" class="step-desc">{{ item.description }}</div>
        </div>
        <el-button
          v-if="item.actionText"
          text
          size="small"
          class="step-action"
          @click="handleAction(item)"
        >{{ item.actionText }}</el-button>
      </div>
    </div>

    <!-- 无数据 -->
    <div v-else class="step-empty">
      <span class="empty-icon">✅</span>
      <span class="empty-text">暂无紧急事项</span>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  items: { type: Array, default: () => [] },
  projectId: { type: String, default: '' },
})

const router = useRouter()

const priorityOrder = { P0: 0, P1: 1, P2: 2, P3: 3 }

const sortedItems = computed(() => {
  return [...(props.items || [])].sort((a, b) => {
    const pa = priorityOrder[a.level] ?? 9
    const pb = priorityOrder[b.level] ?? 9
    return pa - pb
  })
})

const p0Count = computed(() => props.items.filter(i => i.level === 'P0').length)

function handleAction(item) {
  if (item.actionPath) {
    router.push(item.actionPath)
  }
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.next-step-panel {
  border-left: 3px solid $color-warning;

  .card-header-flex {
    display: flex;
    align-items: center;
    justify-content: space-between;

    .card-title {
      font-size: $font-size-lg;
      font-weight: 600;
    }

    .header-count {
      font-size: $font-size-sm;
      color: $color-text-secondary;
    }
  }
}

.step-list {
  display: flex;
  flex-direction: column;
}

.step-item {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  padding: $spacing-3 0;
  border-bottom: 1px solid $color-border;

  &:last-child {
    border-bottom: none;
  }

  .step-priority {
    font-size: $font-size-xs;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: $radius-sm;
    flex-shrink: 0;

    &.priority-P0 {
      background: $color-danger-light;
      color: $color-danger;
    }

    &.priority-P1 {
      background: $color-warning-light;
      color: $color-warning;
    }

    &.priority-P2 {
      background: $color-info-light;
      color: $color-info;
    }

    &.priority-P3 {
      background: $color-bg-secondary;
      color: $color-text-secondary;
    }
  }

  .step-body {
    flex: 1;
    min-width: 0;

    .step-title {
      font-weight: 600;

      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .step-desc {
      color: $color-text-secondary;
      font-size: $font-size-sm;
      margin-top: 2px;

      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  .step-action {
    flex-shrink: 0;
    white-space: nowrap;
    font-weight: 500;
  }

  &.level-P0 {
    .step-action {
      color: $color-danger;
    }
  }

  &.level-P1 {
    .step-action {
      color: $color-warning;
    }
  }

  &.level-P2 {
    .step-action {
      color: $color-info;
    }
  }

  &.level-P3 {
    .step-action {
      color: $color-text-secondary;
    }
  }
}

.step-empty {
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
  }
}

@include respond-to(mobile) {
  .step-item {
    .step-body {
      .step-title {
        white-space: normal;
      }

      .step-desc {
        white-space: normal;
      }
    }
  }
}
</style>
