<template>
  <el-card class="stage-nav-card" shadow="never">
    <template #header>
      <div class="card-header-flex">
        <span>装修路线</span>
        <el-button text size="small" @click="$emit('navigate', '/plan')">查看完整计划</el-button>
      </div>
    </template>

    <!-- 当前/下一阶段概览 -->
    <div v-if="nav?.current_stage" class="stage-overview">
      <div class="stage-current">
        <span class="stage-label">当前阶段</span>
        <span class="stage-name">{{ nav.current_stage.name }}</span>
        <span class="stage-progress">{{ safeNumber(nav.current_stage.progress) }}%</span>
        <span class="stage-task">{{ safeNumber(nav.current_stage.task_completed) }}/{{ safeNumber(nav.current_stage.task_total) }} 任务</span>
      </div>
      <div v-if="nav?.next_stage" class="stage-next">
        <span class="stage-label">下一阶段</span>
        <span class="stage-name next">{{ nav.next_stage.name }}</span>
      </div>
    </div>

    <!-- 阶段路线条（横向滚动） -->
    <div v-if="nav?.stages?.length" class="timeline-wrapper">
      <StageTimeline
        :stages="nav.stages"
        :current-stage-id="nav?.current_stage?.id"
        @select="onStageSelect"
      />
    </div>
    <el-empty v-else description="暂无阶段数据" :image-size="60" />

    <!-- 下一阶段准备事项（类型保护：仅数组才渲染） -->
    <div v-if="prepareItems.length" class="prepare-items">
      <div class="prepare-title">下一阶段「{{ nav.next_stage.name }}」提前准备</div>
      <div class="prepare-grid">
        <div v-for="item in prepareItems" :key="item.category" class="prepare-group">
          <div class="prepare-category">{{ item.category }}</div>
          <div v-for="i in (item.items || [])" :key="i" class="prepare-item">{{ i }}</div>
        </div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'
import StageTimeline from '@/components/StageTimeline.vue'
import { safeNumber } from '@/utils/format'

const props = defineProps({
  nav: { type: Object, default: null },
  projectId: { type: [String, Number], required: true },
})

const emit = defineEmits(['navigate'])

// prepare_items 类型保护：后端可能返回字符串/null/undefined，统一按空数组处理
const prepareItems = computed(() => {
  const raw = props.nav?.next_stage?.prepare_items
  return Array.isArray(raw) ? raw : []
})

function onStageSelect(stage) {
  emit('navigate', { path: '/plan', query: { stage_id: stage.id, project_id: props.projectId } })
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.stage-nav-card {
  .card-header-flex {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .stage-overview {
    display: flex;
    gap: $spacing-6;
    flex-wrap: wrap;
    margin-bottom: $spacing-3;

    .stage-current,
    .stage-next {
      display: flex;
      flex-direction: column;
      gap: 2px;

      .stage-label {
        font-size: $font-size-xs;
        color: $color-text-secondary;
      }

      .stage-name {
        font-size: $font-size-lg;
        font-weight: 700;

        &.next {
          color: $color-warning;
        }
      }

      .stage-progress {
        font-size: $font-size-lg;
        font-weight: 700;
      }

      .stage-task {
        font-size: $font-size-xs;
        color: $color-text-secondary;
      }
    }

    @include respond-to(mobile) {
      gap: $spacing-4;
    }
  }

  .timeline-wrapper {
    padding: $spacing-2 0;
  }

  .prepare-items {
    margin-top: $spacing-3;
    padding: $spacing-3;
    background: $color-bg-secondary;
    border-radius: $radius;
    border-left: 3px solid $color-warning;

    .prepare-title {
      font-size: $font-size-sm;
      font-weight: 600;
      margin-bottom: $spacing-2;
      color: $color-warning;
    }

    .prepare-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: $spacing-3;

      @include respond-to(mobile) {
        grid-template-columns: 1fr;
      }

      .prepare-group {
        .prepare-category {
          font-size: $font-size-xs;
          font-weight: 600;
          color: $color-primary;
          margin-bottom: $spacing-1;
        }

        .prepare-item {
          font-size: $font-size-xs;
          color: $color-text-secondary;
          padding: 2px 0;
        }
      }
    }
  }
}
</style>
