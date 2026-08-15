<template>
  <div class="detail-page">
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
      @action="loadAll"
    />

    <!-- 项目不存在 -->
    <EmptyState
      v-else-if="!project"
      mode="empty"
      icon="⚠️"
      title="项目不存在"
      action-text="返回首页"
      @action="router.push('/home')"
    />

    <!-- 正常渲染 -->
    <template v-else>
      <ProjectHeader :project="project" :project-id="projectId" @navigate="handleNavigate" @delete="handleDelete" />

      <DashboardStats :stats="dashboard" :project="project" @navigate="handleNavigatePath" />

      <StageNavCard :nav="dashboard?.stage_navigation" :project-id="projectId" @navigate="handleNavigate" />

      <TodoReminder :todos="todoItems" :project-id="projectId" />

      <el-row :gutter="16" class="detail-row">
        <el-col :xs="24" :lg="14">
          <StageTable :stages="stageList" :project-id="projectId" @navigate="handleNavigate" />
        </el-col>
        <el-col :xs="24" :lg="10">
          <RiskAnalysis :stats="dashboard" />
        </el-col>
      </el-row>

      <el-collapse v-model="activeCollapse" class="detail-collapse">
        <el-collapse-item title="装修记录时间线" name="timeline">
          <RenovationTimeline :timeline="timeline" mode="table" :project-id="projectId" />
        </el-collapse-item>
        <el-collapse-item title="装修日记" name="diary">
          <RenovationTimeline :timeline="timeline" mode="diary" :project-id="projectId" />
        </el-collapse-item>
        <el-collapse-item title="阶段指导" name="knowledge">
          <KnowledgePanel :knowledge="dashboard?.knowledge_recommendations" :tips-data="tipsData" />
        </el-collapse-item>
      </el-collapse>

      <ReportEntry :report="dashboard?.archive_report" @navigate="goArchiveReport" />
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { projectApi } from '@/api/project'
import { useProjectStore } from '@/stores/project'
import EmptyState from '@/components/EmptyState.vue'
import ProjectHeader from './components/ProjectHeader.vue'
import DashboardStats from './components/DashboardStats.vue'
import StageNavCard from './components/StageNavCard.vue'
import TodoReminder from './components/TodoReminder.vue'
import StageTable from './components/StageTable.vue'
import RiskAnalysis from './components/RiskAnalysis.vue'
import RenovationTimeline from './components/RenovationTimeline.vue'
import KnowledgePanel from './components/KnowledgePanel.vue'
import ReportEntry from './components/ReportEntry.vue'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

const projectId = computed(() => route.params.id)
const loading = ref(true)
const error = ref('')
const project = ref(null)
const dashboard = ref(null)
const stagesRaw = ref(null)
const activeCollapse = ref([])

// 待办列表 — 来自 dashboard.progress_summary.todo
const todoItems = computed(() => {
  return dashboard.value?.progress_summary?.todo || []
})

// 阶段列表 — 来自 projectApi.getStages() 的 list 字段
const stageList = computed(() => {
  return stagesRaw.value?.list || []
})

// 装修时间线 — 来自 dashboard.progress_summary.timeline
const timeline = computed(() => {
  return dashboard.value?.progress_summary?.timeline || []
})

// 阶段指导数据 — 合并 stage_tips 和 today_focus
const tipsData = computed(() => {
  if (!dashboard.value) return null
  return {
    stage_tips: dashboard.value.stage_tips || [],
    today_focus: dashboard.value.today_focus || [],
  }
})

onMounted(() => {
  loadAll()
})

async function loadAll() {
  loading.value = true
  error.value = ''

  try {
    // 阶段1：核心数据 — 项目信息（必须成功）
    const projectData = await projectApi.get(projectId.value)
    project.value = projectData
    loading.value = false

    // 同步到全局 store（侧边栏导航依赖此 ID）
    if (projectData) {
      projectStore.setCurrentProject(projectData)
    }

    // 阶段2：并行加载 dashboard/stats + stages（不阻塞首屏）
    const [dashData, stagesData] = await Promise.all([
      projectApi.getDashboardStats(projectId.value).catch(() => null),
      projectApi.getStages(projectId.value).catch(() => null),
    ])
    dashboard.value = dashData
    stagesRaw.value = stagesData
  } catch (err) {
    loading.value = false
    error.value = err?.message || '页面数据加载失败，请刷新重试'
  }
}

// 统一路由跳转处理
function handleNavigate(payload) {
  if (typeof payload === 'string') {
    router.push({ path: payload, query: { id: projectId.value } })
  } else if (payload?.path) {
    router.push({ path: payload.path, query: payload.query || {} })
  }
}

function handleNavigatePath(path) {
  router.push({ path, query: { id: projectId.value } })
}

function goArchiveReport() {
  router.push({ path: '/archive/report', query: { id: projectId.value } })
}

async function handleDelete() {
  try {
    await ElMessageBox.confirm(
      `确定要删除项目「${project.value?.name || ''}」吗？\n该操作将永久删除所有关联的阶段、任务、事件、图片、材料、费用和问题记录，且不可恢复！`,
      '删除确认',
      { type: 'warning', confirmButtonText: '确认删除', cancelButtonText: '取消', confirmButtonClass: 'el-button--danger' },
    )
  } catch {
    return
  }
  try {
    await projectApi.delete(projectId.value)
    ElMessage.success('项目已删除')
    projectStore.clearCurrentProject()
    router.replace('/home')
  } catch (err) {
    ElMessage.error(err?.message || '删除失败，请重试')
  }
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.detail-page {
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

.detail-row {
  margin-bottom: 0;

  @include respond-to(mobile) {
    .el-col + .el-col {
      margin-top: $spacing-3;
    }
  }
}

.detail-collapse {
  border-radius: $radius;
  overflow: hidden;

  :deep(.el-collapse-item__header) {
    font-weight: 600;
    font-size: $font-size-lg;
    padding-left: $spacing-4;
  }

  :deep(.el-collapse-item__content) {
    padding: $spacing-3 $spacing-4;
  }
}
</style>
