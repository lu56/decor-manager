<template>
  <el-card class="stage-table-card" shadow="never">
    <template #header>阶段列表（{{ stages.length }}个阶段）</template>
    <el-table :data="stages" stripe size="small" :row-class-name="rowClassName" @row-click="onRowClick">
      <el-table-column type="index" label="序号" width="60" />
      <el-table-column prop="name" label="阶段名称" min-width="120" show-overflow-tooltip />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <StatusBadge :status="row.status" :status-map="STAGE_STATUS" />
        </template>
      </el-table-column>
      <el-table-column label="任务完成" width="120">
        <template #default="{ row }">
          {{ safeNumber(row.task_completed) }} / {{ safeNumber(row.task_total) }}
        </template>
      </el-table-column>
      <el-table-column label="完成率" width="180">
        <template #default="{ row }">
          <el-progress :percentage="rowProgress(row)" :stroke-width="6" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" fixed="right">
        <template #default>
          <el-button text size="small">详情</el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-card>
</template>

<script setup>
import StatusBadge from '@/components/StatusBadge.vue'
import { STAGE_STATUS } from '@/utils/constants'
import { safeNumber } from '@/utils/format'

const props = defineProps({
  stages: { type: Array, default: () => [] },
  projectId: { type: [String, Number], required: true },
})

const emit = defineEmits(['navigate'])

function rowClassName() {
  return 'cursor-pointer'
}

function rowProgress(row) {
  const total = safeNumber(row.task_total)
  const completed = safeNumber(row.task_completed)
  return total > 0 ? Math.round((completed / total) * 100) : 0
}

function onRowClick(row) {
  emit('navigate', { path: '/plan', query: { stage_id: row.id, project_id: props.projectId } })
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.stage-table-card {
  :deep(.el-table) {
    .cursor-pointer {
      cursor: pointer;
    }
  }
}
</style>
