<template>
  <div class="material-page">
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
        <el-breadcrumb-item>材料档案</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 统计卡片 -->
      <div v-if="stats" class="stat-grid">
        <StatCard label="材料总数" :value="String(stats.total || 0)" />
        <StatCard label="总金额" :value="formatMoney(stats.total_amount)" color="#f59e0b" />
        <StatCard label="待购买" :value="String(byStatus('待购买'))" color="#6b7280" />
        <StatCard label="已安装" :value="String(byStatus('已安装'))" color="#10b981" />
      </div>

      <!-- 筛选+搜索栏 -->
      <el-card shadow="never" class="toolbar-card">
        <div class="toolbar-row">
          <el-input
            v-model="keyword"
            placeholder="搜索名称/品牌/型号"
            size="small"
            clearable
            style="flex: 1; min-width: 200px"
            @keyup.enter="applyKeyword"
          />
          <el-button size="small" @click="applyKeyword">🔍 搜索</el-button>
          <el-button type="primary" size="small" @click="showCreate">➕ 新增材料</el-button>
        </div>
        <div class="filter-row">
          <el-radio-group v-model="filterCategory" size="small" @change="loadMaterials">
            <el-radio-button value="">全部分类</el-radio-button>
            <el-radio-button
              v-for="c in MATERIAL_CATEGORIES"
              :key="c.key"
              :value="c.key"
            >{{ c.icon }} {{ c.key }}</el-radio-button>
          </el-radio-group>
        </div>
        <div class="filter-row">
          <el-radio-group v-model="filterStatus" size="small" @change="loadMaterials">
            <el-radio-button value="">全部状态</el-radio-button>
            <el-radio-button
              v-for="s in MATERIAL_STATUSES"
              :key="s.key"
              :value="s.key"
            >{{ s.icon }} {{ s.key }}</el-radio-button>
          </el-radio-group>
        </div>
        <div class="count-text">共 {{ materials.length }} 项材料</div>
      </el-card>

      <!-- 材料列表 -->
      <el-card v-if="materials.length > 0" shadow="never">
        <el-table :data="materials" stripe class="material-table">
          <el-table-column label="名称" min-width="160">
            <template #default="{ row }">
              <strong>{{ row.name }}</strong>
              <router-link
                v-if="row.event_id"
                :to="{ path: '/event', query: { id: projectId, highlight: row.event_id } }"
                class="inner-link"
              >🔗事件</router-link>
            </template>
          </el-table-column>
          <el-table-column label="分类" width="100">
            <template #default="{ row }">
              <StatusBadge :status="row.category" :status-map="categoryMap" />
            </template>
          </el-table-column>
          <el-table-column label="品牌/型号" min-width="140">
            <template #default="{ row }">{{ brandModel(row) }}</template>
          </el-table-column>
          <el-table-column label="规格" width="110">
            <template #default="{ row }">{{ row.specification || '-' }}</template>
          </el-table-column>
          <el-table-column label="数量" width="90">
            <template #default="{ row }">{{ formatQty(row) }}</template>
          </el-table-column>
          <el-table-column label="金额" width="110">
            <template #default="{ row }">
              <span style="font-weight: 600">{{ formatMoney(row.total_price) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <StatusBadge :status="row.status" :status-map="statusMap" />
            </template>
          </el-table-column>
          <el-table-column label="购买日期" width="120">
            <template #default="{ row }">{{ formatDate(row.purchase_date) || '-' }}</template>
          </el-table-column>
          <el-table-column label="操作" width="130" fixed="right">
            <template #default="{ row }">
              <el-button size="small" @click="showEdit(row.id)" title="编辑">✏️</el-button>
              <el-button size="small" type="info" @click="showKnowledge(row.id)" title="相关知识">📖</el-button>
              <el-button size="small" type="danger" @click="doDelete(row.id)" title="删除">🗑️</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <!-- 空数据 -->
      <EmptyState
        v-else
        mode="empty"
        icon="🧱"
        title="暂无材料记录"
          description="添加装修材料记录，跟踪采购进度，查看选购与验收知识"
        action-text="新增材料"
        @action="showCreate"
      />

      <!-- 弹窗 -->
      <MaterialDialog
        v-model="dialogVisible"
        :edit-id="editId"
        :project-id="projectId"
        @saved="onSaved"
      />
      <MaterialKnowledgeDialog
        v-model="knowledgeVisible"
        :material-id="knowledgeId"
      />
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { materialApi } from '@/api/material'
import { projectApi } from '@/api/project'
import { useProjectStore } from '@/stores/project'
import { MATERIAL_CATEGORIES, MATERIAL_STATUSES } from '@/utils/constants'
import { formatMoney, formatDate, safeNumber } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import StatCard from '@/components/StatCard.vue'
import MaterialDialog from '@/components/MaterialDialog.vue'
import MaterialKnowledgeDialog from '@/components/MaterialKnowledgeDialog.vue'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

const projectId = computed(() => route.query.project_id || route.query.id || projectStore.currentProjectId || '')

const loading = ref(true)
const error = ref('')
const projectName = ref('')
const materials = ref([])
const stats = ref(null)
const keyword = ref('')
const filterCategory = ref('')
const filterStatus = ref('')

const dialogVisible = ref(false)
const editId = ref('')
const knowledgeVisible = ref(false)
const knowledgeId = ref('')

// 常量映射（StatusBadge 需要 { text, type } 格式）
const categoryMap = computed(() => {
  const map = {}
  for (const c of MATERIAL_CATEGORIES) {
    map[c.key] = { text: c.key, type: c.type }
  }
  return map
})

const statusMap = computed(() => {
  const map = {}
  for (const s of MATERIAL_STATUSES) {
    map[s.key] = { text: s.key, type: s.type }
  }
  return map
})

function byStatus(key) {
  const bs = stats.value?.by_status
  if (bs && typeof bs === 'object') {
    return safeNumber(bs[key])
  }
  return 0
}

function brandModel(row) {
  const parts = [row.brand, row.model].filter(Boolean)
  return parts.length > 0 ? parts.join(' / ') : '-'
}

function formatQty(row) {
  if (row.quantity != null) {
    const qty = safeNumber(row.quantity)
    return row.unit ? `${qty}${row.unit}` : String(qty)
  }
  return '-'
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
    await Promise.all([loadMaterials(), loadStats()])
  } catch {
    error.value = '加载失败，请检查网络'
  } finally {
    loading.value = false
  }
}

async function loadMaterials() {
  try {
    const params = {}
    if (filterCategory.value) params.category = filterCategory.value
    if (filterStatus.value) params.status = filterStatus.value
    if (keyword.value) params.keyword = keyword.value
    const data = await materialApi.list(projectId.value, params)
    materials.value = data?.list || []
  } catch {
    materials.value = []
  }
}

async function loadStats() {
  try {
    stats.value = await materialApi.stats(projectId.value)
  } catch {
    stats.value = null
  }
}

function applyKeyword() {
  loadMaterials()
}

function showCreate() {
  editId.value = ''
  dialogVisible.value = true
}

function showEdit(id) {
  editId.value = id
  dialogVisible.value = true
}

function showKnowledge(id) {
  knowledgeId.value = id
  knowledgeVisible.value = true
}

function onSaved() {
  loadMaterials()
  loadStats()
}

async function doDelete(id) {
  try {
    await ElMessageBox.confirm(
      '确定删除此材料记录吗？删除后无法恢复。',
      '确认删除',
      { type: 'warning', confirmButtonText: '确定', cancelButtonText: '取消' },
    )
    await materialApi.delete(id)
    ElMessage.success('材料已删除')
    loadMaterials()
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

.material-page {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.loading-wrapper { padding: $spacing-6; }
.page-breadcrumb { margin-bottom: $spacing-2; }

.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: $spacing-2;

  @include respond-to(mobile) {
    grid-template-columns: repeat(2, 1fr);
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

.inner-link {
  color: $color-primary;
  font-size: $font-size-xs;
  margin-left: $spacing-1;
}

@include respond-to(mobile) {
  .material-table {
    :deep(.el-table) { font-size: $font-size-sm; }
  }
}
</style>
