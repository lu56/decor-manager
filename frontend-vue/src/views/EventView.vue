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
      title="请先选择项目"
      description="请从首页选择一个装修项目"
      action-text="返回首页"
      @action="router.push('/home')"
    />

    <!-- 正常渲染 -->
    <template v-else>
      <!-- 面包屑 -->
      <el-breadcrumb separator="/" class="page-breadcrumb">
        <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: `/project/${projectId}` }">{{ projectName || '项目详情' }}</el-breadcrumb-item>
        <el-breadcrumb-item>装修时间线</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 统计条 + 筛选 -->
      <el-card shadow="never" class="toolbar-card">
        <!-- 统计条 -->
        <div v-if="stats" class="stats-bar">
          <div class="stat-chip">
            <span class="stat-num">{{ statsTotal }}</span>
            <span class="stat-label">条事件</span>
          </div>
          <div class="stat-chip">
            <span class="stat-icon">📷</span>
            <span class="stat-num">{{ stats.images }}</span>
            <span class="stat-label">张图片</span>
          </div>
          <div class="stat-chip">
            <span class="stat-icon">🧱</span>
            <span class="stat-num">{{ stats.materials }}</span>
            <span class="stat-label">项材料</span>
          </div>
          <div class="stat-chip">
            <span class="stat-icon">💰</span>
            <span class="stat-num">{{ stats.expenses }}</span>
            <span class="stat-label">笔费用</span>
          </div>
          <div class="stat-chip">
            <span class="stat-icon">🤖</span>
            <span class="stat-num">{{ stats.auto_count }}</span>
            <span class="stat-label">自动</span>
          </div>
          <div class="stat-chip">
            <span class="stat-icon">✋</span>
            <span class="stat-num">{{ stats.manual_count }}</span>
            <span class="stat-label">手动</span>
          </div>
        </div>

        <!-- 筛选行 -->
        <div class="toolbar-row">
          <div class="filter-chips">
            <el-radio-group v-model="filterType" size="small" @change="loadTimeline">
              <el-radio-button value="">全部</el-radio-button>
              <el-radio-button
                v-for="t in EVENT_TYPES"
                :key="t.key"
                :value="t.key"
              >{{ t.icon }} {{ t.label }}</el-radio-button>
            </el-radio-group>
          </div>
          <div class="filter-right">
            <el-select v-model="filterSource" size="small" placeholder="全部来源" clearable style="width: 120px" @change="loadTimeline">
              <el-option label="全部来源" value="" />
              <el-option label="手动" value="manual" />
              <el-option label="自动验收" value="auto_checklist" />
              <el-option label="自动问题" value="auto_issue" />
            </el-select>
            <el-button type="primary" size="small" @click="showCreate">➕ 新建事件</el-button>
          </div>
        </div>
      </el-card>

      <!-- 时间线 -->
      <div v-if="timelineGroups.length > 0" class="timeline">
        <div
          v-for="group in timelineGroups"
          :key="group.date"
          class="timeline-group"
        >
          <!-- 日期分组标题 -->
          <div class="timeline-date-header">
            <span class="date-text">{{ group.date }}</span>
            <span class="date-weekday">{{ group.weekday }}</span>
            <span class="date-count">{{ group.events.length }} 条</span>
          </div>

          <!-- 该日期下的事件卡片 -->
          <div
            v-for="ev in group.events"
            :key="ev.id"
            :ref="el => setEventRef(el, ev.id)"
            class="event-card"
            :class="{ highlight: highlightId === ev.id }"
            @click="showDetail(ev.id)"
          >
            <div class="event-type-icon">{{ getEventIcon(ev.event_type) }}</div>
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

              <!-- 阶段/任务标签 -->
              <div v-if="ev.stage_name || ev.task_name" class="event-tags">
                <el-tag v-if="ev.stage_name" size="small" type="info" effect="plain">{{ ev.stage_name }}</el-tag>
                <el-tag v-if="ev.task_name" size="small" effect="plain">{{ ev.task_name }}</el-tag>
              </div>

              <!-- 关联资源摘要 -->
              <div class="event-resources">
                <!-- 图片缩略图 -->
                <div v-if="ev.image_thumbnails && ev.image_thumbnails.length > 0" class="resource-images">
                  <div
                    v-for="img in ev.image_thumbnails"
                    :key="img.id"
                    class="thumb-box"
                  >
                    <img :src="imageApi.fileUrl(img.id)" :alt="img.file_name" loading="lazy" />
                  </div>
                  <span v-if="ev.image_count > 3" class="more-count">+{{ ev.image_count - 3 }}</span>
                </div>

                <!-- 材料摘要 -->
                <div v-if="ev.material_summary && ev.material_summary.length > 0" class="resource-summary">
                  <span class="resource-icon">🧱</span>
                  <span
                    v-for="(m, i) in ev.material_summary"
                    :key="i"
                    class="resource-tag"
                  >{{ m.name }}{{ m.brand ? ` ${m.brand}` : '' }}{{ m.total_price ? ` ¥${m.total_price}` : '' }}</span>
                  <span v-if="ev.material_count > 3" class="more-count">+{{ ev.material_count - 3 }}</span>
                </div>

                <!-- 费用摘要 -->
                <div v-if="ev.expense_summary && ev.expense_summary.length > 0" class="resource-summary">
                  <span class="resource-icon">💰</span>
                  <span
                    v-for="(e, i) in ev.expense_summary"
                    :key="i"
                    class="resource-tag"
                  >{{ e.name }} {{ formatMoney(e.actual_amount ?? e.paid_amount ?? e.budget_amount ?? e.amount) }}</span>
                  <span v-if="ev.expense_count > 3" class="more-count">+{{ ev.expense_count - 3 }}</span>
                </div>
                <!-- 事件费用总额（V2.4.3） -->
                <div v-else-if="ev.expense_total > 0" class="resource-summary">
                  <span class="resource-icon">💰</span>
                  <span class="resource-tag">关联费用合计 {{ formatMoney(ev.expense_total) }}</span>
                </div>
              </div>

              <!-- 底部时间 -->
              <div class="event-footer">
                <span class="meta-time">{{ formatDateTime(ev.event_time) }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 加载更多 -->
        <div v-if="hasMore" class="load-more">
          <el-button @click="loadMore" :loading="loadingMore" plain>加载更多</el-button>
        </div>
      </div>

      <!-- 空数据 -->
      <EmptyState
        v-else
        mode="empty"
        icon="📋"
        title="暂无事件记录"
        description="点击「新建事件」添加装修过程中的重要节点。材料的购买、费用的支出、验收的结果都会自动出现在时间线上。"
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
import { imageApi } from '@/api/image'
import { projectApi } from '@/api/project'
import { useProjectStore } from '@/stores/project'
import { EVENT_TYPES, EVENT_SOURCE_MAP } from '@/utils/constants'
import { safeNumber, formatDateTime, formatDate, formatMoney } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import EventDialog from '@/components/EventDialog.vue'
import EventDetailDialog from '@/components/EventDetailDialog.vue'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

const projectId = computed(() => route.query.project_id || route.query.id || projectStore.currentProjectId || '')
const highlightId = computed(() => route.query.highlight || '')

const loading = ref(true)
const loadingMore = ref(false)
const error = ref('')
const projectName = ref('')
const timelineGroups = ref([])
const stats = ref(null)
const filterType = ref('')
const filterSource = ref('')
const currentPage = ref(1)
const totalEvents = ref(0)
const pageSize = 50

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

const statsTotal = computed(() => stats.value ? (stats.value.auto_count + stats.value.manual_count) : 0)
const hasMore = computed(() => timelineGroups.value.length > 0 && totalEvents.value > timelineGroups.value.reduce((sum, g) => sum + g.events.length, 0))

// 事件卡片 DOM 引用（用于 highlight 滚动）
const eventRefs = {}
function setEventRef(el, id) {
  if (el) eventRefs[id] = el
}

function getEventIcon(type) {
  const t = EVENT_TYPES.find(t => t.key === type)
  return t?.icon || '📌'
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
    currentPage.value = 1
    await loadTimeline()
  } catch (e) {
    error.value = '加载失败，请检查网络'
  } finally {
    loading.value = false
  }
}

async function loadTimeline(append = false) {
  try {
    const params = { page: currentPage.value, page_size: pageSize }
    if (filterType.value) params.event_type = filterType.value
    if (filterSource.value) params.source = filterSource.value
    const data = await eventApi.timeline(projectId.value, params)

    if (append) {
      // 加载更多：合并日期分组
      const existingDates = new Set(timelineGroups.value.map(g => g.date))
      for (const newGroup of data.timeline) {
        if (existingDates.has(newGroup.date)) {
          // 同一天：追加事件
          const target = timelineGroups.value.find(g => g.date === newGroup.date)
          target.events.push(...newGroup.events)
        } else {
          timelineGroups.value.push(newGroup)
        }
      }
    } else {
      timelineGroups.value = data.timeline || []
    }

    stats.value = data.stats || null
    totalEvents.value = data.total || 0

    // highlight 滚动
    if (highlightId.value && !append) {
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
    if (!append) timelineGroups.value = []
  }
}

async function loadMore() {
  loadingMore.value = true
  currentPage.value++
  await loadTimeline(true)
  loadingMore.value = false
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
  currentPage.value = 1
  loadTimeline()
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
  .stats-bar {
    display: flex;
    flex-wrap: wrap;
    gap: $spacing-3;
    margin-bottom: $spacing-3;
    padding-bottom: $spacing-3;
    border-bottom: 1px solid $color-border;

    .stat-chip {
      display: flex;
      align-items: baseline;
      gap: 4px;

      .stat-icon { font-size: $font-size; }
      .stat-num { font-size: $font-size-lg; font-weight: 700; }
      .stat-label { font-size: $font-size-xs; color: $color-text-secondary; }
    }
  }

  .toolbar-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: $spacing-2;

    .filter-right {
      display: flex;
      gap: $spacing-2;
      align-items: center;
    }

    @include respond-to(mobile) {
      flex-direction: column;
      align-items: stretch;

      .filter-right {
        justify-content: space-between;
      }
    }
  }
}

.timeline {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.timeline-group {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.timeline-date-header {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  padding: $spacing-1 $spacing-2;
  position: sticky;
  top: 0;
  z-index: 5;
  background: $color-bg;
  border-radius: $radius-sm;

  .date-text {
    font-size: $font-size;
    font-weight: 700;
    color: $color-text;
  }
  .date-weekday {
    font-size: $font-size-xs;
    color: $color-text-secondary;
  }
  .date-count {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-left: auto;
  }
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

.event-type-icon {
  font-size: $font-size-xl;
  min-width: 32px;
  text-align: center;
  padding-top: 2px;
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

.event-tags {
  display: flex;
  gap: $spacing-1;
  margin-top: $spacing-1;
  flex-wrap: wrap;
}

.event-resources {
  margin-top: $spacing-2;
  display: flex;
  flex-direction: column;
  gap: $spacing-1;
}

.resource-images {
  display: flex;
  gap: $spacing-1;
  align-items: center;
  flex-wrap: wrap;

  .thumb-box {
    width: 56px;
    height: 56px;
    border-radius: $radius-sm;
    overflow: hidden;
    border: 1px solid $color-border;

    img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
  }

  .more-count {
    font-size: $font-size-xs;
    color: $color-text-secondary;
  }
}

.resource-summary {
  display: flex;
  align-items: center;
  gap: $spacing-1;
  flex-wrap: wrap;
  font-size: $font-size-xs;

  .resource-icon {
    font-size: $font-size-sm;
  }

  .resource-tag {
    padding: 2px 6px;
    background: $color-bg-secondary;
    border-radius: $radius-sm;
    color: $color-text-secondary;
  }

  .more-count {
    color: $color-text-secondary;
  }
}

.event-footer {
  margin-top: $spacing-1;
  font-size: $font-size-xs;
  color: $color-text-secondary;
}

.load-more {
  text-align: center;
  padding: $spacing-3;
}

@include respond-to(mini) {
  .event-card { padding: $spacing-2; }
  .event-type-icon { min-width: 28px; font-size: $font-size; }
}
</style>
