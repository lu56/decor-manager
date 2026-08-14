<template>
  <el-dialog
    v-model="visible"
    title="问题详情"
    width="600px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <!-- 加载中 -->
    <div v-if="loading" class="dialog-loading">
      <el-skeleton :rows="5" animated />
    </div>

    <!-- 加载失败 -->
    <div v-else-if="!issue" class="dialog-loading">
      <el-empty description="加载失败" />
    </div>

    <!-- 详情内容 -->
    <div v-else class="issue-detail-body">
      <!-- 基础信息网格 -->
      <div class="info-grid">
        <div class="info-item">
          <div class="info-label">标题</div>
          <div class="info-value">{{ issue.title }}</div>
        </div>
        <div class="info-item">
          <div class="info-label">状态</div>
          <div class="info-value">
            <StatusBadge :status="issue.status" :status-map="ISSUE_STATUS" />
          </div>
        </div>
        <div class="info-item">
          <div class="info-label">严重度</div>
          <div class="info-value">
            <el-tag :type="severityInfo.type" size="small" effect="light">{{ severityInfo.text }}</el-tag>
          </div>
        </div>
        <div class="info-item">
          <div class="info-label">类型</div>
          <div class="info-value">{{ ISSUE_TYPES[issue.issue_type] || issue.issue_type }}</div>
        </div>
        <div class="info-item">
          <div class="info-label">发现人</div>
          <div class="info-value">{{ issue.discovered_by || '-' }}</div>
        </div>
        <div class="info-item">
          <div class="info-label">创建时间</div>
          <div class="info-value">{{ formatDateTime(issue.created_at) }}</div>
        </div>
      </div>

      <!-- 描述 -->
      <div v-if="issue.description" class="detail-block">
        <div class="block-label">描述</div>
        <div class="block-content">{{ issue.description }}</div>
      </div>

      <!-- 整改计划 -->
      <div v-if="issue.rectification_plan" class="detail-block">
        <div class="block-label">整改计划</div>
        <div class="block-content">{{ issue.rectification_plan }}</div>
      </div>

      <!-- 整改负责人 -->
      <div v-if="issue.responsible_person" class="detail-block">
        <div class="block-label">整改负责人</div>
        <div class="block-content">{{ issue.responsible_person }}</div>
      </div>

      <!-- 状态时间线 -->
      <div class="detail-block">
        <div class="block-label">状态时间线</div>
        <div class="issue-timeline">
          <div
            v-for="(s, idx) in statusFlow"
            :key="idx"
            class="tl-item"
            :class="tlItemClass(idx)"
          >
            <div :class="['tl-dot', tlDotClass(idx)]"></div>
            <div class="tl-content">
              <div :class="{ 'tl-current': isCurrent(idx) }">{{ s.label }}</div>
              <div v-if="getStatusTime(s.key)" class="tl-time">{{ formatDateTime(getStatusTime(s.key)) }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- 相关知识 -->
      <div v-if="knowledgeList.length > 0" class="detail-block">
        <div class="block-label">📖 相关知识（可能原因与处理建议）</div>
        <div class="knowledge-list">
          <div v-for="(n, idx) in knowledgeList" :key="idx" class="knowledge-item">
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
      </div>
    </div>

    <template #footer>
      <el-button @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { issueApi } from '@/api/issue'
import { ISSUE_STATUS, ISSUE_SEVERITY, ISSUE_TYPES } from '@/utils/constants'
import { formatDateTime } from '@/utils/format'
import StatusBadge from '@/components/StatusBadge.vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  issueId: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

const visible = ref(props.modelValue)
const loading = ref(false)
const issue = ref(null)

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.issueId) {
    loadIssue()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

async function loadIssue() {
  loading.value = true
  issue.value = null
  try {
    issue.value = await issueApi.getIssue(props.issueId)
  } catch {
    issue.value = null
  } finally {
    loading.value = false
  }
}

// 状态时间线
const statusFlow = [
  { key: 'created', label: '创建', status: 'always' },
  { key: 'pending', label: '待处理', status: 'pending' },
  { key: 'in_rework', label: '整改中', status: 'in_rework' },
  { key: 'pending_review', label: '待复核', status: 'pending_review' },
  { key: 'closed', label: '已关闭', status: 'closed' },
]

const currentIdx = computed(() => {
  if (!issue.value) return -1
  return statusFlow.findIndex(s => s.status === issue.value.status)
})

function tlItemClass(idx) {
  if (currentIdx.value >= 0 && idx <= currentIdx.value) return 'tl-done'
  return 'tl-pending'
}

function tlDotClass(idx) {
  if (idx === 0) return 'dot-done'
  if (currentIdx.value >= 0 && idx <= currentIdx.value) return 'dot-done'
  if (idx === currentIdx.value) return 'dot-current'
  return 'dot-pending'
}

function isCurrent(idx) {
  return idx === currentIdx.value
}

function getStatusTime(stage) {
  if (!issue.value) return null
  const map = {
    created: issue.value.created_at,
    pending: issue.value.created_at,
    in_rework: issue.value.assigned_at || issue.value.in_rework_at,
    pending_review: issue.value.submitted_at || issue.value.pending_review_at,
    closed: issue.value.closed_at,
  }
  return map[stage] || null
}

// 严重度
const severityInfo = computed(() => {
  const s = issue.value?.severity
  return ISSUE_SEVERITY[s] || { text: s || '-', type: 'info' }
})

// 相关知识
const knowledgeList = computed(() => {
  const kn = issue.value?.related_knowledge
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

.issue-detail-body {
  display: flex;
  flex-direction: column;
  gap: $spacing-4;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: $spacing-3;

  @include respond-to(mini) {
    grid-template-columns: 1fr;
  }
}

.info-item {
  .info-label { font-size: $font-size-xs; color: $color-text-secondary; }
  .info-value { font-weight: 600; margin-top: 2px; }
}

.detail-block {
  .block-label {
    font-size: $font-size-sm;
    color: $color-text-secondary;
    margin-bottom: $spacing-1;
  }
  .block-content { font-size: $font-size; }
}

// 时间线
.issue-timeline {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.tl-item {
  display: flex;
  align-items: flex-start;
  gap: $spacing-2;

  .tl-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    flex-shrink: 0;
    margin-top: 4px;

    &.dot-done { background: $color-success; }
    &.dot-current { background: $color-primary; box-shadow: 0 0 0 3px rgba(47, 111, 237, 0.2); }
    &.dot-pending { background: $color-border; }
  }

  .tl-content {
    .tl-current { font-weight: 600; }
    .tl-time { font-size: 12px; color: $color-text-secondary; }
  }

  &.tl-pending .tl-content { color: $color-text-secondary; }
}

// 知识列表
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

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
