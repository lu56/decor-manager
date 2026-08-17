<template>
  <div class="plan-page">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-wrapper">
      <el-skeleton :rows="8" animated />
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
        <el-breadcrumb-item>{{ stageName }}</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 阶段信息头 -->
      <el-card shadow="never" class="stage-header-card">
        <div class="stage-header-top">
          <h2 class="stage-name">{{ stageName }}</h2>
          <el-tag type="primary" effect="light">{{ completedCount }}/{{ totalCount }} 已完成</el-tag>
        </div>
        <div class="progress-row">
          <span>任务进度</span>
          <span>{{ progressPct }}%</span>
        </div>
        <el-progress
          :percentage="progressPct"
          :status="progressPct === 100 ? 'success' : ''"
          :stroke-width="8"
          :show-text="false"
        />
      </el-card>

      <!-- 筛选+搜索工具栏 -->
      <el-card shadow="never" class="toolbar-card">
        <div class="toolbar-row">
          <div class="filter-chips">
            <el-radio-group v-model="filterStatus" size="small" @change="onFilterChange">
              <el-radio-button
                v-for="f in TASK_STATUS_FILTERS"
                :key="f.value"
                :value="f.value"
              >{{ f.label }}</el-radio-button>
            </el-radio-group>
          </div>
          <el-input
            v-model="searchKeyword"
            placeholder="搜索任务名称或负责人..."
            size="small"
            clearable
            class="search-box"
            :prefix-icon="SearchIcon"
          />
        </div>
      </el-card>

      <!-- 任务列表 -->
      <el-card shadow="never" class="task-list-card">
        <template #header>
          <div class="card-header-row">
            <span class="card-title">任务列表</span>
            <span class="card-count">显示 {{ filteredTasks.length }} / {{ allTasks.length }} 个任务</span>
          </div>
        </template>

        <el-table
          v-if="filteredTasks.length > 0"
          :data="filteredTasks"
          stripe
          class="task-table"
        >
          <el-table-column type="index" label="序号" width="55" :class-name="'col-index'" />
          <el-table-column label="任务名称" min-width="200">
            <template #default="{ row }">
              <div class="task-name-cell">
                <strong>{{ row.name }}</strong>
                <el-tag v-if="row.is_milestone" type="warning" size="small" effect="light" style="margin-left: 4px">里程碑</el-tag>
                <div class="task-sub-info">
                  <span v-if="row.responsible_person">负责人: {{ row.responsible_person }}</span>
                  <span v-if="row.planned_start"> | 计划: {{ formatDate(row.planned_start) }}</span>
                </div>
                <div v-if="resourceBadges(row).length > 0" class="resource-badges">
                  <span v-for="(b, idx) in resourceBadges(row)" :key="idx" class="resource-badge" :style="b.style">{{ b.text }}</span>
                </div>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="120">
            <template #default="{ row }">
              <div class="status-cell">
                <StatusBadge :status="row.status" :status-map="TASK_STATUS" />
                <el-tag v-if="row.risk_level === 'high'" type="danger" size="small" effect="plain" style="margin-top: 2px">高风险</el-tag>
                <el-tag v-if="row.is_skip" type="info" size="small" effect="plain" style="margin-top: 2px">已跳过</el-tag>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="280" :class-name="'col-actions'">
            <template #default="{ row }">
              <div class="action-btns">
                <template v-if="row.is_skip">
                  <span class="text-muted">-</span>
                </template>
                <template v-else>
                  <!-- not_started -->
                  <template v-if="row.status === 'not_started'">
                    <el-button type="primary" size="small" @click="handleStart(row.id)">启动</el-button>
                    <el-button size="small" @click="showDetail(row.id)">详情</el-button>
                    <el-button type="info" size="small" plain @click="showKnowledge(row.id)">📖</el-button>
                  </template>
                  <!-- in_progress -->
                  <template v-else-if="row.status === 'in_progress'">
                    <el-button type="info" size="small" @click="handlePause(row.id)">暂停</el-button>
                    <el-button type="success" size="small" @click="handleSubmit(row.id)">提交验收</el-button>
                    <el-button size="small" @click="showDetail(row.id)">详情</el-button>
                    <el-button type="info" size="small" plain @click="showKnowledge(row.id)">📖</el-button>
                  </template>
                  <!-- paused -->
                  <template v-else-if="row.status === 'paused'">
                    <el-button type="primary" size="small" @click="handleResume(row.id)">恢复</el-button>
                    <el-button size="small" @click="showDetail(row.id)">详情</el-button>
                    <el-button type="info" size="small" plain @click="showKnowledge(row.id)">📖</el-button>
                  </template>
                  <!-- pending_inspection -->
                  <template v-else-if="row.status === 'pending_inspection'">
                    <el-button type="warning" size="small" @click="goChecklist(row.id)">验收检查</el-button>
                    <el-button size="small" @click="showDetail(row.id)">详情</el-button>
                    <el-button type="info" size="small" plain @click="showKnowledge(row.id)">📖</el-button>
                  </template>
                  <!-- in_rework -->
                  <template v-else-if="row.status === 'in_rework'">
                    <el-button type="success" size="small" @click="handleResubmit(row.id)">重新提交</el-button>
                    <el-button size="small" @click="showDetail(row.id)">详情</el-button>
                  </template>
                  <!-- completed -->
                  <template v-else-if="row.status === 'completed'">
                    <el-button size="small" @click="showDetail(row.id)">详情</el-button>
                    <span class="text-completed">已完成</span>
                  </template>
                </template>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <!-- 空状态 -->
        <EmptyState
          v-else
          mode="empty"
          :icon="allTasks.length > 0 ? '🔍' : '📋'"
          :title="allTasks.length > 0 ? '没有匹配的任务' : '暂无任务'"
          :description="allTasks.length > 0 ? '尝试调整筛选条件' : '任务将在设置装修阶段后自动生成'"
        />
      </el-card>
    </template>

    <!-- 任务详情弹窗 -->
    <TaskDetailDialog
      v-model="detailVisible"
      :task-id="activeTaskId"
      :project-id="projectId"
      :stage-id="stageId"
      @show-knowledge="onDetailShowKnowledge"
    />

    <!-- 任务知识弹窗 -->
    <TaskKnowledgeDialog
      v-model="knowledgeVisible"
      :task-id="activeTaskId"
    />

    <!-- InputDialog -->
    <InputDialog
      v-model="inputVisible"
      :title="inputConfig.title"
      :label="inputConfig.label"
      :placeholder="inputConfig.placeholder"
      :label2="inputConfig.label2"
      :placeholder2="inputConfig.placeholder2"
      @confirm="onInputConfirm"
    />

    <!-- D13.2: 任务启动知识提醒弹窗 -->
    <TaskStartKnowledgeDialog ref="taskStartKnDialog" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, shallowRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { projectApi } from '@/api/project'
import { taskApi } from '@/api/task'
import { useProjectStore } from '@/stores/project'
import { TASK_STATUS, TASK_STATUS_FILTERS } from '@/utils/constants'
import { safeNumber, formatMoney, formatDate } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import InputDialog from '@/components/InputDialog.vue'
import TaskDetailDialog from '@/components/TaskDetailDialog.vue'
import TaskKnowledgeDialog from '@/components/TaskKnowledgeDialog.vue'
import TaskStartKnowledgeDialog from '@/components/TaskStartKnowledgeDialog.vue'

const SearchIcon = Search

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

// project_id 来源优先级：route.query.project_id > route.query.id > projectStore.currentProjectId
const projectId = computed(() => route.query.project_id || route.query.id || projectStore.currentProjectId || '')

// stage_id 来源优先级：route.query.stage_id > 自动获取
const routeStageId = computed(() => route.query.stage_id || '')
const autoStageId = ref('')
const stageId = computed(() => routeStageId.value || autoStageId.value)

// 页面状态
const loading = ref(true)
const error = ref('')
const projectName = ref('')
const stageName = ref('')
const allTasks = ref([])

// 筛选+搜索
const filterStatus = ref('')
const searchKeyword = ref('')

// 弹窗
const detailVisible = ref(false)
const knowledgeVisible = ref(false)
const activeTaskId = ref('')
const inputVisible = ref(false)
const taskStartKnDialog = ref(null)
const inputConfig = shallowRef({
  title: '',
  label: '',
  placeholder: '',
  label2: '',
  placeholder2: '',
})
const pendingAction = shallowRef(null)

// 计算属性
const totalCount = computed(() => allTasks.value.length)
const completedCount = computed(() => allTasks.value.filter(t => t.status === 'completed').length)
const progressPct = computed(() => {
  if (totalCount.value === 0) return 0
  return Math.round((completedCount.value / totalCount.value) * 100)
})

const filteredTasks = computed(() => {
  let list = allTasks.value
  if (filterStatus.value) {
    list = list.filter(t => t.status === filterStatus.value)
  }
  if (searchKeyword.value) {
    const kw = searchKeyword.value.toLowerCase()
    list = list.filter(t =>
      (t.name && t.name.toLowerCase().includes(kw)) ||
      (t.responsible_person && t.responsible_person.toLowerCase().includes(kw))
    )
  }
  return list
})

// 资源徽章
function resourceBadges(task) {
  const badges = []
  if (safeNumber(task.image_count) > 0) {
    badges.push({ text: `📷 ${task.image_count}`, style: 'font-size:11px;color:#3b82f6' })
  }
  if (safeNumber(task.event_count) > 0) {
    badges.push({ text: `📋 ${task.event_count}`, style: 'font-size:11px;color:#2f6fed' })
  }
  if (safeNumber(task.expense_amount) > 0) {
    badges.push({ text: `💰 ${formatMoney(task.expense_amount)}`, style: 'font-size:11px;color:#f59e0b' })
  }
  return badges
}

// 数据加载
async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const [project, taskResult] = await Promise.all([
      projectApi.get(projectId.value),
      taskApi.getTasks(stageId.value),
    ])

    if (!project) {
      error.value = '项目不存在或加载失败'
      return
    }
    projectName.value = project.name || ''

    allTasks.value = taskResult?.list || []

    // 异步加载阶段名（自动选阶段时已获取则跳过）
    if (!stageName.value) {
      try {
        const stages = await projectApi.getStages(projectId.value)
        const stage = stages?.list?.find(s => s.id === stageId.value)
        stageName.value = stage?.name || '未知阶段'
      } catch {
        stageName.value = '未知阶段'
      }
    }
  } catch (err) {
    error.value = err?.message || '页面数据加载失败，请刷新重试'
  } finally {
    loading.value = false
  }
}

function onFilterChange() {
  // 仅触发响应式重算，无需额外操作
}

// ===== 任务操作 =====

async function handleStart(taskId) {
  try {
    const result = await taskApi.startTask(taskId, { responsible_person: '业主' })
    ElMessage.success('任务已启动')
    // D13.2: 启动后检查关联知识是否含高风险，有则弹窗
    if (result && result.related_knowledge) {
      taskStartKnDialog.value.show(result.name || '', result.related_knowledge)
    }
    await loadData()
  } catch {
    // request 拦截器已处理错误提示
  }
}

function handlePause(taskId) {
  activeTaskId.value = taskId
  inputConfig.value = {
    title: '暂停任务',
    label: '请输入暂停原因',
    placeholder: '例如：等待材料到场',
    label2: '',
    placeholder2: '',
  }
  pendingAction.value = 'pause'
  inputVisible.value = true
}

async function handleResume(taskId) {
  try {
    await taskApi.resumeTask(taskId, {})
    ElMessage.success('任务已恢复')
    await loadData()
  } catch {
    // request 拦截器已处理错误提示
  }
}

function handleSubmit(taskId) {
  activeTaskId.value = taskId
  inputConfig.value = {
    title: '提交验收',
    label: '请输入执行摘要',
    placeholder: '描述本次任务完成情况',
    label2: '',
    placeholder2: '',
  }
  pendingAction.value = 'submit'
  inputVisible.value = true
}

function handleResubmit(taskId) {
  activeTaskId.value = taskId
  inputConfig.value = {
    title: '整改重新提交',
    label: '请输入整改执行摘要',
    placeholder: '描述本次整改完成情况',
    label2: '',
    placeholder2: '',
  }
  pendingAction.value = 'resubmit'
  inputVisible.value = true
}

async function onInputConfirm(result) {
  const taskId = activeTaskId.value
  const action = pendingAction.value
  try {
    if (action === 'pause') {
      await taskApi.pauseTask(taskId, { pause_reason: result.value })
      ElMessage.success('任务已暂停')
    } else if (action === 'submit') {
      await taskApi.submitTask(taskId, { execution_summary: result.value })
      ElMessage.success('已提交验收')
    } else if (action === 'resubmit') {
      await taskApi.resubmitTask(taskId, { execution_summary: result.value })
      ElMessage.success('已重新提交验收')
    }
    await loadData()
  } catch {
    // request 拦截器已处理错误提示
  } finally {
    pendingAction.value = null
  }
}

function goChecklist(taskId) {
  router.push({
    path: '/checklist',
    query: { task_id: taskId, project_id: projectId.value, stage_id: stageId.value },
  })
}

// ===== 弹窗 =====

function showDetail(taskId) {
  activeTaskId.value = taskId
  detailVisible.value = true
}

function showKnowledge(taskId) {
  activeTaskId.value = taskId
  knowledgeVisible.value = true
}

function onDetailShowKnowledge() {
  knowledgeVisible.value = true
}

onMounted(async () => {
  if (!projectId.value) {
    loading.value = false
    return
  }
  // 同步到 store（侧边栏导航依赖此 ID）
  projectStore.setCurrentProjectId(projectId.value)
  // 无 stage_id 时自动选择阶段
  if (!routeStageId.value) {
    try {
      const stages = await projectApi.getStages(projectId.value)
      const list = stages?.list || []
      // 优先级：当前进行中阶段 > 第一个未完成阶段 > 第一个阶段
      const current = list.find(s => s.status === 'in_progress')
                 || list.find(s => s.status !== 'completed')
                 || list[0]
      if (current) {
        autoStageId.value = current.id
        stageName.value = current.name || ''
      }
    } catch {
      // 阶段加载失败，不影响后续 loadData
    }
  }
  if (stageId.value) {
    loadData()
  } else {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.plan-page {
  max-width: $max-width;
  margin: 0 auto;
  padding: $spacing-4 $spacing-6;
  display: flex;
  flex-direction: column;
  gap: $spacing-4;

  @include respond-to(mobile) {
    padding: $spacing-3 $spacing-3;
    gap: $spacing-3;
  }
}

.loading-wrapper {
  padding: $spacing-8 $spacing-4;
}

.page-breadcrumb {
  font-size: $font-size-sm;
}

.stage-header-card {
  .stage-header-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: $spacing-2;
  }

  .stage-name { font-size: $font-size-xl; font-weight: 600; margin: 0; }

  .progress-row {
    display: flex;
    justify-content: space-between;
    margin-bottom: $spacing-1;
    font-size: $font-size-sm;
  }
}

.toolbar-card {
  .toolbar-row {
    display: flex;
    align-items: center;
    gap: $spacing-3;

    @include respond-to(mini) {
      flex-direction: column;
      align-items: stretch;
    }
  }

  .filter-chips {
    flex-shrink: 0;

    @include respond-to(mini) {
      :deep(.el-radio-group) {
        display: flex;
        flex-wrap: wrap;
      }
    }
  }

  .search-box {
    max-width: 240px;

    @include respond-to(mini) {
      max-width: none;
      width: 100%;
    }
  }
}

.task-list-card {
  .card-header-row {
    display: flex;
    align-items: center;
    justify-content: space-between;

    .card-title { font-weight: 600; }
    .card-count { color: $color-text-secondary; font-size: $font-size-sm; }
  }
}

.task-table {
  .task-name-cell {
    .task-sub-info {
      font-size: 12px;
      color: $color-text-secondary;
      margin-top: 2px;
    }

    .resource-badges {
      margin-top: 2px;
      display: flex;
      gap: 8px;
    }
  }

  .status-cell {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
  }

  .action-btns {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }

  .text-muted { color: $color-text-secondary; }
  .text-completed { color: $color-success; margin-left: 4px; }
}

// 移动端表格适配
@include respond-to(mobile) {
  :deep(.col-index) { display: none; }
  :deep(.col-actions) { .el-button { padding: 4px 8px; } }
}
</style>
