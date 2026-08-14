<template>
  <el-dialog
    v-model="visible"
    :title="`📖 ${task?.name || '任务'} — 相关知识`"
    width="500px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <!-- 加载中 -->
    <div v-if="loading" class="dialog-loading">
      <el-skeleton :rows="3" animated />
    </div>

    <!-- 内容 -->
    <div v-else-if="task">
      <!-- 验收标准 -->
      <div v-if="task.acceptance_criteria" class="criteria-box">
        <strong>验收标准：</strong>{{ task.acceptance_criteria }}
      </div>

      <!-- 知识列表 -->
      <div v-if="knowledgeList.length > 0" class="knowledge-list">
        <div
          v-for="(n, idx) in knowledgeList"
          :key="idx"
          class="knowledge-item"
        >
          <span class="risk-icon">{{ riskIcon(n.risk) }}</span>
          <div class="knowledge-content">
            <div class="knowledge-title">{{ n.title }}</div>
            <div class="knowledge-meta">
              {{ n.category || '' }}
              <template v-if="n.source_level"> · 可信度 {{ n.source_level }}</template>
              <template v-if="n.question_tags && n.question_tags.length > 0">
                · {{ n.question_tags.join('、') }}
              </template>
            </div>
          </div>
        </div>
      </div>
      <div v-else class="empty-hint">暂无相关知识</div>
    </div>

    <!-- 加载失败 -->
    <div v-else class="dialog-loading">
      <el-empty description="加载失败" />
    </div>

    <template #footer>
      <el-button @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { taskApi } from '@/api/task'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  taskId: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

const visible = ref(props.modelValue)
const loading = ref(false)
const task = ref(null)

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.taskId) {
    loadTask()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

async function loadTask() {
  loading.value = true
  task.value = null
  try {
    task.value = await taskApi.getTask(props.taskId)
  } catch {
    task.value = null
  } finally {
    loading.value = false
  }
}

const knowledgeList = computed(() => {
  const kn = task.value?.related_knowledge
  return Array.isArray(kn) ? kn : []
})

function riskIcon(risk) {
  if (risk === '高') return '🔴'
  if (risk === '中') return '🟡'
  return '🟢'
}

function onClose() {
  emit('update:modelValue', false)
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.dialog-loading {
  padding: $spacing-6 $spacing-4;
  text-align: center;
}

.criteria-box {
  margin-bottom: $spacing-3;
  padding: $spacing-2;
  background: $color-bg-secondary;
  border-radius: $radius-sm;
  font-size: $font-size-sm;
}

.knowledge-list {
  display: flex;
  flex-direction: column;
}

.knowledge-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 8px 0;
  border-bottom: 1px solid $color-border;

  .risk-icon { flex-shrink: 0; }
  .knowledge-content { flex: 1; min-width: 0; }
  .knowledge-title { font-weight: 600; }
  .knowledge-meta {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-top: 2px;
  }
}

.empty-hint {
  color: $color-text-secondary;
  text-align: center;
  padding: $spacing-4;
}

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
