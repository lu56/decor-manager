<template>
  <el-dialog
    v-model="visible"
    title="问题详情"
    width="640px"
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
      <!-- 标题 -->
      <div class="issue-title-row">
        <span class="issue-title">{{ issue.title }}</span>
      </div>

      <!-- 基础信息标签行 -->
      <div class="meta-tags">
        <el-tag :type="severityInfo.type" size="small" effect="light">{{ severityInfo.text }}</el-tag>
        <el-tag size="small" effect="plain">{{ ISSUE_TYPES[issue.issue_type] || issue.issue_type }}</el-tag>
        <StatusBadge :status="issue.status" :status-map="ISSUE_STATUS" />
        <span v-if="issue.discovered_by" class="meta-text">发现人: {{ issue.discovered_by }}</span>
      </div>

      <!-- 描述 -->
      <div v-if="issue.description" class="detail-block">
        <div class="block-label">📋 问题描述</div>
        <div class="block-content">{{ issue.description }}</div>
      </div>

      <!-- 整改计划 -->
      <div v-if="issue.rectification_plan" class="detail-block">
        <div class="block-label">🔧 整改计划</div>
        <div class="block-content">{{ issue.rectification_plan }}</div>
      </div>

      <!-- 整改负责人 -->
      <div v-if="issue.responsible_person" class="detail-block">
        <div class="block-label">👤 整改负责人</div>
        <div class="block-content">{{ issue.responsible_person }}</div>
      </div>

      <!-- 状态时间线 -->
      <div class="detail-block">
        <div class="block-label">📍 状态流转</div>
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

      <!-- 知识分析（按分类分组展示） -->
      <div v-if="knowledgeCategories.length > 0" class="detail-block">
        <div class="block-label">📖 知识分析 <span class="block-count">共 {{ knowledgeTotal }} 条</span></div>
        <div class="knowledge-sections">
          <div
            v-for="(cat, ci) in knowledgeCategories"
            :key="ci"
            class="knowledge-section"
          >
            <div class="ks-header" @click="toggleSection(ci)">
              <span class="ks-arrow" :class="{ expanded: expandedSections[ci] }">▶</span>
              <span class="ks-title">{{ cat.category }}</span>
              <span class="ks-count">{{ cat.nodes.length }} 条</span>
            </div>
            <div v-if="expandedSections[ci]" class="ks-body">
              <div v-for="(n, ni) in cat.nodes" :key="ni" class="knowledge-item">
                <span class="risk-icon">{{ riskIcon(n.risk) }}</span>
                <div class="knowledge-content">
                  <div class="knowledge-title">{{ n.title }}</div>
                  <div class="knowledge-meta">
                    <template v-if="n.source_level">可信度 {{ n.source_level }}</template>
                    <template v-if="n.question_tags && n.question_tags.length > 0">
                      {{ n.source_level ? ' · ' : '' }}{{ n.question_tags.join('、') }}
                    </template>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 关联知识（兼容旧版扁平列表，当 knowledge_analysis 为空时回退） -->
      <div v-else-if="knowledgeList.length > 0" class="detail-block">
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
import { ref, computed, watch, reactive } from 'vue'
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
const expandedSections = reactive({})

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
    // 默认展开第一个知识分类
    if (knowledgeCategories.value.length > 0) {
      expandedSections[0] = true
    }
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

// D13.1: 知识分析（按分类分组）
const knowledgeCategories = computed(() => {
  const ka = issue.value?.knowledge_analysis
  return (ka && Array.isArray(ka.categories)) ? ka.categories : []
})

const knowledgeTotal = computed(() => {
  const ka = issue.value?.knowledge_analysis
  return ka?.total || 0
})

// 兼容旧版：扁平知识列表
const knowledgeList = computed(() => {
  const kn = issue.value?.related_knowledge
  return Array.isArray(kn) ? kn : []
})

function toggleSection(idx) {
  expandedSections[idx] = !expandedSections[idx]
}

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
  gap: $spacing-3;
}

.issue-title-row {
  .issue-title {
    font-size: $font-size-lg;
    font-weight: 700;
  }
}

.meta-tags {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  flex-wrap: wrap;

  .meta-text {
    font-size: $font-size-sm;
    color: $color-text-secondary;
  }
}

.detail-block {
  .block-label {
    font-size: $font-size-sm;
    font-weight: 600;
    color: $color-text-secondary;
    margin-bottom: $spacing-1;

    .block-count {
      font-weight: 400;
      color: $color-text-secondary;
      font-size: $font-size-xs;
      margin-left: $spacing-1;
    }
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

// 知识分析分区
.knowledge-sections {
  display: flex;
  flex-direction: column;
  gap: $spacing-1;
}

.knowledge-section {
  border: 1px solid $color-border;
  border-radius: $radius-sm;
  overflow: hidden;

  .ks-header {
    display: flex;
    align-items: center;
    gap: $spacing-1;
    padding: $spacing-1 $spacing-2;
    background: $color-bg-secondary;
    cursor: pointer;
    user-select: none;

    .ks-arrow {
      font-size: 10px;
      transition: transform 0.2s;
      color: $color-text-secondary;

      &.expanded { transform: rotate(90deg); }
    }

    .ks-title {
      font-size: $font-size-sm;
      font-weight: 600;
      flex: 1;
    }

    .ks-count {
      font-size: $font-size-xs;
      color: $color-text-secondary;
    }
  }

  .ks-body {
    padding: $spacing-1 $spacing-2;
  }
}

// 知识列表
.knowledge-list, .ks-body {
  display: flex;
  flex-direction: column;
}

.knowledge-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 8px 0;
  border-bottom: 1px solid $color-border;

  &:last-child { border-bottom: none; }

  .risk-icon { flex-shrink: 0; }
  .knowledge-content { flex: 1; min-width: 0; }
  .knowledge-title { font-weight: 600; font-size: $font-size-sm; }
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
