<template>
  <div class="page-container">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-wrapper">
      <el-skeleton :rows="6" animated />
    </div>

    <!-- 加载失败 -->
    <EmptyState
      v-else-if="loadError"
      mode="error"
      icon="⚠️"
      title="加载失败"
      :description="loadError"
      action-text="重新加载"
      @action="loadHomeData"
    />

    <!-- 无项目：首次使用引导（继承 D10.0 renderEmptyState） -->
    <EmptyState
      v-else-if="projects.length === 0"
      mode="onboarding"
      icon="🏠"
      title="欢迎使用装修数字管家"
      description="从头到尾管理你的装修全流程"
      action-text="创建装修项目"
      @action="router.push('/project/create')"
    />

    <!-- 有项目：仪表盘 + 档案入口 + 项目列表 -->
    <div v-else class="home-content">
      <!-- 统计卡片 -->
      <div class="stat-grid">
        <StatCard label="项目总数" :value="stats.total" />
        <StatCard label="进行中" :value="stats.inProgress" color="#2f6fed" />
        <StatCard label="已完成" :value="stats.completed" color="#10b981" />
        <StatCard label="事件/图片" :value="`${archiveStats.events} / ${archiveStats.images}`" />
      </div>

      <!-- 阶段避坑指南（D13 知识提醒） -->
      <KnowledgeAlertCard
        v-if="stageKnowledgeAlerts"
        :stage-name="stageKnowledgeAlerts.stage_name"
        :alerts="stageKnowledgeAlerts.alerts"
      />

      <!-- 装修进度概览（横向阶段进度条） -->
      <el-card v-if="stageNavigation?.stages?.length > 0" class="section-card stage-overview-card" shadow="never">
        <template #header>
          <div class="card-header-flex">
            <span class="card-title">📈 装修进度</span>
            <span class="header-count">{{ completedStageCount }}/{{ stageNavigation.stages.length }} 阶段完成</span>
          </div>
        </template>
        <div class="stage-pill-bar">
          <div
            v-for="(s, i) in stageNavigation.stages"
            :key="s.id"
            class="stage-pill"
            :class="['pill-' + s.status, { 'pill-current': s.id === navCurrentStageId }]"
            :title="s.name + ' — ' + (s.status === 'completed' ? '已完成' : s.status === 'in_progress' ? '进行中 (' + s.progress + '%)' : '待开始') + ' (' + s.task_completed + '/' + s.task_total + '任务)'"
            @click="goToStage(s.id)"
          >
            <span class="pill-num">{{ i + 1 }}</span>
            <span class="pill-name">{{ s.name }}</span>
            <span v-if="s.status === 'completed'" class="pill-check">✓</span>
            <span v-else-if="s.status === 'in_progress'" class="pill-pct">{{ s.progress }}%</span>
          </div>
        </div>
      </el-card>

      <!-- 快速开始引导（新项目无数据时显示） -->
      <el-card v-if="showQuickStart" class="section-card quick-start-card" shadow="never">
        <template #header>
          <span class="card-title">🚀 快速开始</span>
        </template>
        <p class="quick-start-tip">项目已创建，开始记录你的装修过程吧！</p>
        <div class="quick-start-grid">
          <div class="quick-start-item" @click="router.push({ path: '/event', query: { project_id: currentProjectId } })">
            <div class="quick-start-icon">📝</div>
            <div class="quick-start-label">记录事件</div>
            <div class="quick-start-desc">添加施工日志</div>
          </div>
          <div class="quick-start-item" @click="router.push({ path: '/expense', query: { project_id: currentProjectId } })">
            <div class="quick-start-icon">💰</div>
            <div class="quick-start-label">录入费用</div>
            <div class="quick-start-desc">记一笔支出</div>
          </div>
          <div class="quick-start-item" @click="router.push({ path: '/gallery', query: { project_id: currentProjectId } })">
            <div class="quick-start-icon">📷</div>
            <div class="quick-start-label">上传照片</div>
            <div class="quick-start-desc">拍张现场照</div>
          </div>
          <div class="quick-start-item" @click="router.push({ path: '/material', query: { project_id: currentProjectId } })">
            <div class="quick-start-icon">🧱</div>
            <div class="quick-start-label">添加材料</div>
            <div class="quick-start-desc">记录采购信息</div>
          </div>
        </div>
      </el-card>

      <!-- 我的装修进度（有 summary 数据时显示） -->
      <el-card v-if="myProjectStatus" class="section-card" shadow="never">
        <template #header>
          <span class="card-title">🏠 我的装修进度</span>
        </template>
        <div class="project-status-body">
          <!-- 当前阶段 -->
          <div class="status-row">
            <div class="status-left">
              <span class="stage-name">{{ currentStage.name || '尚未开始' }}</span>
              <el-tag size="small" :type="stageTagType" effect="light">{{ stageStatusText }}</el-tag>
            </div>
            <span class="task-count">{{ currentStage.task_completed || 0 }}/{{ currentStage.task_total || 0 }} 任务</span>
          </div>
          <el-progress
            :percentage="stageProgress"
            :color="stageProgressColor"
            :stroke-width="6"
            :show-text="false"
            style="margin: 8px 0 16px"
          />

          <!-- 整体进度 -->
          <div class="status-row">
            <span class="overall-label">整体进度</span>
            <span class="overall-value">{{ overallProgress }}%</span>
          </div>
          <el-progress
            :percentage="overallProgress"
            :color="'#2f6fed'"
            :stroke-width="10"
            style="margin: 8px 0 16px"
          />

          <!-- 任务统计 -->
          <div class="task-stat-grid">
            <div class="task-stat-item">
              <div class="task-stat-label">已完成</div>
              <div class="task-stat-value" style="color: #10b981">{{ taskSummary.completed || 0 }}</div>
            </div>
            <div class="task-stat-item">
              <div class="task-stat-label">进行中</div>
              <div class="task-stat-value" style="color: #f59e0b">{{ taskSummary.processing || 0 }}</div>
            </div>
            <div class="task-stat-item">
              <div class="task-stat-label">待验收</div>
              <div class="task-stat-value" style="color: #2f6fed">{{ taskSummary.pending_inspection || 0 }}</div>
            </div>
            <div class="task-stat-item">
              <div class="task-stat-label">待开始</div>
              <div class="task-stat-value" style="color: #6b7280">{{ taskSummary.pending || 0 }}</div>
            </div>
          </div>

          <!-- 待办数量（详细列表见下方装修提醒） -->
          <div class="todo-summary" :class="{ 'has-todo': todos.length > 0 }">
            <span v-if="todos.length > 0">📌 待处理任务：{{ todos.length }} 项</span>
            <span v-else>✅ 暂无待办事项</span>
          </div>
        </div>
      </el-card>

      <!-- 智能建议（D15 装修驾驶舱） -->
      <SuggestionPanel :suggestions="smartSuggestions" />

      <!-- 今日装修行动 -->
      <el-card v-if="todayActions.length > 0" class="section-card action-card" shadow="never">
        <template #header>
          <div class="card-header-flex">
            <span class="card-title">🎯 今日装修行动</span>
            <span class="header-count">{{ todayActions.length }} 项待处理</span>
          </div>
        </template>
        <div class="action-list">
          <div v-for="(a, i) in todayActions" :key="i" class="action-item" :class="'priority-' + a.priority">
            <span class="action-priority">{{ a.priority }}</span>
            <div class="action-body">
              <div class="action-title">{{ a.title }}</div>
              <div class="action-detail">{{ a.detail }}</div>
            </div>
            <span class="action-label">{{ a.action }}</span>
          </div>
        </div>
      </el-card>

      <!-- 装修路线简版（完整路线见装修计划页） -->
      <el-card v-if="stageNavigation && stageNavigation.stages && stageNavigation.stages.length > 0" class="section-card" shadow="never">
        <template #header>
          <div class="card-header-flex">
            <span class="card-title">🗺️ 装修路线</span>
            <el-button text size="small" @click="goToPlan">查看完整路线 ></el-button>
          </div>
        </template>
        <div class="route-simple">
          <div class="route-node route-current">
            <div class="route-node-icon">📍</div>
            <div class="route-node-body">
              <div class="route-node-label">当前阶段</div>
              <div class="route-node-name">{{ stageNavigation.current_stage?.name || '尚未开始' }}</div>
            </div>
          </div>
          <div class="route-arrow">↓</div>
          <div v-if="stageNavigation.next_stage" class="route-node route-next">
            <div class="route-node-icon">🎯</div>
            <div class="route-node-body">
              <div class="route-node-label">下一阶段</div>
              <div class="route-node-name">{{ stageNavigation.next_stage.name }}</div>
              <el-button v-if="nextStagePrepare.length > 0" text size="small" class="route-prep-link" @click="goToPlan">查看准备事项 ></el-button>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 装修提醒 -->
      <el-card v-if="todos.length > 0" class="section-card reminder-card" shadow="never">
        <template #header>
          <span class="card-title">📅 今日装修提醒</span>
        </template>
        <div class="reminder-list">
          <div v-for="t in todos.slice(0, 6)" :key="t.type + t.title" class="reminder-item">
            <span class="reminder-icon">{{ todoIconMap[t.type] || '📌' }}</span>
            <div>
              <el-tag size="small" :type="todoTagType(t.type)" effect="plain">{{ todoLabelMap[t.type] || '' }}</el-tag>
              <div class="reminder-title" :style="{ color: todoColorMap[t.type] || '#2f6fed' }">{{ t.title }}</div>
              <div class="reminder-detail">{{ t.detail }}</div>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 最近动态（简版：仅3条 + 查看全部链接） -->
      <el-card v-if="recentActivity.length > 0" class="section-card" shadow="never">
        <template #header>
          <div class="card-header-flex">
            <span class="card-title">🕐 最近动态</span>
            <el-button text size="small" @click="router.push({ path: '/event', query: { project_id: currentProjectId } })">查看全部 ></el-button>
          </div>
        </template>
        <div class="activity-list">
          <div v-for="(a, i) in recentActivity.slice(0, 3)" :key="i" class="activity-item">
            <span class="activity-icon">{{ activityIconMap[a.type] || '📝' }}</span>
            <div class="activity-body">
              <div class="activity-title" :style="{ color: activityColorMap[a.type] || '#1a1a2e' }">{{ a.title }}</div>
              <div class="activity-time">{{ formatDateTime(a.time) }}</div>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 装修档案入口（6个，继承 D10.1 P2 新增问题管理入口） -->
      <el-card v-if="currentProjectId" class="section-card" shadow="never">
        <template #header>
          <span class="card-title">📦 装修档案</span>
        </template>
        <div class="archive-grid">
          <div
            v-for="entry in archiveEntries"
            :key="entry.label"
            class="archive-entry"
            :class="{ highlighted: entry.highlight }"
            @click="router.push({ path: entry.path, query: { project_id: currentProjectId } })"
          >
            <div class="archive-icon">{{ entry.icon }}</div>
            <div class="archive-label" :style="{ color: entry.highlight ? entry.color : '' }">{{ entry.label }}</div>
            <div class="archive-desc">{{ entry.desc }}</div>
          </div>
        </div>
      </el-card>

      <!-- 最近项目 -->
      <el-card v-if="recentProjects.length > 0" class="section-card" shadow="never">
        <template #header><span class="card-title">最近项目</span></template>
        <div class="recent-grid">
          <div
            v-for="p in recentProjects"
            :key="p.id"
            class="recent-card"
            @click="projectStore.setCurrentProjectId(p.id); router.push(`/project/${p.id}`)"
          >
            <div class="recent-date">{{ formatDate(p.created_at) }}</div>
            <div class="recent-name">{{ p.name }}</div>
            <div class="recent-meta">
              <StatusBadge :status="p.status" :status-map="PROJECT_STATUS" />
              <span class="recent-type">{{ renoTypeText(p.renovation_type) }}</span>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 全部项目 -->
      <el-card class="section-card" shadow="never">
        <template #header>
          <div class="card-header-flex">
            <span class="card-title">全部项目</span>
            <el-button type="primary" size="small" @click="router.push('/project/create')">+ 创建项目</el-button>
          </div>
        </template>
        <el-table :data="projects" stripe style="width: 100%" @row-click="(row) => { projectStore.setCurrentProjectId(row.id); router.push(`/project/${row.id}`) }">
          <el-table-column prop="name" label="项目名称" min-width="160">
            <template #default="{ row }"><strong>{{ row.name }}</strong></template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <StatusBadge :status="row.status" :status-map="PROJECT_STATUS" />
            </template>
          </el-table-column>
          <el-table-column label="装修类型" width="80">
            <template #default="{ row }">{{ renoTypeText(row.renovation_type) }}</template>
          </el-table-column>
          <el-table-column label="规模" width="140">
            <template #default="{ row }">{{ row.stage_count || 0 }} 阶段 / {{ row.task_count || 0 }} 任务</template>
          </el-table-column>
          <el-table-column label="创建时间" width="120">
            <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { projectApi } from '@/api/project'
import { dashboardApi } from '@/api/dashboard'
import { useProjectStore } from '@/stores/project'
import StatCard from '@/components/StatCard.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import EmptyState from '@/components/EmptyState.vue'
import KnowledgeAlertCard from '@/components/KnowledgeAlertCard.vue'
import SuggestionPanel from '@/components/SuggestionPanel.vue'
import { formatDate, formatDateTime, safeNumber } from '@/utils/format'
import { PROJECT_STATUS, renoTypeText, getStatusInfo } from '@/utils/constants'

const router = useRouter()
const projectStore = useProjectStore()

// ===== 响应式状态 =====
const loading = ref(true)
const loadError = ref('')
const projects = ref([])
const archiveStats = ref({
  events: 0,
  images: 0,
  materials: 0,
  expenseAmount: 0,
  eventByMonth: {},
  projectHealth: [],
  myProjectStatus: null,
  recentActivity: [],
  stage_navigation: null,
  today_actions: [],
  pendingIssueCount: 0,
  overdueIssueTotal: 0,
})

// ===== 计算属性 =====
const stats = computed(() => {
  const list = projects.value
  return {
    total: list.length,
    inProgress: list.filter(p => p.status === 'in_progress').length,
    completed: list.filter(p => p.status === 'completed').length,
  }
})

const myProjectStatus = computed(() => archiveStats.value.myProjectStatus)
const currentStage = computed(() => myProjectStatus.value?.current_stage || {})
const taskSummary = computed(() => myProjectStatus.value?.task_summary || {})
const overallProgress = computed(() => safeNumber(myProjectStatus.value?.overall_progress, 0))
const todos = computed(() => myProjectStatus.value?.todo || [])
const recentActivity = computed(() => archiveStats.value.recentActivity || [])
const todayActions = computed(() => archiveStats.value.today_actions || [])
const stageNavigation = computed(() => archiveStats.value.stage_navigation)
const stageKnowledgeAlerts = computed(() => archiveStats.value.stageKnowledgeAlerts || null)
const nextStagePrepare = computed(() => stageNavigation.value?.next_stage?.prepare_items || [])
const currentProjectId = computed(() => myProjectStatus.value?.project_id || null)
const navCurrentStageId = computed(() => stageNavigation.value?.current_stage?.id || null)
const completedStageCount = computed(() => {
  const stages = stageNavigation.value?.stages || []
  return stages.filter(s => s.status === 'completed').length
})
const showQuickStart = computed(() => {
  if (!currentProjectId.value) return false
  return archiveStats.value.events === 0
    && archiveStats.value.images === 0
    && archiveStats.value.materials === 0
})

// ===== 智能建议 =====
const smartSuggestions = ref([])

const recentProjects = computed(() => {
  return [...projects.value]
    .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
    .slice(0, 5)
})

const stageProgress = computed(() => {
  const cs = currentStage.value
  if (cs.task_total > 0) return Math.round((cs.task_completed / cs.task_total) * 100)
  return 0
})

const stageProgressColor = computed(() => {
  const status = currentStage.value.status
  if (status === 'in_progress') return '#f59e0b'
  if (status === 'completed') return '#10b981'
  return '#6b7280'
})

const stageTagType = computed(() => {
  const status = currentStage.value.status
  if (status === 'in_progress') return 'warning'
  if (status === 'completed') return 'success'
  return 'info'
})

const stageStatusText = computed(() => {
  const status = currentStage.value.status
  if (status === 'in_progress') return '进行中'
  if (status === 'completed') return '已完成'
  return '待开始'
})

// ===== 档案入口配置（6个，继承 D10.1 P2 新增问题管理入口） =====
const archiveEntries = [
  { icon: '📊', label: '装修总结', desc: '复盘与成果沉淀', path: '/archive/report', highlight: true, color: '#2f6fed' },
  { icon: '📋', label: '装修档案', desc: '阶段/任务/时间线', path: '/archive' },
  { icon: '💰', label: '费用统计', desc: '支出记录与分析', path: '/expense' },
  { icon: '🖼️', label: '照片档案', desc: '按阶段归档浏览', path: '/gallery' },
  { icon: '📝', label: '事件记录', desc: '施工日志与问题', path: '/event' },
  { icon: '🔧', label: '问题管理', desc: '缺陷闭环跟踪', path: '/issue', highlight: true, color: '#f59e0b' },
]

// ===== 图标/颜色映射 =====
const todoIconMap = {
  overdue: '🔴', pending_inspection: '🔍', next_stage_prep: '📋',
  upcoming_start: '⏰', stale_update: '💤', need_records: '📎',
}
const todoColorMap = {
  overdue: '#ef4444', pending_inspection: '#f59e0b', next_stage_prep: '#2f6fed',
  upcoming_start: '#3b82f6', stale_update: '#6b7280', need_records: '#f59e0b',
}
const todoLabelMap = {
  overdue: '超期任务', pending_inspection: '待验收', next_stage_prep: '阶段准备',
  upcoming_start: '即将开始', stale_update: '需更新', need_records: '待补充',
}
const activityIconMap = { event: '📋', image: '📷', expense: '💰', issue: '⚠️' }
const activityColorMap = { event: '#2f6fed', image: '#3b82f6', expense: '#f59e0b', issue: '#ef4444' }

function todoTagType(type) {
  const map = { overdue: 'danger', pending_inspection: 'warning', next_stage_prep: 'primary', upcoming_start: 'info', stale_update: 'info', need_records: 'warning' }
  return map[type] || 'info'
}

// ===== 数据加载（Promise.all 并行，替代 V1.0 串行调用） =====
async function loadHomeData() {
  loading.value = true
  loadError.value = ''
  try {
    const [projectList, summary] = await Promise.all([
      projectApi.list(),
      dashboardApi.getSummary().catch(() => null),
    ])

    projects.value = projectList?.list || []

    if (summary) {
      archiveStats.value = {
        events: summary.event_total || 0,
        images: summary.image_total || 0,
        materials: summary.material_total || 0,
        expenseAmount: summary.expense_total_amount || 0,
        eventByMonth: summary.event_by_month || {},
        projectHealth: summary.project_health || [],
        myProjectStatus: summary.my_project_status || null,
        recentActivity: summary.recent_activity || [],
        stage_navigation: summary.stage_navigation || null,
        stageKnowledgeAlerts: summary.stage_knowledge_alerts || null,
        today_actions: summary.today_actions || [],
        pendingIssueCount: summary.pending_issue_count || 0,
        overdueIssueTotal: summary.overdue_issue_total || 0,
      }

      // 同步到 projectStore
      if (summary.my_project_status?.project_id) {
        projectStore.setCurrentProject({ id: summary.my_project_status.project_id })
        // D15: 加载智能建议（不阻塞首页渲染）
        dashboardApi.getSmartSuggestions(summary.my_project_status.project_id)
          .then(res => { smartSuggestions.value = res?.suggestions || [] })
          .catch(() => { smartSuggestions.value = [] })
      }
    }
  } catch (err) {
    loadError.value = err.message || '项目列表加载异常'
  } finally {
    loading.value = false
  }
}

function goToPlan() {
  router.push({ path: '/plan', query: { project_id: currentProjectId.value } })
}

function goToStage(stageId) {
  router.push({ path: '/plan', query: { project_id: currentProjectId.value, stage_id: stageId } })
}

onMounted(() => {
  loadHomeData()
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.loading-wrapper {
  padding: $spacing-6;
}

.home-content {
  display: flex;
  flex-direction: column;
  gap: $spacing-4;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: $spacing-3;

  @include respond-to(mobile) {
    grid-template-columns: repeat(2, 1fr);
  }
  @include respond-to(mini) {
    grid-template-columns: repeat(2, 1fr);
  }
}

.section-card {
  border-radius: $radius;

  .card-title {
    font-size: $font-size-lg;
    font-weight: 600;
  }
}

.card-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-count {
  font-size: $font-size-sm;
  color: $color-text-secondary;
}

// 我的装修进度
.project-status-body {
  .status-row {
    display: flex;
    justify-content: space-between;
    align-items: center;

    .status-left {
      display: flex;
      align-items: center;
      gap: $spacing-2;
    }
    .stage-name {
      font-size: $font-size-lg;
      font-weight: 700;
    }
    .task-count {
      font-size: $font-size-sm;
      color: $color-text-secondary;
    }
  }

  .overall-label {
    font-size: $font-size-sm;
    color: $color-text-secondary;
  }
  .overall-value {
    font-weight: 700;
    color: $color-primary;
  }

  .task-stat-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: $spacing-2;

    @include respond-to(mini) {
      grid-template-columns: repeat(2, 1fr);
    }

    .task-stat-item {
      text-align: center;
      .task-stat-label { font-size: $font-size-xs; color: $color-text-secondary; }
      .task-stat-value { font-size: $font-size-lg; font-weight: 700; }
    }
  }

  .todo-summary {
    margin-top: $spacing-3;
    border-top: 1px solid $color-border;
    padding-top: $spacing-3;
    font-size: $font-size-sm;
    color: $color-text-secondary;

    &.has-todo {
      color: $color-warning;
      font-weight: 600;
    }
  }
}

// 今日行动
.action-card {
  border-left: 3px solid $color-danger;

  .action-list {
    .action-item {
      display: flex;
      align-items: center;
      gap: $spacing-2;
      padding: $spacing-2 0;
      border-bottom: 1px solid $color-border;

      &:last-child { border-bottom: none; }

      .action-priority {
        font-size: $font-size-xs;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: $radius-sm;
        flex-shrink: 0;

        &.priority-P0 { background: $color-danger-light; color: $color-danger; }
        &.priority-P1 { background: $color-warning-light; color: $color-warning; }
        &.priority-P2 { background: $color-info-light; color: $color-info; }
      }

      .action-body {
        flex: 1;
        min-width: 0;
        .action-title { font-weight: 600; }
        .action-detail { color: $color-text-secondary; font-size: $font-size-sm; margin-top: 2px; }
      }

      .action-label {
        color: $color-text-secondary;
        font-size: $font-size-sm;
        white-space: nowrap;
        font-weight: 500;
      }
    }
  }
}

// 装修提醒
.reminder-card {
  border-left: 3px solid $color-primary;

  .reminder-list {
    .reminder-item {
      display: flex;
      align-items: flex-start;
      gap: $spacing-2;
      padding: $spacing-2 0;
      border-bottom: 1px solid $color-border;

      &:last-child { border-bottom: none; }

      .reminder-icon { font-size: $font-size-lg; flex-shrink: 0; }
      .reminder-title { font-weight: 600; font-size: $font-size-sm; margin-top: 2px; }
      .reminder-detail { font-size: $font-size-xs; color: $color-text-secondary; margin-top: 1px; }
    }
  }
}

// 最近动态
.activity-list {
  .activity-item {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 10px 0;
    border-bottom: 1px solid $color-border;

    &:last-child { border-bottom: none; }

    .activity-icon { font-size: 18px; flex-shrink: 0; }
    .activity-title {
      font-weight: 600;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .activity-time {
      font-size: $font-size-xs;
      color: $color-text-secondary;
      margin-top: 2px;
    }
  }
}

// 装修路线简版
.route-simple {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: $spacing-2;

  .route-node {
    display: flex;
    align-items: center;
    gap: $spacing-3;
    width: 100%;
    padding: $spacing-3;
    border-radius: $radius;
    border: 1px solid $color-border;

    &.route-current {
      border-color: $color-primary;
      background: rgba(47, 111, 237, 0.04);
    }

    &.route-next {
      border-color: $color-border;
      background: $color-bg-secondary;
    }

    .route-node-icon {
      font-size: 24px;
      flex-shrink: 0;
    }

    .route-node-body {
      flex: 1;

      .route-node-label {
        font-size: $font-size-xs;
        color: $color-text-secondary;
      }
      .route-node-name {
        font-size: $font-size-lg;
        font-weight: 700;
        margin-top: 2px;
      }
      .route-prep-link {
        margin-top: 4px;
        padding: 0;
      }
    }
  }

  .route-arrow {
    font-size: 20px;
    color: $color-text-secondary;
  }
}

// 档案入口
.archive-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: $spacing-3;

  @include respond-to(mobile) {
    grid-template-columns: repeat(3, 1fr);
  }
  @include respond-to(mini) {
    grid-template-columns: repeat(2, 1fr);
  }

  .archive-entry {
    text-align: center;
    cursor: pointer;
    padding: $spacing-3;
    border-radius: $radius;
    border: 1px solid $color-border;
    transition: box-shadow 0.2s, border-color 0.2s;

    &:hover { box-shadow: $shadow-md; }

    &.highlighted {
      border: 2px solid $color-primary;
    }

    .archive-icon { font-size: 28px; margin-bottom: 4px; }
    .archive-label { font-weight: 600; }
    .archive-desc { font-size: $font-size-xs; color: $color-text-secondary; margin-top: 4px; }
  }
}

// 最近项目
.recent-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: $spacing-3;

  .recent-card {
    cursor: pointer;
    padding: $spacing-3;
    border-radius: $radius;
    border: 1px solid $color-border;
    transition: box-shadow 0.2s;

    &:hover { box-shadow: $shadow-md; }

    .recent-date { font-size: $font-size-sm; color: $color-text-secondary; }
    .recent-name { font-size: $font-size-lg; font-weight: 600; margin: 4px 0; }
    .recent-meta {
      display: flex;
      gap: 4px;
      align-items: center;
      .recent-type { font-size: $font-size-sm; color: $color-text-secondary; }
    }
  }
}

// 阶段进度条
.stage-overview-card {
  .stage-pill-bar {
    display: flex;
    gap: 4px;
    overflow-x: auto;
    padding-bottom: 4px;

    .stage-pill {
      flex: 1;
      min-width: 80px;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 2px;
      padding: $spacing-2 $spacing-1;
      border-radius: $radius-sm;
      cursor: pointer;
      border: 1px solid $color-border;
      transition: all 0.2s;
      position: relative;

      &:hover {
        box-shadow: $shadow;
      }

      &.pill-completed {
        background: rgba(16, 185, 129, 0.08);
        border-color: rgba(16, 185, 129, 0.3);

        .pill-num { background: #10b981; color: #fff; }
        .pill-check { color: #10b981; font-weight: 700; }
      }

      &.pill-in_progress {
        background: rgba(245, 158, 11, 0.08);
        border-color: rgba(245, 158, 11, 0.3);

        .pill-num { background: #f59e0b; color: #fff; }
        .pill-pct { color: #f59e0b; font-size: $font-size-xs; font-weight: 600; }
      }

      &.pill-pending {
        background: $color-bg-secondary;

        .pill-num { background: $color-text-secondary; color: #fff; }
      }

      &.pill-current {
        border-width: 2px;
        box-shadow: 0 0 0 2px rgba(47, 111, 237, 0.15);
      }

      .pill-num {
        width: 20px;
        height: 20px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: $font-size-xs;
        font-weight: 700;
      }

      .pill-name {
        font-size: $font-size-xs;
        font-weight: 600;
        text-align: center;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        max-width: 100%;
      }
    }

    @include respond-to(mobile) {
      .stage-pill {
        min-width: 70px;
      }
    }
  }
}

// 快速开始引导
.quick-start-card {
  border-left: 3px solid $color-primary;

  .quick-start-tip {
    font-size: $font-size;
    color: $color-text-secondary;
    margin-bottom: $spacing-3;
  }

  .quick-start-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: $spacing-3;

    @include respond-to(mobile) {
      grid-template-columns: repeat(2, 1fr);
    }

    .quick-start-item {
      text-align: center;
      cursor: pointer;
      padding: $spacing-3 $spacing-2;
      border-radius: $radius;
      border: 1px solid $color-border;
      transition: all 0.2s;

      &:hover {
        border-color: $color-primary;
        box-shadow: $shadow;
        transform: translateY(-2px);
      }

      .quick-start-icon {
        font-size: 32px;
        margin-bottom: $spacing-1;
      }

      .quick-start-label {
        font-weight: 600;
        font-size: $font-size;
      }

      .quick-start-desc {
        font-size: $font-size-xs;
        color: $color-text-secondary;
        margin-top: 2px;
      }
    }
  }
}

// el-table 行可点击
:deep(.el-table__row) {
  cursor: pointer;
}
</style>
