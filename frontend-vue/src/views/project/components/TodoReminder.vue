<template>
  <el-card v-if="todos && todos.length > 0" class="todo-reminder" shadow="never">
    <template #header>装修待办提醒（{{ todos.length }}项）</template>
    <div class="todo-list">
      <div v-for="(todo, index) in todos" :key="index" class="todo-item">
        <span class="todo-icon">{{ todoIcon(todo.type) }}</span>
        <div class="todo-content">
          <div class="todo-title" :style="{ color: todoColor(todo.type) }">{{ todo.title }}</div>
          <div v-if="todo.detail" class="todo-detail">{{ todo.detail }}</div>
        </div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
const props = defineProps({
  todos: { type: Array, default: () => [] },
  projectId: { type: [String, Number], default: null },
})

const iconMap = {
  overdue: '🔴',
  pending_inspection: '🔍',
  next_stage_prep: '📋',
  upcoming_start: '⏰',
  stale_update: '💤',
  need_records: '📎',
}

const colorMap = {
  overdue: '#ef4444',
  pending_inspection: '#f59e0b',
  next_stage_prep: '#2f6fed',
  upcoming_start: '#3b82f6',
  stale_update: '#6b7280',
  need_records: '#f59e0b',
}

function todoIcon(type) {
  return iconMap[type] || '📌'
}

function todoColor(type) {
  return colorMap[type] || '#2f6fed'
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.todo-reminder {
  .todo-list {
    display: flex;
    flex-direction: column;
  }

  .todo-item {
    display: flex;
    align-items: flex-start;
    gap: $spacing-2;
    padding: $spacing-2 0;
    border-bottom: 1px solid $color-border;

    &:last-child {
      border-bottom: none;
    }

    .todo-icon {
      font-size: $font-size-lg;
      flex-shrink: 0;
    }

    .todo-content {
      flex: 1;
      min-width: 0;

      .todo-title {
        font-weight: 600;
        font-size: $font-size;
      }

      .todo-detail {
        font-size: $font-size-xs;
        color: $color-text-secondary;
        margin-top: 2px;
      }
    }
  }
}
</style>
