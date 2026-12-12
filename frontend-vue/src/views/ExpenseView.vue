<template>
  <div class="expense-page">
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
        <el-breadcrumb-item>费用档案</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 资金状态卡（V2.4.2） -->
      <el-card v-if="stats" shadow="never" class="budget-card">
        <template #header>
          <div class="budget-card-header">
            <span class="card-title">💰 资金状态</span>
            <el-button
              v-if="!hasProjectBudget"
              size="small"
              type="primary"
              plain
              @click="openBudgetDialog"
            >设置装修预算</el-button>
            <el-button
              v-else
              size="small"
              text
              @click="openBudgetDialog"
            >修改预算</el-button>
          </div>
        </template>

        <!-- 未设置预算引导 -->
        <template v-if="!hasProjectBudget">
          <div class="budget-empty">
            <div class="budget-empty-text">请设置装修预算，即可查看预算执行情况</div>
            <div class="budget-empty-sub">装修预算为空时，将无法计算预算执行率与剩余预算</div>
          </div>
        </template>

        <!-- 已设置预算 -->
        <template v-else>
          <div class="budget-stats">
            <div class="budget-stat-item">
              <div class="budget-stat-label">装修预算</div>
              <div class="budget-stat-value" style="color: #f59e0b">{{ formatMoney(projectBudget) }}</div>
            </div>
            <div class="budget-stat-item">
              <div class="budget-stat-label">已支付</div>
              <div class="budget-stat-value" style="color: #10b981">{{ formatMoney(totalPaid) }}</div>
            </div>
            <div class="budget-stat-item">
              <div class="budget-stat-label">待支付</div>
              <div class="budget-stat-value" style="color: #2f6fed">{{ formatMoney(unpaidAmount) }}</div>
            </div>
            <div class="budget-stat-item">
              <div class="budget-stat-label">剩余预算</div>
              <div class="budget-stat-value" style="color: #6366f1">{{ formatMoney(remainingBudget) }}</div>
            </div>
          </div>

          <!-- 预算执行率进度条 -->
          <div class="budget-progress">
            <div class="budget-progress-header">
              <span>预算执行率</span>
              <span class="budget-rate" :style="{ color: budgetStatusColor }">{{ budgetUsageRate }}%</span>
            </div>
            <el-progress
              :percentage="budgetUsageBar"
              :color="budgetStatusColor"
              :stroke-width="12"
              :show-text="false"
            />
            <div class="budget-status-tip" :style="{ color: budgetStatusColor }">
              {{ budgetStatusText }}
            </div>
          </div>
        </template>

        <!-- 辅助信息：费用总数 -->
        <div class="budget-meta">共 {{ stats.total || 0 }} 项费用 · 费用项预算合计 {{ formatMoney(totalBudget) }}</div>
      </el-card>

      <!-- 预算编辑弹窗 -->
      <el-dialog v-model="budgetDialogVisible" title="设置装修预算" width="420px" append-to-body>
        <el-form label-width="90px">
          <el-form-item label="装修预算">
            <el-input-number
              v-model="budgetInput"
              :min="0"
              :precision="2"
              :controls="false"
              placeholder="请输入装修总预算（元）"
              style="width: 100%"
            />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="budgetDialogVisible = false">取消</el-button>
          <el-button type="primary" :loading="budgetSaving" @click="saveBudget">保存</el-button>
        </template>
      </el-dialog>

      <!-- 费用分析卡片 -->
      <el-card v-if="categoryAnalysis.length > 0" shadow="never" class="analysis-card">
        <template #header>
          <span class="card-title">📊 费用分析</span>
        </template>
        <div v-if="topCategory" class="top-category">
          <div class="top-cat-item">
            <div class="top-cat-label">最大支出类别</div>
            <div class="top-cat-value" style="color: #f59e0b">{{ topCategory.category }}</div>
          </div>
          <div class="top-cat-item">
            <div class="top-cat-label">实际支出</div>
            <div class="top-cat-value">{{ formatMoney(topCategory.actual_amount) }}</div>
          </div>
          <div class="top-cat-item">
            <div class="top-cat-label">占比</div>
            <div class="top-cat-value" style="color: #2f6fed">{{ topCategoryPct }}%</div>
          </div>
        </div>
        <div class="cat-bars">
          <div v-for="cat in categoryAnalysis" :key="cat.category" class="cat-bar-item">
            <div class="cat-bar-header">
              <span class="cat-bar-name">{{ getCategoryIcon(cat.category) }} {{ cat.category }}</span>
              <span class="cat-bar-amount">
                <template v-if="cat.budget_amount > 0">
                  实际 {{ formatMoney(cat.actual_amount) }} / 预算 {{ formatMoney(cat.budget_amount) }} · {{ getCatUsageRate(cat) }}%
                </template>
                <template v-else>
                  {{ formatMoney(cat.actual_amount) }} ({{ getPct(cat.actual_amount) }}%) · {{ cat.count }}笔
                </template>
              </span>
            </div>
            <div class="cat-bar-track">
              <div class="cat-bar-fill" :style="{ width: getCatBarPct(cat) + '%', background: getCatBarColor(cat) }"></div>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 筛选+搜索栏 -->
      <el-card shadow="never" class="toolbar-card">
        <div class="toolbar-row">
          <el-input
            v-model="keyword"
            placeholder="搜索名称/付款对象"
            size="small"
            clearable
            style="flex: 1; min-width: 200px"
            @keyup.enter="applyKeyword"
          />
          <el-button size="small" @click="applyKeyword">🔍 搜索</el-button>
          <el-button type="primary" size="small" @click="showCreate">➕ 新增费用</el-button>
        </div>
        <div class="filter-row">
          <el-radio-group v-model="filterCategory" size="small" @change="loadExpenses">
            <el-radio-button value="">全部分类</el-radio-button>
            <el-radio-button
              v-for="c in EXPENSE_CATEGORIES"
              :key="c.key"
              :value="c.key"
            >{{ c.icon }} {{ c.key }}</el-radio-button>
          </el-radio-group>
        </div>
        <div class="filter-row">
          <el-radio-group v-model="filterStatus" size="small" @change="loadExpenses">
            <el-radio-button value="">全部状态</el-radio-button>
            <el-radio-button
              v-for="s in EXPENSE_STATUSES"
              :key="s.key"
              :value="s.key"
            >{{ s.icon }} {{ s.key }}</el-radio-button>
          </el-radio-group>
        </div>
        <div class="count-text">共 {{ expenses.length }} 项费用</div>
      </el-card>

      <!-- 费用列表 -->
      <el-card v-if="expenses.length > 0" shadow="never">
        <el-table :data="expenses" stripe class="expense-table">
          <el-table-column label="名称" min-width="160">
            <template #default="{ row }">
              <strong>{{ row.name }}</strong>
              <template v-if="row.event_id || row.material_id">
                <span class="link-tags">
                  <router-link
                    v-if="row.event_id"
                    :to="{ path: '/event', query: { id: projectId, highlight: row.event_id } }"
                    class="inner-link"
                  >🔗事件</router-link>
                  <router-link
                    v-if="row.material_id"
                    :to="{ path: '/material', query: { id: projectId } }"
                    class="inner-link"
                  >🧱材料</router-link>
                </span>
              </template>
            </template>
          </el-table-column>
          <el-table-column label="分类" width="100">
            <template #default="{ row }">
              <StatusBadge :status="row.category" :status-map="categoryMap" />
            </template>
          </el-table-column>
          <el-table-column label="预算金额" width="120">
            <template #default="{ row }">
              <span style="font-weight: 600; color: #f59e0b">{{ formatMoney(row.budget_amount ?? row.amount) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="实际支出" width="120">
            <template #default="{ row }">
              <span style="font-weight: 600; color: #2f6fed">{{ formatMoney(row.actual_amount ?? row.paid_amount ?? 0) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <StatusBadge :status="row.status" :status-map="statusMap" />
            </template>
          </el-table-column>
          <el-table-column label="付款对象" width="130">
            <template #default="{ row }">{{ row.payee || '-' }}</template>
          </el-table-column>
          <el-table-column label="记录人" width="90">
            <template #default="{ row }">{{ row.operator_display || row.operator || '-' }}</template>
          </el-table-column>
          <el-table-column label="操作" width="140" fixed="right">
            <template #default="{ row }">
              <el-button size="small" @click="showPayments(row)">💰</el-button>
              <el-button size="small" @click="showEdit(row.id)">✏️</el-button>
              <el-button size="small" type="danger" @click="doDelete(row.id)">🗑️</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <!-- 空数据 -->
      <EmptyState
        v-else
        mode="empty"
        icon="💰"
        title="暂无费用记录"
          description="记录每笔装修支出，掌握资金去向，所有费用会自动归入时间线"
        action-text="录入费用"
        @action="showCreate"
      />

      <!-- 费用编辑弹窗 -->
      <ExpenseDialog
        v-model="dialogVisible"
        :edit-id="editId"
        :project-id="projectId"
        @saved="onSaved"
      />

      <!-- 付款流水弹窗 -->
      <PaymentDialog
        v-model="paymentVisible"
        :expense-id="paymentExpense.id"
        :expense-name="paymentExpense.name"
        :budget-amount="paymentExpense.budget_amount"
        :paid-amount="paymentExpense.paid_amount"
        :refund-amount="paymentExpense.refund_amount"
        @saved="onPaymentSaved"
      />
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { expenseApi } from '@/api/expense'
import { projectApi } from '@/api/project'
import { useProjectStore } from '@/stores/project'
import { EXPENSE_CATEGORIES, EXPENSE_STATUSES } from '@/utils/constants'
import { formatMoney, formatDate, safeNumber } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import ExpenseDialog from '@/components/ExpenseDialog.vue'
import PaymentDialog from '@/components/PaymentDialog.vue'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

const projectId = computed(() => route.query.project_id || route.query.id || projectStore.currentProjectId || '')

const loading = ref(true)
const error = ref('')
const projectName = ref('')
const expenses = ref([])
const stats = ref(null)
const keyword = ref('')
const filterCategory = ref('')
const filterStatus = ref('')

const dialogVisible = ref(false)
const editId = ref('')

const paymentVisible = ref(false)
const paymentExpense = ref({})

// 常量映射（StatusBadge 需要 { text, type } 格式）
const categoryMap = computed(() => {
  const map = {}
  for (const c of EXPENSE_CATEGORIES) {
    map[c.key] = { text: c.key, type: c.type }
  }
  return map
})

const statusMap = computed(() => {
  const map = {}
  for (const s of EXPENSE_STATUSES) {
    map[s.key] = { text: s.key, type: s.type }
  }
  return map
})

// 统计金额计算
const totalBudget = computed(() => safeNumber(stats.value?.total_budget ?? stats.value?.total_amount))
const totalActual = computed(() => safeNumber(stats.value?.total_actual ?? stats.value?.total_amount ?? stats.value?.actual_amount))
const totalPaid = computed(() => safeNumber(stats.value?.total_paid ?? stats.value?.paid_amount))

// ===== V2.4.2 资金状态 =====
// 项目总预算（projects.budget_total），可能为 NULL（未设置）
const projectBudget = computed(() => safeNumber(stats.value?.budget_total))
const hasProjectBudget = computed(() => {
  return stats.value?.budget_total != null && stats.value?.budget_total !== ''
})
const remainingBudget = computed(() => {
  if (!hasProjectBudget.value) return 0
  return safeNumber(stats.value?.remaining_budget)
})
const budgetUsageRate = computed(() => {
  if (!hasProjectBudget.value) return 0
  return safeNumber(stats.value?.budget_usage_rate)
})
// 进度条百分比（el-progress 要求 0-100）
const budgetUsageBar = computed(() => {
  const rate = budgetUsageRate.value
  return Math.min(Math.max(rate, 0), 100)
})
const budgetStatus = computed(() => stats.value?.budget_status || 'normal')
const budgetStatusColor = computed(() => {
  const map = { normal: '#10b981', approaching: '#f59e0b', over: '#ef4444' }
  return map[budgetStatus.value] || '#10b981'
})
const budgetStatusText = computed(() => {
  const map = {
    normal: '正常：预算充足',
    approaching: '接近预算：请注意控制后续支出',
    over: '已超预算：请检查费用明细',
  }
  return map[budgetStatus.value] || ''
})
// 待支付（费用项维度，保持与已有 unpaid_amount 口径一致）
const unpaidAmount = computed(() => safeNumber(stats.value?.unpaid_amount))

// 预算编辑弹窗
const budgetDialogVisible = ref(false)
const budgetInput = ref(null)
const budgetSaving = ref(false)

function openBudgetDialog() {
  budgetInput.value = stats.value?.budget_total ?? null
  budgetDialogVisible.value = true
}

async function saveBudget() {
  if (budgetInput.value == null || budgetInput.value < 0) {
    ElMessage.warning('请输入有效的装修预算')
    return
  }
  budgetSaving.value = true
  try {
    await projectApi.updateBudget(projectId.value, budgetInput.value)
    ElMessage.success('装修预算已保存')
    budgetDialogVisible.value = false
    await loadData()
  } catch {
    ElMessage.error('保存失败，请重试')
  } finally {
    budgetSaving.value = false
  }
}

// 费用分析计算
const categoryAnalysis = computed(() => {
  const cats = stats.value?.by_category
  return Array.isArray(cats) ? cats : []
})

const topCategory = computed(() => categoryAnalysis.value.length > 0 ? categoryAnalysis.value[0] : null)

const topCategoryPct = computed(() => {
  if (!topCategory.value || totalActual.value === 0) return 0
  return Math.round(safeNumber(topCategory.value.actual_amount) / totalActual.value * 100)
})

const maxCatAmount = computed(() => {
  if (categoryAnalysis.value.length === 0) return 0
  return Math.max(...categoryAnalysis.value.map(c => safeNumber(c.actual_amount)))
})

function getPct(amount) {
  if (totalActual.value === 0) return 0
  return Math.round(safeNumber(amount) / totalActual.value * 100)
}

function getBarPct(amount) {
  if (maxCatAmount.value === 0) return 0
  return Math.round(safeNumber(amount) / maxCatAmount.value * 100)
}

// V2.4.2：分类预算执行率（预算>0 时展示）
function getCatUsageRate(cat) {
  const budget = safeNumber(cat.budget_amount)
  if (budget <= 0) return 0
  return Math.round(safeNumber(cat.actual_amount) / budget * 100)
}

// V2.4.2：分类进度条宽度（有预算用执行率，无预算用实际占比）
function getCatBarPct(cat) {
  const budget = safeNumber(cat.budget_amount)
  if (budget > 0) return Math.min(Math.max(getCatUsageRate(cat), 0), 100)
  return getBarPct(cat.actual_amount)
}

// V2.4.2：分类进度条颜色（按预算执行率三态）
function getCatBarColor(cat) {
  const budget = safeNumber(cat.budget_amount)
  if (budget <= 0) return '#2f6fed'
  const rate = getCatUsageRate(cat)
  if (rate >= 100) return '#ef4444'
  if (rate >= 80) return '#f59e0b'
  return '#10b981'
}

function getCategoryIcon(cat) {
  const c = EXPENSE_CATEGORIES.find(c => c.key === cat)
  return c?.icon || '📌'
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
    await Promise.all([loadExpenses(), loadStats()])
  } catch {
    error.value = '加载失败，请检查网络'
  } finally {
    loading.value = false
  }
}

async function loadExpenses() {
  try {
    const params = {}
    if (filterCategory.value) params.category = filterCategory.value
    if (filterStatus.value) params.status = filterStatus.value
    if (keyword.value) params.keyword = keyword.value
    const data = await expenseApi.list(projectId.value, params)
    expenses.value = data?.list || []
  } catch {
    expenses.value = []
  }
}

async function loadStats() {
  try {
    stats.value = await expenseApi.stats(projectId.value)
  } catch {
    stats.value = null
  }
}

function applyKeyword() {
  loadExpenses()
}

function showCreate() {
  editId.value = ''
  dialogVisible.value = true
}

function showEdit(id) {
  editId.value = id
  dialogVisible.value = true
}

function showPayments(row) {
  paymentExpense.value = {
    id: row.id,
    name: row.name,
    budget_amount: safeNumber(row.budget_amount ?? row.amount),
    paid_amount: safeNumber(row.paid_amount),
    refund_amount: safeNumber(row.refund_amount),
  }
  paymentVisible.value = true
}

function onSaved() {
  loadExpenses()
  loadStats()
}

function onPaymentSaved() {
  loadExpenses()
  loadStats()
}

async function doDelete(id) {
  try {
    await ElMessageBox.confirm(
      '确定删除此费用记录吗？删除后无法恢复。',
      '确认删除',
      { type: 'warning', confirmButtonText: '确定', cancelButtonText: '取消' },
    )
    await expenseApi.delete(id)
    ElMessage.success('费用已删除')
    loadExpenses()
    loadStats()
  } catch {
    // 用户取消
  }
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

.expense-page {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.loading-wrapper { padding: $spacing-6; }
.page-breadcrumb { margin-bottom: $spacing-2; }

.budget-card {
  .budget-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;

    .card-title { font-weight: 600; }
  }

  .budget-empty {
    padding: $spacing-4;
    text-align: center;
    background: $color-bg-secondary;
    border-radius: $radius-sm;

    .budget-empty-text {
      font-size: $font-size;
      font-weight: 600;
      color: $color-text;
    }
    .budget-empty-sub {
      margin-top: $spacing-1;
      font-size: $font-size-sm;
      color: $color-text-secondary;
    }
  }

  .budget-stats {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: $spacing-3;

    @include respond-to(mobile) {
      grid-template-columns: repeat(2, 1fr);
    }

    .budget-stat-item {
      .budget-stat-label {
        font-size: $font-size-sm;
        color: $color-text-secondary;
        margin-bottom: $spacing-1;
      }
      .budget-stat-value {
        font-size: $font-size-2xl;
        font-weight: 700;
        line-height: 1.2;
      }
    }
  }

  .budget-progress {
    margin-top: $spacing-4;
    padding: $spacing-3;
    background: $color-bg-secondary;
    border-radius: $radius-sm;

    .budget-progress-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: $spacing-2;
      font-size: $font-size-sm;
      color: $color-text-secondary;

      .budget-rate {
        font-size: $font-size-lg;
        font-weight: 700;
      }
    }

    .budget-status-tip {
      margin-top: $spacing-2;
      font-size: $font-size-sm;
      font-weight: 500;
    }
  }

  .budget-meta {
    margin-top: $spacing-3;
    font-size: $font-size-xs;
    color: $color-text-secondary;
  }
}

.analysis-card {
  .card-title { font-weight: 600; }
}

.top-category {
  display: flex;
  gap: $spacing-3;
  margin-bottom: $spacing-3;
  padding: $spacing-2;
  background: $color-bg-secondary;
  border-radius: $radius-sm;

  .top-cat-item {
    flex: 1;
    .top-cat-label { font-size: $font-size-xs; color: $color-text-secondary; }
    .top-cat-value { font-size: $font-size-lg; font-weight: 700; }
  }

  @include respond-to(mini) {
    flex-direction: column;
    gap: $spacing-1;
  }
}

.cat-bars {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.cat-bar-item {
  .cat-bar-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 4px;

    .cat-bar-name { font-size: $font-size-sm; font-weight: 600; }
    .cat-bar-amount { font-size: $font-size-sm; color: $color-text-secondary; }
  }

  .cat-bar-track {
    height: 8px;
    background: $color-bg;
    border-radius: 4px;
    overflow: hidden;
  }

  .cat-bar-fill {
    height: 100%;
    background: $color-primary;
    border-radius: 4px;
    transition: width 0.3s;
  }
}

.toolbar-card {
  .toolbar-row {
    display: flex;
    gap: $spacing-2;
    align-items: center;
    flex-wrap: wrap;
  }

  .filter-row {
    margin-top: $spacing-2;

    :deep(.el-radio-group) {
      flex-wrap: wrap;
    }
  }

  .count-text {
    margin-top: $spacing-2;
    font-size: $font-size-sm;
    color: $color-text-secondary;
  }
}

.link-tags {
  margin-left: $spacing-1;

  .inner-link {
    color: $color-primary;
    font-size: $font-size-xs;
    margin-right: $spacing-1;
  }
}

@include respond-to(mobile) {
  .expense-table {
    :deep(.el-table) { font-size: $font-size-sm; }
  }
}
</style>
