<template>
  <el-card
    shadow="hover"
    :class="['stat-card', { 'has-click': clickable }]"
    @click="clickable && $emit('click')"
  >
    <div class="stat-label">{{ label }}</div>
    <div class="stat-value" :style="{ color }">{{ value }}</div>
    <div v-if="subtext" class="stat-subtext">{{ subtext }}</div>
  </el-card>
</template>

<script setup>
defineProps({
  label: { type: String, default: '' },
  value: { type: [String, Number], default: '' },
  color: { type: String, default: '' },
  subtext: { type: String, default: '' },
  clickable: { type: Boolean, default: false },
})
defineEmits(['click'])
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.stat-card {
  transition: box-shadow 0.2s;
  cursor: default;

  &.has-click {
    cursor: pointer;
    &:hover { box-shadow: $shadow-md; }
  }

  .stat-label {
    font-size: $font-size-sm;
    color: $color-text-secondary;
    margin-bottom: $spacing-1;
  }

  .stat-value {
    font-size: $font-size-2xl;
    font-weight: 700;
    line-height: 1.2;
  }

  .stat-subtext {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-top: $spacing-1;
  }
}
</style>
