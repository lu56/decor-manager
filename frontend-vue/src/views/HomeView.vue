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

    <!-- 有项目：6模块首页 -->
    <div v-else class="home-content">

      <!-- A. 当前阶段 -->
      <el-card v-if="myProjectStatus" class="section-card" shadow="never">
        <template #header>
          <div class="card-header-flex">
            <span class="card-title">🏠 当前阶段</span>
            <el-button text size="small" @click="goToPlan">查看计划 ></el-button>
          </div>
        </template>
        <div class="project-status-body">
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
        </div>
      </el-card>

      <!-- B. 资金状态（V2.4.3） -->
      <el-card v-if="expenseStatus" class="section-card budget-status-card" shadow="never">
        <template #header>
          <div class="card-header-flex">
            <span class="card-title">💰 资金状态</span>
            <el-button text size="small" @click="router.push({ path: '/expense', query: { project_id: currentProjectId } })">费用详情 ></el-button>
          </div>
        </template>
        <div class="budget-status-grid">
          <div class="bs-item">
            <div class="bs-label">已支付</div>
            <div class="bs-value" style="color: #10b981">{{ formatMoney(expenseStatus.total_paid) }}</div>
          </div>
          <div class="bs-item">
            <div class="bs-label">待支付</div>
            <div class="bs-value" style="color: #2f6fed">{{ formatMoney(expenseStatus.unpaid_amount) }}</div>
          </div>
          <div class="bs-item">
            <div class="bs-label">预算执行率</div>
            <div class="bs-value" :style="{ color: budgetRateColor }">
              <template v-if="hasBudget">{{ budgetUsageRate }}%</template>
              <template v-else>--</template>
            </div>
          </div>
        </div>
        <el-progress
          v-if="hasBudget"
          :percentage="budgetUsageBar"
          :color="budgetRateColor"
          :stroke-width="8"
          :show-text="false"
          style="margin-top: 12px"
        />
        <div v-if="hasBudget && budgetStatusText" class="budget-risk-tip" :style="{ color: budgetRateColor }">
          {{ budgetStatusText }}
        </div>
      </el-card>

      <!-- C. 下一步 -->
      <NextStepPanel :items="nextStepItems" :project-id="currentProjectId" />

      <!-- C. 快速记录 -->
      <el-card v-if="currentProjectId" class="section-card quick-record-card" shadow="never">
        <template #header>
          <span class="card-title">⚡ 快速记录</span>
        </template>
        <div class="quick-record-grid">
          <div class="quick-record-item" @click="router.push({ path: '/event', query: { project_id: currentProjectId } })">
            <div class="quick-record-icon">📝</div>
            <div class="quick-record-label">记录事件</div>
            <div class="quick-record-desc">添加施工日志</div>
          </div>
          <div class="quick-record-item" @click="router.push({ path: '/expense', query: { project_id: currentProjectId } })">
            <div class="quick-record-icon">💰</div>
            <div class="quick-record-label">录入费用</div>
            <div class="quick-record-desc">记一笔支出</div>
          </div>
          <div class="quick-record-item" @click="router.push({ path: '/gallery', query: { project_id: currentProjectId } })">
            <div class="quick-record-icon">📷</div>
            <div class="quick-record-label">上传照片</div>
            <div class="quick-record-desc">拍张现场照</div>
          </div>
          <div class="quick-record-item" @click="router.push({ path: '/material', query: { project_id: currentProjectId } })">
            <div class="quick-record-icon">🧱</div>
            <div class="quick-record-label">添加材料</div>
            <div class="quick-record-desc">记录采购信息</div>
          </div>
        </div>
      </el-card>

      <!-- D. 避坑提醒 -->
      <KnowledgeAlertCard
        v-if="stageKnowledgeAlerts"
        :stage-name="stageKnowledgeAlerts.stage_name"
        :alerts="stageKnowledgeAlerts.alerts"
      />

      <!-- E. 最近动态 + 项目档案 -->
      <div class="dynamic-archive-row">
        <!-- 最近动态 -->
        <el-card v-if="recentActivity.length > 0" class="section-card dynamic-card" shadow="never">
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

        <!-- 项目档案入口 -->
        <el-card v-if="currentProjectId" class="section-card archive-card" shadow="never">
          <template #header>
            <span class="card-title">📦 项目档案</span>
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
      </div>

      <!-- F. 全部项目（折叠） -->
      <el-card class="section-card" shadow="never">
        <template #header>
          <div class="card-header-flex">
            <div class="projects-summary">
              <span class="card-title">📁 全部项目</span>
              <span class="projects-stats">{{ stats.total }} 个项目 · {{ stats.inProgress }} 进行中 · {{ stats.completed }} 已完成</span>
            </div>
            <el-button type="primary" size="small" @click="router.push('/project/create')">+ 创建项目</el-button>
          </div>
        </template>
        <el-collapse v-model="projectsCollapse">
          <el-collapse-item name="projects">
            <template #title>
              <span class="collapse-toggle">{{ projectsCollapse.includes('projects') ? '收起列表' : '展开项目列表' }}</span>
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
          </el-collapse-item>
        </el-collapse>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { projectApi } from '@/api/project'
import { dashboardApi } from '@/api/dashboard'
import { useProjectStore } from '@/stores/project'
import StatusBadge from '@/components/StatusBadge.vue'
import EmptyState from '@/components/EmptyState.vue'
import KnowledgeAlertCard from '@/components/KnowledgeAlertCard.vue'
import NextStepPanel from '@/components/NextStepPanel.vue'
import { formatDate, formatDateTime, safeNumber, formatMoney } from '@/utils/format'
import { PROJECT_STATUS, renoTypeText } from '@/utils/constants'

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
const stageKnowledgeAlerts = computed(() => archiveStats.value.stageKnowledgeAlerts || null)
const currentProjectId = computed(() => myProjectStatus.value?.project_id || null)

// ===== 全部项目折叠控制 =====
const projectsCollapse = ref([])

// ===== 智能建议 =====
const smartSuggestions = ref([])

// ===== NextStepPanel 数据聚合（todayActions + todos + smartSuggestions → 统一格式） =====
const todoLevelMap = { overdue: 'P0', pending_inspection: 'P0', next_stage_prep: 'P1', upcoming_start: 'P1', stale_update: 'P2', need_records: 'P2' }
const todoActionTextMap = {
  overdue: '去处理',
  pending_inspection: '去验收',
  next_stage_prep: '去准备',
  upcoming_start: '查看',
  stale_update: '去更新',
  need_records: '去补充',
}
const todoActionPathMap = (t, pid) => {
  const base = { project_id: pid }
  if (t.type === 'overdue') return { path: '/plan', query: { project_id: pid } }
  if (t.type === 'pending_inspection') return { path: '/plan', query: { project_id: pid } }
  if (t.type === 'next_stage_prep') return { path: '/plan', query: { project_id: pid } }
  if (t.type === 'upcoming_start') return { path: '/plan', query: { project_id: pid } }
  if (t.type === 'stale_update') return { path: '/event', query: { project_id: pid } }
  if (t.type === 'need_records') return { path: '/gallery', query: { project_id: pid } }
  return { path: '/plan', query: base }
}
const nextStepItems = computed(() => {
  const pid = currentProjectId.value || ''
  const list = []

  // 来源1: today_actions
  for (const a of todayActions.value) {
    list.push({
      level: a.priority || 'P2',
      title: a.title || '',
      description: a.detail || '',
      actionText: a.action || '',
      actionPath: { path: '/plan', query: { project_id: pid } },
      source: 'action',
    })
  }

  // 来源2: todos (my_project_status.todo)
  for (const t of todos.value) {
    list.push({
      level: todoLevelMap[t.type] || 'P2',
      title: t.title || '',
      description: t.detail || '',
      actionText: todoActionTextMap[t.type] || '查看',
      actionPath: todoActionPathMap(t, pid),
      source: 'todo',
    })
  }

  // 来源3: smartSuggestions
  for (const s of smartSuggestions.value) {
    const kn = (s.knowledge && s.knowledge.length > 0) ? s.knowledge[0] : null
    list.push({
      level: s.priority || 'P2',
      title: s.rule_label || '',
      description: s.message || '',
      actionText: kn ? '查看知识' : '',
      actionPath: kn ? { path: `/knowledge/${kn.id}` } : '',
      source: 'suggestion',
    })
  }

  return list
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

// ===== V2.4.3 资金状态 =====
const expenseStatus = computed(() => myProjectStatus.value?.expense_status || null)
const hasBudget = computed(() => {
  const es = expenseStatus.value
  return !!(es && es.budget_total != null && es.budget_total !== '')
})
const budgetUsageRate = computed(() => {
  if (!hasBudget.value) return 0
  return safeNumber(expenseStatus.value?.budget_usage_rate)
})
const budgetUsageBar = computed(() => Math.min(Math.max(budgetUsageRate.value, 0), 100))
const budgetStatus = computed(() => expenseStatus.value?.budget_status || 'normal')
const budgetRateColor = computed(() => {
  const map = { normal: '#10b981', approaching: '#f59e0b', over: '#ef4444' }
  return map[budgetStatus.value] || '#10b981'
})
const budgetStatusText = computed(() => {
  const map = {
    normal: '预算充足，支出在可控范围',
    approaching: '接近预算，请注意控制后续支出',
    over: '已超预算，请检查费用明细',
  }
  return map[budgetStatus.value] || ''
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
const activityIconMap = { event: '📋', image: '📷', expense: '💰', issue: '⚠️' }
const activityColorMap = { event: '#2f6fed', image: '#3b82f6', expense: '#f59e0b', issue: '#ef4444' }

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

// ===== A. 当前阶段 =====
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
}

// ===== B. 资金状态（V2.4.3） =====
.budget-status-card {
  .budget-status-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: $spacing-3;

    @include respond-to(mobile) {
      grid-template-columns: repeat(3, 1fr);
    }

    .bs-item {
      .bs-label {
        font-size: $font-size-xs;
        color: $color-text-secondary;
        margin-bottom: $spacing-1;
      }
      .bs-value {
        font-size: $font-size-xl;
        font-weight: 700;
        line-height: 1.2;
      }
    }
  }

  .budget-risk-tip {
    margin-top: $spacing-2;
    font-size: $font-size-sm;
    font-weight: 500;
  }
}

// ===== C. 快速记录 =====
.quick-record-card {
  .quick-record-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: $spacing-3;

    @include respond-to(mobile) {
      grid-template-columns: repeat(2, 1fr);
    }

    .quick-record-item {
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

      .quick-record-icon {
        font-size: 32px;
        margin-bottom: $spacing-1;
      }

      .quick-record-label {
        font-weight: 600;
        font-size: $font-size;
      }

      .quick-record-desc {
        font-size: $font-size-xs;
        color: $color-text-secondary;
        margin-top: 2px;
      }
    }
  }
}

// ===== E. 最近动态 + 项目档案（左右布局） =====
.dynamic-archive-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: $spacing-4;

  @include respond-to(mobile) {
    grid-template-columns: 1fr;
  }

  .dynamic-card,
  .archive-card {
    min-width: 0;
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

// 档案入口
.archive-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: $spacing-2;

  @include respond-to(mobile) {
    grid-template-columns: repeat(2, 1fr);
  }

  .archive-entry {
    text-align: center;
    cursor: pointer;
    padding: $spacing-2;
    border-radius: $radius-sm;
    border: 1px solid $color-border;
    transition: box-shadow 0.2s, border-color 0.2s;

    &:hover { box-shadow: $shadow-md; }

    &.highlighted {
      border: 2px solid $color-primary;
    }

    .archive-icon { font-size: 24px; margin-bottom: 2px; }
    .archive-label { font-weight: 600; font-size: $font-size-sm; }
    .archive-desc { font-size: $font-size-xs; color: $color-text-secondary; margin-top: 2px; }
  }
}

// ===== F. 全部项目（折叠） =====
.projects-summary {
  display: flex;
  align-items: center;
  gap: $spacing-3;

  .projects-stats {
    font-size: $font-size-sm;
    color: $color-text-secondary;
  }
}

.collapse-toggle {
  font-size: $font-size-sm;
  color: $color-text-secondary;
}

// el-table 行可点击
:deep(.el-table__row) {
  cursor: pointer;
}
</style>
