<template>
  <el-dialog
    v-model="visible"
    :title="`📋 ${task?.name || '任务详情'}`"
    width="650px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <!-- 加载中 -->
    <div v-if="loading" class="dialog-loading">
      <el-skeleton :rows="6" animated />
    </div>

    <!-- 加载失败 -->
    <div v-else-if="!task" class="dialog-error">
      <el-empty description="加载失败" />
    </div>

    <!-- 任务详情内容 -->
    <div v-else class="task-detail-body">
      <!-- 分层1：核心状态 -->
      <div class="detail-section">
        <div class="status-highlight" :class="statusHighlightClass">
          <StatusBadge :status="task.status" :status-map="TASK_STATUS" />
          <el-tag
            v-if="task.acceptance_status"
            type="success"
            size="small"
            effect="light"
            style="margin-left: 8px"
          >验收通过</el-tag>
          <el-tag
            v-else-if="task.status === 'pending_inspection'"
            type="warning"
            size="small"
            effect="light"
            style="margin-left: 8px"
          >待验收</el-tag>
        </div>
        <div class="info-grid-3">
          <div class="info-cell">
            <span class="info-label">负责人</span>
            <div class="info-value">{{ task.responsible_person || '未指定' }}</div>
          </div>
          <div class="info-cell">
            <span class="info-label">计划开始</span>
            <div class="info-value">{{ formatDate(task.planned_start) || '-' }}</div>
          </div>
          <div class="info-cell">
            <span class="info-label">计划完成</span>
            <div class="info-value">{{ formatDate(task.planned_end) || '-' }}</div>
          </div>
        </div>
        <div v-if="task.completed_at" class="completed-time">
          ✅ 完成时间：{{ formatDate(task.completed_at) }}
        </div>
      </div>

      <!-- 分层2：资源统计 -->
      <div class="detail-section">
        <div class="stat-grid">
          <div
            class="stat-item"
            :class="{ clickable: task.image_count > 0 }"
            @click="task.image_count > 0 && goToGallery()"
          >
            <div class="stat-icon">📷</div>
            <div class="stat-num">{{ safeNumber(task.image_count) }}</div>
            <div class="stat-label">图片</div>
          </div>
          <div class="stat-item">
            <div class="stat-icon">📋</div>
            <div class="stat-num">{{ safeNumber(task.event_count) }}</div>
            <div class="stat-label">事件</div>
          </div>
          <div class="stat-item">
            <div class="stat-icon">💰</div>
            <div class="stat-num">{{ formatMoney(task.expense_amount) }}</div>
            <div class="stat-label">费用</div>
          </div>
          <div class="stat-item">
            <div class="stat-icon">📝</div>
            <div class="stat-num">{{ safeNumber(task.log_count) }}</div>
            <div class="stat-label">日志</div>
          </div>
        </div>
      </div>

      <!-- 分层3：执行记录 -->
      <div class="detail-section">
        <div class="section-title">📝 执行记录</div>
        <div v-if="executionRecords.length > 0" class="record-list">
          <div
            v-for="(r, idx) in executionRecords"
            :key="idx"
            class="record-item"
          >
            <span class="record-icon">📋</span>
            <div class="record-content">
              <div class="record-title">{{ r.title || '未命名事件' }}</div>
              <div class="record-meta">
                {{ formatDate(r.event_time) || '-' }} · {{ r.event_type || '' }}
                <template v-if="r.img_count > 0"> · 📷 {{ r.img_count }}</template>
                <template v-if="r.exp_amount > 0"> · 💰 ¥{{ Number(r.exp_amount).toLocaleString() }}</template>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="empty-hint">暂无执行记录</div>
      </div>

      <!-- 验收提醒（仅 pending_inspection） -->
      <div v-if="task.status === 'pending_inspection'" class="inspection-alert">
        <div class="alert-title">⚠️ 验收提醒</div>
        <div v-if="task.acceptance_criteria" class="alert-criteria">
          <strong>验收标准：</strong>{{ task.acceptance_criteria }}
        </div>
        <div v-if="knowledgeTips.length > 0" class="alert-tips">
          <div v-for="(n, idx) in knowledgeTips" :key="idx" class="tip-item">
            <span :class="riskDotClass(n.risk)">●</span>
            {{ n.title }}
          </div>
        </div>
        <div v-else class="empty-hint" style="font-size: 11px">暂无验收知识提醒</div>
        <el-button
          type="warning"
          size="small"
          style="margin-top: 8px"
          @click="goChecklist"
        >前往验收</el-button>
      </div>

      <!-- 知识快捷入口 -->
      <div v-if="knowledgeCount > 0" style="margin-top: 12px">
        <el-button
          type="primary"
          size="small"
          plain
          @click="$emit('show-knowledge')"
        >📖 {{ knowledgeCount }}条相关知识</el-button>
      </div>

      <!-- 分层4：完成检查 -->
      <div class="detail-section">
        <!-- 完成检查清单 -->
        <div v-if="checklist.length > 0" class="checklist-box">
          <div class="checklist-title">✅ 完成检查清单</div>
          <div class="checklist-hint">完成任务前请逐项确认：</div>
          <div
            v-for="(item, idx) in checklist"
            :key="idx"
            class="checklist-item"
          >
            <el-checkbox :model-value="false" disabled>
              <span class="check-label">{{ item.item }}</span>
            </el-checkbox>
            <div v-if="item.source_title" class="check-source">
              来源：{{ item.source_title }}
              <span :class="riskTextClass(item.risk)">[{{ item.risk || '' }}风险]</span>
            </div>
          </div>
        </div>

        <!-- 完成确认区域 -->
        <div class="confirm-box">
          <div class="confirm-title">🔍 完成确认</div>
          <div class="confirm-hint">以下为任务完成状态展示（仅供参考，不修改数据）：</div>
          <div class="confirm-item">
            <span class="confirm-icon">{{ isCompleted ? '✅' : '⬜' }}</span>
            <span :class="{ 'confirm-done': isCompleted }">任务已完成</span>
            <span class="confirm-hint-right">{{ isCompleted ? '已完成' : '未完成' }}</span>
          </div>
          <div class="confirm-item">
            <span class="confirm-icon">{{ hasImages ? '✅' : '⬜' }}</span>
            <span :class="{ 'confirm-done': hasImages }">已上传照片</span>
            <span class="confirm-hint-right">{{ hasImages ? safeNumber(task.image_count) + ' 张' : '无照片' }}</span>
          </div>
          <div class="confirm-item">
            <span class="confirm-icon">{{ hasExpense ? '✅' : '⬜' }}</span>
            <span :class="{ 'confirm-done': hasExpense }">已记录费用</span>
            <span class="confirm-hint-right">{{ hasExpense ? formatMoney(task.expense_amount) : '无费用' }}</span>
          </div>
          <div class="confirm-item">
            <span class="confirm-icon">{{ needInspection ? '✅' : '⬜' }}</span>
            <span :class="{ 'confirm-done': needInspection }">需要验收</span>
            <span class="confirm-hint-right">{{ needInspection ? '待验收' : (task.acceptance_status ? '已通过' : '无需验收') }}</span>
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <el-button @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { taskApi } from '@/api/task'
import { TASK_STATUS } from '@/utils/constants'
import { safeNumber, formatMoney, formatDate } from '@/utils/format'
import StatusBadge from '@/components/StatusBadge.vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  taskId: { type: String, default: '' },
  projectId: { type: String, default: '' },
  stageId: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'show-knowledge'])

const router = useRouter()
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

// 执行记录
const executionRecords = computed(() => {
  const records = task.value?.execution_records
  return Array.isArray(records) ? records : []
})

// 知识列表（前3条用于验收提醒）
const knowledgeTips = computed(() => {
  const kn = task.value?.related_knowledge
  return Array.isArray(kn) ? kn.slice(0, 3) : []
})

const knowledgeCount = computed(() => {
  const kn = task.value?.related_knowledge
  return Array.isArray(kn) ? kn.length : 0
})

// 完成检查清单
const checklist = computed(() => {
  const cl = task.value?.completion_checklist
  return Array.isArray(cl) ? cl : []
})

// 完成确认
const isCompleted = computed(() => task.value?.status === 'completed')
const hasImages = computed(() => safeNumber(task.value?.image_count) > 0)
const hasExpense = computed(() => safeNumber(task.value?.expense_amount) > 0)
const needInspection = computed(() => {
  if (!task.value) return false
  return task.value.status === 'pending_inspection' ||
    (task.value.acceptance_criteria && !task.value.acceptance_status && task.value.status === 'completed')
})

// 状态高亮 class
const statusHighlightClass = computed(() => {
  if (!task.value) return ''
  const s = task.value.status
  if (s === 'completed') return 'highlight-completed'
  if (s === 'in_progress') return 'highlight-progress'
  if (s === 'pending_inspection') return 'highlight-pending'
  return 'highlight-default'
})

function riskDotClass(risk) {
  if (risk === '高') return 'risk-high'
  if (risk === '中') return 'risk-medium'
  return 'risk-low'
}

function riskTextClass(risk) {
  if (risk === '高') return 'risk-text-high'
  if (risk === '中') return 'risk-text-medium'
  return 'risk-text-low'
}

function goChecklist() {
  visible.value = false
  router.push({
    path: '/checklist',
    query: { task_id: props.taskId, project_id: props.projectId, stage_id: props.stageId },
  })
}

function goToGallery() {
  visible.value = false
  router.push({ path: '/gallery', query: { id: props.projectId, task_id: props.taskId } })
}

function onClose() {
  emit('update:modelValue', false)
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.dialog-loading, .dialog-error {
  padding: $spacing-6 $spacing-4;
  text-align: center;
}

.task-detail-body {
  display: flex;
  flex-direction: column;
  gap: $spacing-4;
}

.detail-section {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.status-highlight {
  padding: $spacing-3 $spacing-4;
  border-radius: $radius;
  display: flex;
  align-items: center;

  &.highlight-completed { background: $color-success-light; }
  &.highlight-progress { background: $color-warning-light; }
  &.highlight-pending { background: #e0f2fe; }
  &.highlight-default { background: $color-bg-secondary; }
}

.info-grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: $spacing-3;

  @include respond-to(mini) {
    grid-template-columns: 1fr;
  }
}

.info-cell {
  .info-label { font-size: $font-size-xs; color: $color-text-secondary; }
  .info-value { font-weight: 600; margin-top: 2px; }
}

.completed-time {
  font-size: $font-size-sm;
  color: $color-success;
  font-weight: 600;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: $spacing-2;
  text-align: center;

  @include respond-to(mini) {
    grid-template-columns: repeat(2, 1fr);
  }
}

.stat-item {
  padding: $spacing-2;
  border-radius: $radius-sm;
  background: $color-bg-secondary;

  &.clickable { cursor: pointer; &:hover { background: $color-primary-light; } }

  .stat-icon { font-size: $font-size-lg; }
  .stat-num { font-weight: 700; font-size: $font-size-sm; }
  .stat-label { font-size: $font-size-xs; color: $color-text-secondary; }
}

.section-title {
  font-size: $font-size-sm;
  font-weight: 600;
  color: $color-text;
}

.record-list {
  display: flex;
  flex-direction: column;
}

.record-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid $color-border;

  .record-icon { color: $color-primary; font-size: 14px; flex-shrink: 0; }
  .record-content { flex: 1; min-width: 0; }
  .record-title { font-weight: 600; font-size: $font-size-sm; }
  .record-meta { font-size: $font-size-xs; color: $color-text-secondary; margin-top: 2px; }
}

.empty-hint {
  color: $color-text-secondary;
  text-align: center;
  padding: $spacing-3;
  font-size: $font-size-sm;
}

.inspection-alert {
  padding: $spacing-3;
  background: $color-warning-light;
  border-left: 3px solid $color-warning;
  border-radius: 0 $radius $radius 0;

  .alert-title { font-size: $font-size-sm; font-weight: 600; color: $color-warning; margin-bottom: $spacing-1; }
  .alert-criteria { font-size: $font-size-xs; color: $color-text-secondary; margin-bottom: $spacing-2; }
}

.alert-tips {
  .tip-item { padding: 4px 0; font-size: $font-size-xs; }
}

.risk-high { color: $color-danger; }
.risk-medium { color: $color-warning; }
.risk-low { color: $color-success; }
.risk-text-high { color: $color-danger; }
.risk-text-medium { color: $color-warning; }
.risk-text-low { color: $color-success; }

.checklist-box, .confirm-box {
  padding: $spacing-3;
  background: $color-bg-secondary;
  border-radius: $radius;
}

.checklist-title, .confirm-title {
  font-size: $font-size-sm;
  font-weight: 600;
  color: $color-primary;
  margin-bottom: $spacing-1;
}

.checklist-hint, .confirm-hint {
  font-size: $font-size-xs;
  color: $color-text-secondary;
  margin-bottom: $spacing-2;
}

.checklist-item {
  padding: 6px 0;

  .check-label { font-size: $font-size-sm; font-weight: 600; }
  .check-source { font-size: $font-size-xs; color: $color-text-secondary; margin-top: 2px; margin-left: 24px; }
}

.confirm-item {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  padding: $spacing-1 0;

  .confirm-icon { font-size: 16px; }
  .confirm-done { color: $color-success; }
  .confirm-hint-right { color: $color-text-secondary; font-size: $font-size-xs; margin-left: auto; }
}

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
