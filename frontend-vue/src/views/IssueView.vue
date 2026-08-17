<template>
  <div class="issue-page">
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
      @action="loadIssues"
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
        <el-breadcrumb-item>问题管理</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 筛选栏 -->
      <el-card shadow="never" class="filter-card">
        <div class="filter-row">
          <div class="filter-left">
            <span class="filter-label">状态：</span>
            <el-radio-group v-model="filterStatus" size="small" @change="loadIssues">
              <el-radio-button
                v-for="f in ISSUE_STATUS_FILTERS"
                :key="f.value"
                :value="f.value"
              >{{ f.label }}</el-radio-button>
            </el-radio-group>
          </div>
          <el-button type="success" size="small" @click="showCreateForm">+ 新建问题</el-button>
        </div>
      </el-card>

      <!-- 问题列表 -->
      <el-card shadow="never" class="issue-list-card">
        <template #header>
          <div class="card-header-row">
            <span class="card-title">问题列表</span>
            <span class="card-count">共 {{ totalIssues }} 条</span>
          </div>
        </template>

        <el-table
          v-if="issues.length > 0"
          :data="issues"
          stripe
          class="issue-table"
        >
          <el-table-column type="index" label="序号" width="55" :class-name="'col-index'" />
          <el-table-column label="标题" min-width="200">
            <template #default="{ row }">
              <div class="issue-title-cell">
                <strong>{{ row.title }}</strong>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="严重度" width="80">
            <template #default="{ row }">
              <el-tag :type="severityType(row.severity)" size="small" effect="light">{{ severityText(row.severity) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="90" :class-name="'col-type'">
            <template #default="{ row }">
              {{ ISSUE_TYPES[row.issue_type] || row.issue_type }}
            </template>
          </el-table-column>
          <el-table-column label="状态" width="80">
            <template #default="{ row }">
              <StatusBadge :status="row.status" :status-map="ISSUE_STATUS" />
            </template>
          </el-table-column>
          <el-table-column label="发现时间" width="140">
            <template #default="{ row }">
              <span class="time-cell">{{ formatDateTime(row.discovered_at) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="240" :class-name="'col-actions'">
            <template #default="{ row }">
              <div class="action-btns">
                <el-button size="small" @click="showDetail(row.id)">详情</el-button>
                <el-button size="small" plain @click="showKnowledge(row.id)" title="相关知识">📖</el-button>

                <template v-if="row.status === 'pending'">
                  <el-button type="primary" size="small" @click="handleAssign(row.id)">指派整改</el-button>
                </template>
                <template v-else-if="row.status === 'in_rework'">
                  <el-button type="warning" size="small" @click="handleSubmitReview(row.id)">提交复核</el-button>
                </template>
                <template v-else-if="row.status === 'pending_review'">
                  <el-button type="success" size="small" @click="handleApprove(row.id)">通过</el-button>
                  <el-button type="danger" size="small" @click="handleReject(row.id)">驳回</el-button>
                </template>
                <template v-else-if="row.status === 'closed'">
                  <span class="text-closed">已关闭</span>
                </template>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <!-- 空状态 -->
        <EmptyState
          v-else
          mode="empty"
          icon="🔍"
          title="暂无问题记录"
          description="发现问题可在此记录、指派和追踪，系统会自动匹配知识库给你解决方案"
          action-text="+ 新建问题"
          @action="showCreateForm"
        />
      </el-card>
    </template>

    <!-- 详情弹窗 -->
    <IssueDetailDialog
      v-model="detailVisible"
      :issue-id="activeIssueId"
    />

    <!-- 知识弹窗 -->
    <IssueKnowledgeDialog
      v-model="knowledgeVisible"
      :issue-id="activeIssueId"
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

    <!-- 新建问题对话框 -->
    <el-dialog v-model="createFormVisible" title="新建问题" width="480px" :close-on-click-modal="true">
      <el-form :model="createForm" label-width="80px">
        <el-form-item label="标题" required>
          <el-input v-model="createForm.title" placeholder="问题标题" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input
            v-model="createForm.description"
            type="textarea"
            :rows="3"
            placeholder="问题描述"
          />
        </el-form-item>
        <el-form-item label="类型" required>
          <el-select v-model="createForm.issue_type" placeholder="选择类型" style="width: 100%">
            <el-option label="验收问题" value="inspection" />
            <el-option label="施工问题" value="construction" />
            <el-option label="合同问题" value="contract" />
            <el-option label="材料问题" value="material" />
            <el-option label="遗留问题" value="legacy" />
          </el-select>
        </el-form-item>
        <el-form-item label="严重度">
          <el-select v-model="createForm.severity" placeholder="选择严重度" style="width: 100%">
            <el-option label="普通" value="normal" />
            <el-option label="轻微" value="minor" />
            <el-option label="严重" value="severe" />
            <el-option label="紧急" value="urgent" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createFormVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!createForm.title.trim()" @click="createIssue">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, shallowRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { issueApi } from '@/api/issue'
import { useProjectStore } from '@/stores/project'
import { ISSUE_STATUS, ISSUE_SEVERITY, ISSUE_TYPES, ISSUE_STATUS_FILTERS } from '@/utils/constants'
import { formatDateTime } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import InputDialog from '@/components/InputDialog.vue'
import IssueDetailDialog from '@/components/IssueDetailDialog.vue'
import IssueKnowledgeDialog from '@/components/IssueKnowledgeDialog.vue'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

// project_id 来源优先级：route.query.project_id > route.query.id > projectStore.currentProjectId
const projectId = computed(() => route.query.project_id || route.query.id || projectStore.currentProjectId || '')

// 页面状态
const loading = ref(true)
const error = ref('')
const issues = ref([])
const totalIssues = ref(0)

// 筛选
const filterStatus = ref('')

// 弹窗
const detailVisible = ref(false)
const knowledgeVisible = ref(false)
const activeIssueId = ref('')
const inputVisible = ref(false)
const inputConfig = shallowRef({
  title: '', label: '', placeholder: '', label2: '', placeholder2: '',
})
const pendingAction = shallowRef(null)

// 新建表单
const createFormVisible = ref(false)
const createForm = ref({
  title: '',
  description: '',
  issue_type: 'inspection',
  severity: 'normal',
})

// 严重度映射
function severityText(s) {
  return ISSUE_SEVERITY[s]?.text || s || ''
}

function severityType(s) {
  return ISSUE_SEVERITY[s]?.type || 'info'
}

// 数据加载
async function loadIssues() {
  loading.value = true
  error.value = ''
  try {
    const params = filterStatus.value ? { status: filterStatus.value } : {}
    const data = await issueApi.getIssues(projectId.value, params)
    issues.value = data?.list || []
    totalIssues.value = data?.total || 0
  } catch (err) {
    error.value = err?.message || '加载失败，请检查网络后重试'
  } finally {
    loading.value = false
  }
}

// ===== 状态流转操作 =====

function handleAssign(issueId) {
  activeIssueId.value = issueId
  inputConfig.value = {
    title: '指派整改',
    label: '请输入整改计划',
    placeholder: '描述整改方案和措施',
    label2: '请输入整改负责人',
    placeholder2: '例如：张师傅',
  }
  pendingAction.value = 'assign'
  inputVisible.value = true
}

function handleSubmitReview(issueId) {
  activeIssueId.value = issueId
  inputConfig.value = {
    title: '提交复核',
    label: '请输入提交说明',
    placeholder: '描述整改完成情况',
    label2: '',
    placeholder2: '',
  }
  pendingAction.value = 'submitReview'
  inputVisible.value = true
}

async function handleApprove(issueId) {
  try {
    await issueApi.approveIssue(issueId, { operator: '业主' })
    ElMessage.success('Issue 已关闭')
    await loadIssues()
  } catch {
    // request 拦截器已处理错误提示
  }
}

function handleReject(issueId) {
  activeIssueId.value = issueId
  inputConfig.value = {
    title: '驳回整改',
    label: '请输入驳回说明',
    placeholder: '描述驳回原因和要求',
    label2: '',
    placeholder2: '',
  }
  pendingAction.value = 'reject'
  inputVisible.value = true
}

async function onInputConfirm(result) {
  const issueId = activeIssueId.value
  const action = pendingAction.value
  try {
    if (action === 'assign') {
      await issueApi.assignIssue(issueId, {
        rectification_plan: result.value,
        responsible_person: result.value2,
      })
      ElMessage.success('已指派整改')
    } else if (action === 'submitReview') {
      await issueApi.submitIssueReview(issueId, {
        content: result.value,
        operator: '业主',
      })
      ElMessage.success('已提交复核')
    } else if (action === 'reject') {
      await issueApi.rejectIssue(issueId, {
        content: result.value,
        operator: '业主',
      })
      ElMessage.success('已驳回，退回整改')
    }
    await loadIssues()
  } catch {
    // request 拦截器已处理错误提示
  } finally {
    pendingAction.value = null
  }
}

// ===== 新建问题 =====

function showCreateForm() {
  createForm.value = {
    title: '',
    description: '',
    issue_type: 'inspection',
    severity: 'normal',
  }
  createFormVisible.value = true
}

async function createIssue() {
  if (!createForm.value.title.trim()) {
    ElMessage.error('请填写标题')
    return
  }
  try {
    await issueApi.createIssue(projectId.value, {
      title: createForm.value.title.trim(),
      description: createForm.value.description.trim() || null,
      issue_type: createForm.value.issue_type,
      severity: createForm.value.severity,
      discovered_by: '业主',
    })
    ElMessage.success('问题已创建')
    createFormVisible.value = false
    await loadIssues()
  } catch {
    // request 拦截器已处理错误提示
  }
}

// ===== 弹窗 =====

function showDetail(issueId) {
  activeIssueId.value = issueId
  detailVisible.value = true
}

function showKnowledge(issueId) {
  activeIssueId.value = issueId
  knowledgeVisible.value = true
}

onMounted(() => {
  if (projectId.value) {
    loadIssues()
  } else {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.issue-page {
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

.filter-card {
  .filter-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: $spacing-2;
    flex-wrap: wrap;

    @include respond-to(mini) {
      flex-direction: column;
      align-items: stretch;
    }
  }

  .filter-left {
    display: flex;
    align-items: center;
    gap: $spacing-2;
    flex-wrap: wrap;

    @include respond-to(mini) {
      :deep(.el-radio-group) {
        display: flex;
        flex-wrap: wrap;
      }
    }
  }

  .filter-label {
    font-size: $font-size;
    color: $color-text-secondary;
  }
}

.issue-list-card {
  .card-header-row {
    display: flex;
    align-items: center;
    justify-content: space-between;

    .card-title { font-weight: 600; }
    .card-count { color: $color-text-secondary; font-size: $font-size-sm; }
  }
}

.issue-table {
  .issue-title-cell {
    .issue-desc-preview {
      font-size: 12px;
      color: $color-text-secondary;
      margin-top: 2px;
    }
  }

  .time-cell { font-size: 12px; }

  .action-btns {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }

  .text-closed { color: $color-success; }
}

// 移动端表格适配
@include respond-to(mobile) {
  :deep(.col-index) { display: none; }
  :deep(.col-type) { display: none; }
  :deep(.col-actions) { .el-button { padding: 4px 8px; } }
}

// 新建问题弹窗移动端
@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
