<template>
  <div class="checklist-page">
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
      v-else-if="!taskId"
      mode="error"
      icon="⚠️"
      title="缺少任务ID参数"
      description="请从装修计划页进入验收检查"
      action-text="返回首页"
      @action="router.push('/home')"
    />

    <!-- 正常渲染 -->
    <template v-else-if="task">
      <!-- 面包屑 -->
      <el-breadcrumb separator="/" class="page-breadcrumb">
        <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: '/plan', query: { stage_id: stageId, project_id: projectId } }">装修计划</el-breadcrumb-item>
        <el-breadcrumb-item>验收检查</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 任务信息卡片 -->
      <el-card shadow="never" class="info-card">
        <template #header>
          <div class="card-header-row">
            <span class="card-title">🔨 验收检查</span>
            <StatusBadge :status="task.status" :status-map="TASK_STATUS" />
          </div>
        </template>
        <div class="info-grid">
          <div class="info-item">
            <div class="info-label">任务名称</div>
            <div class="info-value">{{ task.name }}</div>
          </div>
          <div class="info-item">
            <div class="info-label">当前状态</div>
            <div class="info-value">
              <StatusBadge :status="task.status" :status-map="TASK_STATUS" />
            </div>
          </div>
          <div class="info-item">
            <div class="info-label">验收轮次</div>
            <div class="info-value">第 {{ checkRound }} 轮</div>
          </div>
          <div class="info-item">
            <div class="info-label">负责人</div>
            <div class="info-value">{{ task.responsible_person || '-' }}</div>
          </div>
        </div>
      </el-card>

      <!-- 检查项 -->
      <el-card shadow="never" class="checklist-card">
        <template #header>
          <div class="card-header-row">
            <span class="card-title">📋 检查项</span>
            <span class="header-count" v-if="items.length > 0">共 {{ items.length }} 项</span>
          </div>
        </template>

        <!-- 状态不允许 -->
        <EmptyState
          v-if="!canSubmit"
          mode="empty"
          icon="🔒"
          title="当前任务状态不允许提交验收检查"
          description="仅待验收或整改中状态可提交"
        />

        <!-- 无检查项 -->
        <template v-else-if="items.length === 0">
          <EmptyState
            mode="empty"
            icon="📝"
            title="该任务暂无检查项"
            description="无检查项的任务可直接通过验收"
            action-text="直接通过验收"
            @action="submitEmpty"
          />
        </template>

        <!-- 检查项列表 -->
        <template v-else>
          <!-- 统计条 -->
          <div class="stat-bar">
            <div class="stat-item">
              <span class="stat-num" style="color: var(--el-color-success)">{{ stats.pass }}</span>
              <span class="stat-label">通过</span>
            </div>
            <div class="stat-item">
              <span class="stat-num" style="color: var(--el-color-danger)">{{ stats.fail }}</span>
              <span class="stat-label">不通过</span>
            </div>
            <div class="stat-item">
              <span class="stat-num" style="color: var(--el-color-info)">{{ stats.na }}</span>
              <span class="stat-label">不适用</span>
            </div>
            <div class="stat-item">
              <span class="stat-num" style="color: var(--el-color-warning)">{{ stats.unfilled }}</span>
              <span class="stat-label">未填写</span>
            </div>
          </div>

          <!-- 批量操作 -->
          <div class="batch-row">
            <el-button size="small" type="success" @click="selectAllPass">✅ 全选通过</el-button>
            <el-button size="small" @click="clearAll">🔄 清空选择</el-button>
          </div>

          <!-- 检查项表格 -->
          <el-table :data="items" stripe class="checklist-table" row-key="checklist_template_id" :expand-row-keys="highRiskRowKeys">
            <el-table-column type="expand">
              <template #default="{ row, $index }">
                <div class="expand-detail">
                  <div v-if="row.check_method" class="detail-row">
                    <span class="detail-label">检查方法</span>
                    <span class="detail-text">{{ row.check_method }}</span>
                  </div>
                  <div v-if="row.acceptance_standard" class="detail-row">
                    <span class="detail-label">验收标准</span>
                    <span class="detail-text">{{ row.acceptance_standard }}</span>
                  </div>
                  <div v-if="row.common_problems" class="detail-row">
                    <span class="detail-label">常见问题</span>
                    <span class="detail-text">{{ row.common_problems }}</span>
                  </div>
                  <div v-if="row.rectification_method" class="detail-row">
                    <span class="detail-label">整改方式</span>
                    <span class="detail-text">{{ row.rectification_method }}</span>
                  </div>
                  <div v-if="row.knowledge_id" class="detail-row">
                    <span class="detail-label">知识编号</span>
                    <span class="detail-text">
                      <el-tag size="small" type="info" effect="plain">{{ row.knowledge_id }}</el-tag>
                      <el-button v-if="row.knowledge_id" text size="small" class="kn-detail-link" @click="goToKnowledgeDetail(row.knowledge_id)">查看详情 ></el-button>
                    </span>
                  </div>
                  <div v-if="row.latest_result" class="detail-row">
                    <span class="detail-label">上次结果</span>
                    <span class="detail-text">
                      <el-tag :type="row.latest_result.result === 'pass' ? 'success' : 'danger'" size="small">
                        {{ row.latest_result.result === 'pass' ? '通过' : '不通过' }}
                      </el-tag>
                      <span v-if="row.latest_result.checked_by" class="detail-meta">检查人: {{ row.latest_result.checked_by }}</span>
                    </span>
                  </div>
                </div>
              </template>
            </el-table-column>
            <el-table-column label="#" width="50" type="index" />
            <el-table-column label="检查项" min-width="160">
              <template #default="{ row }">
                <strong>{{ row.check_name || row.name || '检查项' }}</strong>
                <el-tag v-if="row.risk && row.risk.includes('高')" size="small" type="danger" effect="dark" class="risk-tag">高风险</el-tag>
                <el-tag v-else-if="row.risk && row.risk.includes('中')" size="small" type="warning" effect="plain" class="risk-tag">中风险</el-tag>
                <el-tag v-if="row.knowledge_id" size="small" type="info" effect="plain" class="knowledge-tag">📖</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="验收标准" min-width="200" show-overflow-tooltip>
              <template #default="{ row }">
                {{ row.acceptance_standard || row.description || row.standard || '-' }}
              </template>
            </el-table-column>
            <el-table-column label="结果" width="280">
              <template #default="{ row, $index }">
                <el-radio-group v-model="results[$index].result" @change="updateStats">
                  <el-radio value="pass">通过</el-radio>
                  <el-radio value="fail">不通过</el-radio>
                  <el-radio value="not_applicable">不适用</el-radio>
                </el-radio-group>
              </template>
            </el-table-column>
            <el-table-column label="备注" width="150">
              <template #default="{ $index }">
                <el-input
                  v-model="results[$index].remark"
                  size="small"
                  placeholder="备注"
                />
              </template>
            </el-table-column>
          </el-table>

          <!-- 提交区 -->
          <div class="submit-row">
            <div class="checked-by-wrap">
              <span class="checked-by-label">检查人：</span>
              <el-input v-model="checkedBy" size="small" style="width: 120px" placeholder="检查人" />
            </div>
            <el-button type="primary" @click="submitForm">📝 提交验收</el-button>
          </div>
        </template>
      </el-card>

      <!-- 验收历史 -->
      <el-card v-if="history.length > 0" shadow="never" class="history-card">
        <template #header>
          <div class="card-header-row">
            <span class="card-title">📜 验收历史</span>
            <span class="header-count">{{ history.length }} 条记录</span>
          </div>
        </template>
        <el-table :data="history" stripe size="small">
          <el-table-column label="#" width="50" type="index" />
          <el-table-column label="轮次" width="100">
            <template #default="{ row, $index }">第 {{ row.check_round || $index + 1 }} 轮</template>
          </el-table-column>
          <el-table-column label="检查人" width="120">
            <template #default="{ row }">{{ row.checked_by || '-' }}</template>
          </el-table-column>
          <el-table-column label="结果" width="100">
            <template #default="{ row }">
              <el-tag :type="row.result === 'pass' ? 'success' : 'danger'" size="small">
                {{ row.result === 'pass' ? '通过' : '未通过' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="时间" min-width="160">
            <template #default="{ row }">{{ formatDateTime(row.created_at || row.checked_at) }}</template>
          </el-table-column>
        </el-table>
      </el-card>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { taskApi } from '@/api/task'
import { checklistApi } from '@/api/checklist'
import { TASK_STATUS } from '@/utils/constants'
import { formatDateTime } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'

const route = useRoute()
const router = useRouter()

const taskId = computed(() => route.query.task_id || '')
const projectId = computed(() => route.query.project_id || route.query.id || '')
const stageId = computed(() => route.query.stage_id || '')

const loading = ref(true)
const error = ref('')
const task = ref(null)
const items = ref([])
const checkRound = ref(1)
const history = ref([])
const checkedBy = ref('业主')

// 每项结果: { result: '', remark: '' }
const results = reactive([])

const canSubmit = computed(() => {
  if (!task.value) return false
  return task.value.status === 'pending_inspection' || task.value.status === 'in_rework'
})

// D13.3: 高风险检查项默认展开
const highRiskRowKeys = computed(() => {
  return items.value
    .filter(item => item.risk && item.risk.includes('高'))
    .map(item => item.checklist_template_id)
})

const stats = computed(() => {
  let pass = 0, fail = 0, na = 0, unfilled = 0
  for (const r of results) {
    if (r.result === 'pass') pass++
    else if (r.result === 'fail') fail++
    else if (r.result === 'not_applicable') na++
    else unfilled++
  }
  return { pass, fail, na, unfilled }
})

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const [taskData, checklistData] = await Promise.all([
      taskApi.getTask(taskId.value),
      checklistApi.getByTask(taskId.value),
    ])

    if (!taskData) {
      error.value = '任务不存在或加载失败'
      return
    }

    task.value = taskData
    items.value = checklistData?.items || []
    checkRound.value = checklistData?.next_check_round || 1

    // 初始化结果数组
    results.length = 0
    for (const item of items.value) {
      const templateId = item.checklist_template_id || item.id || ''
      results.push({ checklist_template_id: templateId, result: '', remark: '' })
    }

    await loadHistory()
  } catch (err) {
    error.value = '加载异常：' + (err.message || '未知错误')
  } finally {
    loading.value = false
  }
}

async function loadHistory() {
  try {
    const data = await checklistApi.getHistory(taskId.value)
    history.value = data?.list || []
  } catch {
    history.value = []
  }
}

function updateStats() {
  // reactive 触发 computed，空函数即可
}

function selectAllPass() {
  for (const r of results) {
    r.result = 'pass'
  }
  ElMessage.success('已全选通过')
}

function clearAll() {
  for (const r of results) {
    r.result = ''
    r.remark = ''
  }
}

function goToKnowledgeDetail(knId) {
  router.push(`/knowledge/${knId}`)
}

async function submitForm() {
  if (!checkedBy.value.trim()) {
    ElMessage.error('请填写检查人')
    return
  }

  const filledResults = results.filter(r => r.result)
  const unfilledCount = results.length - filledResults.length

  // 未填写提醒
  if (unfilledCount > 0) {
    try {
      await ElMessageBox.confirm(
        `还有 ${unfilledCount} 项未填写检查结果，未填写项将不提交。确定继续吗？`,
        '未填写提醒',
        { type: 'warning', confirmButtonText: '继续', cancelButtonText: '取消' },
      )
    } catch {
      return
    }
  }

  // 提交前确认
  const passCount = filledResults.filter(r => r.result === 'pass').length
  const failCount = filledResults.filter(r => r.result === 'fail').length
  try {
    await ElMessageBox.confirm(
      `即将提交验收：\n通过：${passCount} 项\n不通过：${failCount} 项\n确定提交吗？`,
      '提交确认',
      { type: 'info', confirmButtonText: '确定提交', cancelButtonText: '取消' },
    )
  } catch {
    return
  }

  try {
    const result = await checklistApi.submit(taskId.value, {
      checked_by: checkedBy.value.trim(),
      results: filledResults.map(r => ({
        checklist_template_id: r.checklist_template_id,
        result: r.result,
        remark: r.remark?.trim() || null,
      })),
    })

    if (result?.verification_result === 'pass') {
      ElMessage.success('验收通过！任务已完成')
    } else {
      ElMessage.success('验收未通过，已自动创建 Issue')
    }
    await loadData()
  } catch (err) {
    ElMessage.error('提交失败：' + (err.message || '未知错误'))
  }
}

async function submitEmpty() {
  try {
    await ElMessageBox.confirm(
      '该任务无检查项，确认直接通过验收吗？',
      '确认验收',
      { type: 'info', confirmButtonText: '确定', cancelButtonText: '取消' },
    )
  } catch {
    return
  }

  try {
    await checklistApi.submit(taskId.value, {
      checked_by: checkedBy.value.trim() || '业主',
      results: [],
    })
    ElMessage.success('验收通过！任务已完成')
    await loadData()
  } catch (err) {
    ElMessage.error('提交失败：' + (err.message || '未知错误'))
  }
}

onMounted(() => {
  if (taskId.value) {
    loadData()
  } else {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.checklist-page {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.loading-wrapper { padding: $spacing-6; }
.page-breadcrumb { margin-bottom: $spacing-2; }

.card-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;

  .card-title {
    font-size: $font-size-lg;
    font-weight: 600;
  }

  .header-count {
    font-size: $font-size-sm;
    color: $color-text-secondary;
  }
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: $spacing-3;

  @include respond-to(mobile) {
    grid-template-columns: repeat(2, 1fr);
  }

  @include respond-to(mini) {
    grid-template-columns: 1fr;
  }
}

.info-item {
  .info-label {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-bottom: 2px;
  }
  .info-value {
    font-size: $font-size;
    font-weight: 500;
  }
}

.stat-bar {
  display: flex;
  gap: $spacing-4;
  padding: $spacing-2 $spacing-3;
  background: $color-bg;
  border-radius: $radius-sm;
  margin-bottom: $spacing-3;

  .stat-item {
    display: flex;
    align-items: baseline;
    gap: 4px;

    .stat-num {
      font-size: $font-size-xl;
      font-weight: 700;
    }

    .stat-label {
      font-size: $font-size-sm;
      color: $color-text-secondary;
    }
  }
}

.batch-row {
  display: flex;
  gap: $spacing-2;
  margin-bottom: $spacing-3;
}

.checklist-table {
  :deep(.el-radio-group) {
    display: flex;
    flex-wrap: wrap;
    gap: $spacing-1;
  }

  .knowledge-tag {
    margin-left: 4px;
    cursor: help;
  }

  .risk-tag {
    margin-left: 4px;
  }
}

.expand-detail {
  padding: $spacing-2 $spacing-4;
  display: flex;
  flex-direction: column;
  gap: $spacing-2;

  .detail-row {
    display: flex;
    gap: $spacing-2;
    align-items: flex-start;

    .detail-label {
      flex-shrink: 0;
      width: 70px;
      font-size: $font-size-xs;
      color: $color-text-secondary;
      text-align: right;
    }

      .detail-text {
        font-size: $font-size-sm;
        color: $color-text;
        flex: 1;

        .kn-detail-link {
          margin-left: $spacing-1;
          color: $color-primary;
        }

        .detail-meta {
        margin-left: $spacing-2;
        color: $color-text-secondary;
        font-size: $font-size-xs;
      }
    }
  }
}

.submit-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: $spacing-4;
  padding-top: $spacing-3;
  border-top: 1px solid $color-border;

  .checked-by-wrap {
    display: flex;
    align-items: center;
    gap: $spacing-1;

    .checked-by-label {
      font-size: $font-size;
      white-space: nowrap;
    }
  }

  @include respond-to(mobile) {
    flex-direction: column;
    gap: $spacing-2;
    align-items: stretch;

    .checked-by-wrap {
      justify-content: flex-start;
    }
  }
}

.history-card {
  margin-top: $spacing-2;
}
</style>
