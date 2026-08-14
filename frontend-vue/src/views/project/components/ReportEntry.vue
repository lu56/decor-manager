<template>
  <el-card v-if="hasReport" class="report-entry" shadow="never">
    <template #header>
      <div class="card-header-flex">
        <span>装修总结报告</span>
        <el-button text size="small" @click="$emit('navigate')">查看完整报告</el-button>
      </div>
    </template>
    <div class="report-stats">
      <div class="report-stat">
        <div class="report-label">装修天数</div>
        <div class="report-value primary">{{ days }} 天</div>
      </div>
      <div class="report-stat">
        <div class="report-label">总费用</div>
        <div class="report-value warning">{{ formatMoney(totalAmount) }}</div>
      </div>
      <div class="report-stat">
        <div class="report-label">经验总结</div>
        <div class="report-value success">{{ experienceCount }} 条</div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'
import { safeNumber, formatMoney } from '@/utils/format'

const props = defineProps({
  report: { type: Object, default: null },
})

defineEmits(['navigate'])

const days = computed(() => safeNumber(props.report?.duration?.days))
const totalAmount = computed(() => safeNumber(props.report?.expense?.total_amount))
const experienceCount = computed(() => safeNumber(props.report?.experience?.length))

const hasReport = computed(() => {
  return props.report && (days.value > 0 || totalAmount.value > 0 || experienceCount.value > 0)
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.report-entry {
  .card-header-flex {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .report-stats {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: $spacing-4;
    text-align: center;

    @include respond-to(mini) {
      grid-template-columns: 1fr;
      gap: $spacing-2;
    }

    .report-stat {
      .report-label {
        font-size: $font-size-xs;
        color: $color-text-secondary;
      }

      .report-value {
        font-size: $font-size-xl;
        font-weight: 700;
        margin-top: $spacing-1;

        &.primary { color: $color-primary; }
        &.warning { color: $color-warning; }
        &.success { color: $color-success; }
      }
    }
  }
}
</style>
