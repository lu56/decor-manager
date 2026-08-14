<template>
  <div class="stage-timeline">
    <div
      v-for="(stage, index) in stages"
      :key="stage.id"
      class="stage-node"
      :class="{
        active: stage.id === currentStageId,
        completed: stage.status === 'completed',
        'clickable': clickable,
      }"
      @click="clickable && $emit('select', stage)"
    >
      <!-- 连接线 -->
      <div v-if="index > 0" class="stage-connector" :class="{ completed: stages[index - 1].status === 'completed' }"></div>

      <!-- 节点圆点 -->
      <div class="stage-dot">
        <span v-if="stage.status === 'completed'" class="dot-check">✓</span>
        <span v-else>{{ index + 1 }}</span>
      </div>

      <!-- 节点标签 -->
      <div class="stage-label">{{ stage.name || stage.stage_name }}</div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  stages: { type: Array, default: () => [] },
  currentStageId: { type: [String, Number], default: null },
  clickable: { type: Boolean, default: true },
})
defineEmits(['select'])
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.stage-timeline {
  display: flex;
  align-items: flex-start;
  overflow-x: auto;
  padding: $spacing-4 0;
  gap: 0;

  .stage-node {
    display: flex;
    flex-direction: column;
    align-items: center;
    position: relative;
    min-width: 80px;

    .stage-connector {
      position: absolute;
      top: 16px;
      left: -50%;
      width: 100%;
      height: 2px;
      background: $color-border;

      &.completed { background: $color-success; }
    }

    .stage-dot {
      width: 32px;
      height: 32px;
      border-radius: 50%;
      border: 2px solid $color-border;
      background: $color-card;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: $font-size-sm;
      font-weight: 600;
      color: $color-text-secondary;
      z-index: 1;
      transition: all 0.2s;
    }

    &.completed .stage-dot {
      border-color: $color-success;
      background: $color-success;
      color: #fff;
    }

    &.active .stage-dot {
      border-color: $color-primary;
      background: $color-primary;
      color: #fff;
      box-shadow: 0 0 0 4px rgba($color-primary, 0.2);
    }

    .stage-label {
      margin-top: $spacing-2;
      font-size: $font-size-xs;
      color: $color-text-secondary;
      text-align: center;
      white-space: nowrap;
    }

    &.active .stage-label {
      color: $color-primary;
      font-weight: 600;
    }

    &.clickable {
      cursor: pointer;
      &:hover .stage-dot {
        transform: scale(1.1);
      }
    }
  }

  @include respond-to(mobile) {
    .stage-node { min-width: 60px; }
    .stage-label { font-size: 10px; }
  }
}
</style>
