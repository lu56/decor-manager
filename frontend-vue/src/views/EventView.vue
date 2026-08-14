<template>
  <div class="event-page">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-wrapper">
      <el-skeleton :rows="6" animated />
    </div>

    <!-- 错误状态 -->
    <EmptyState
      v-else-if="error"
      mode="error"
      icon="⚠️"
      title="加载失败"
      :description="error"
      action-text="刷新重试"
      @action="loadData"
    />

    <!-- 缺少参数 -->
    <EmptyState
      v-else-if="!projectId"
      mode="error"
      icon="⚠️"
      title="缺少项目参数"
      description="请从项目详情页进入事件档案"
      action-text="返回首页"
      @action="router.push('/home')"
    />

    <!-- 正常渲染 -->
    <template v-else>
      <!-- 面包屑 -->
      <el-breadcrumb separator="/" class="page-breadcrumb">
        <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: `/project/${projectId}` }">{{ projectName || '项目详情' }}</el-breadcrumb-item>
        <el-breadcrumb-item>事件档案</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 筛选+操作栏 -->
      <el-card shadow="never" class="toolbar-card">
        <div class="toolbar-row">
          <div class="filter-chips">
            <el-radio-group v-model="filterType" size="small" @change="loadEvents">
              <el-radio-button value="">全部</el-radio-button>
              <el-radio-button
                v-for="t in EVENT_TYPES"
                :key="t.key"
                :value="t.key"
              >{{ t.icon }} {{ t.label }}</el-radio-button>
            </el-radio-group>
          </div>
          <el-button type="primary" size="small" @click="showCreate">➕ 新建事件</el-button>
        </div>
        <div class="count-text">共 {{ events.length }} 个事件</div>
      </el-card>

      <!-- 时间线 -->
      <div v-if="events.length > 0" class="timeline">
        <div
          v-for="ev in events"
          :key="ev.id"
          :ref="el => setEventRef(el, ev.id)"
          class="event-card"
          :class="{ highlight: highlightId === ev.id }"
          @click="showDetail(ev.id)"
        >
          <div class="event-date">
            <span class="event-date-day">{{ getDateDay(ev.event_time) }}</span>
            <span class="event-date-month">{{ getDateMonth(ev.event_time) }}</span>
          </div>
          <div class="event-body">
            <div class="event-header">
              <StatusBadge :status="ev.event_type" :status-map="eventTypeMap" />
              <span class="event-title">{{ ev.title }}</span>
              <StatusBadge
                v-if="ev.source && ev.source !== 'manual'"
                :status="ev.source"
                :status-map="EVENT_SOURCE_MAP"
              />
            </div>
            <p v-if="ev.description" class="event-desc">{{ ev.description }}</p>
            <div class="event-meta">
              <span v-if="safeNumber(ev.image_count) > 0" class="meta-item">📷 {{ ev.image_count }} 张</span>
              <span v-if="safeNumber(ev.material_count) > 0" class="meta-item">🧱 {{ ev.material_count }} 项</span>
              <span v-if="safeNumber(ev.expense_count) > 0" class="meta-item">💰 {{ ev.expense_count }} 笔</span>
              <span class="meta-time">{{ formatDateTime(ev.event_time) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 空数据 -->
      <EmptyState
        v-else
        mode="empty"
        icon="📋"
        title="暂无事件记录"
        description="点击「新建事件」添加装修过程中的重要节点"
        action-text="新建事件"
        @action="showCreate"
      />

      <!-- 弹窗 -->
      <EventDialog
        v-model="dialogVisible"
        :edit-id="editId"
        :project-id="projectId"
        @saved="onSaved"
      />
      <EventDetailDialog
        v-model="detailVisible"
        :event-id="detailId"
        :project-id="projectId"
        @edit="onDetailEdit"
        @deleted="onSaved"
      />
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { eventApi } from '@/api/event'
import { projectApi } from '@/api/project'
import { EVENT_TYPES, EVENT_SOURCE_MAP } from '@/utils/constants'
import { safeNumber, formatDateTime, formatDate } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import EventDialog from '@/components/EventDialog.vue'
import EventDetailDialog from '@/components/EventDetailDialog.vue'

const route = useRoute()
const router = useRouter()

const projectId = computed(() => route.query.project_id || route.query.id || '')
const highlightId = computed(() => route.query.highlight || '')

const loading = ref(true)
const error = ref('')
const projectName = ref('')
const events = ref([])
const filterType = ref('')

// 弹窗
const dialogVisible = ref(false)
const editId = ref('')
const detailVisible = ref(false)
const detailId = ref('')

// 事件类型映射
const eventTypeMap = computed(() => {
  const map = {}
  for (const t of EVENT_TYPES) {
    map[t.key] = { text: t.label, type: t.type }
  }
  return map
})

// 事件卡片 DOM 引用（用于 highlight 滚动）
const eventRefs = {}
function setEventRef(el, id) {
  if (el) eventRefs[id] = el
}

function getDateDay(dt) {
  const d = formatDate(dt)
  return d ? d.substring(8, 10) : '--'
}

function getDateMonth(dt) {
  const d = formatDate(dt)
  return d ? d.substring(0, 7) : '----'
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const project = await projectApi.get(projectId.value)
    if (!project) {
      error.value = '项目不存在或加载失败'
      return
    }
    projectName.value = project.name || ''
    await loadEvents()
  } catch (e) {
    error.value = '加载失败，请检查网络'
  } finally {
    loading.value = false
  }
}

async function loadEvents() {
  try {
    const params = {}
    if (filterType.value) params.event_type = filterType.value
    const data = await eventApi.list(projectId.value, params)
    events.value = data?.list || []
    // highlight 滚动
    if (highlightId.value) {
      await nextTick()
      setTimeout(() => {
        const target = eventRefs[highlightId.value]
        if (target) {
          target.scrollIntoView({ behavior: 'smooth', block: 'center' })
          setTimeout(() => {
            if (target) target.classList.remove('highlight')
          }, 3000)
        }
      }, 300)
    }
  } catch {
    events.value = []
  }
}

function showCreate() {
  editId.value = ''
  dialogVisible.value = true
}

function showDetail(id) {
  detailId.value = id
  detailVisible.value = true
}

function onDetailEdit(id) {
  editId.value = id
  dialogVisible.value = true
}

function onSaved() {
  loadEvents()
}

onMounted(() => {
  if (projectId.value) {
    loadData()
  } else {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.event-page {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.loading-wrapper {
  padding: $spacing-6;
}

.page-breadcrumb {
  margin-bottom: $spacing-2;
}

.toolbar-card {
  .toolbar-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: $spacing-2;

    @include respond-to(mobile) {
      flex-direction: column;
      align-items: stretch;
    }
  }

  .count-text {
    margin-top: $spacing-2;
    font-size: $font-size-sm;
    color: $color-text-secondary;
  }
}

.timeline {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.event-card {
  display: flex;
  gap: $spacing-3;
  padding: $spacing-3;
  background: $color-card;
  border-radius: $radius;
  border: 1px solid $color-border;
  cursor: pointer;
  transition: box-shadow 0.2s, border-color 0.2s;

  &:hover {
    box-shadow: $shadow-md;
    border-color: $color-primary;
  }

  &.highlight {
    border-color: $color-primary;
    box-shadow: 0 0 0 3px $color-primary;
  }
}

.event-date {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 48px;
  padding: $spacing-2;
  background: $color-bg-secondary;
  border-radius: $radius-sm;

  .event-date-day {
    font-size: $font-size-xl;
    font-weight: 700;
    color: $color-text;
  }

  .event-date-month {
    font-size: $font-size-xs;
    color: $color-text-secondary;
  }
}

.event-body {
  flex: 1;
  min-width: 0;
}

.event-header {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  flex-wrap: wrap;

  .event-title {
    font-weight: 600;
    font-size: $font-size;
  }
}

.event-desc {
  margin-top: $spacing-1;
  font-size: $font-size-sm;
  color: $color-text-secondary;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.event-meta {
  margin-top: $spacing-1;
  display: flex;
  gap: $spacing-2;
  flex-wrap: wrap;
  font-size: $font-size-xs;
  color: $color-text-secondary;

  .meta-time { margin-left: auto; }
}

@include respond-to(mini) {
  .event-card { padding: $spacing-2; }
  .event-date { min-width: 40px; }
}
</style>
