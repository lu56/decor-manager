<template>
  <div class="payout-shell">
    <!-- 独立顶栏 -->
    <header class="payout-header">
      <div class="brand">💰 装修支出台账</div>
      <div class="header-right">
        <span v-if="store.username" class="user">{{ store.username }}</span>
        <el-button size="small" @click="doLogout">退出</el-button>
      </div>
    </header>

    <main class="payout-main">
      <!-- 汇总卡 -->
      <div class="summary-row">
        <div class="s-card">
          <div class="s-label">总预算 <el-icon class="edit-icon" @click="openBudget"><EditPen /></el-icon></div>
          <div class="s-num">{{ fmtWan(summary.budget_total) }}</div>
        </div>
        <div class="s-card">
          <div class="s-label">总需支出</div>
          <div class="s-num">{{ fmtWan(summary.need_total) }}</div>
        </div>
        <div class="s-card highlight">
          <div class="s-label">已支付</div>
          <div class="s-num">{{ fmtWan(summary.paid_total) }}</div>
        </div>
        <div class="s-card" :class="{ warn: summary.budget_remaining < 0 }">
          <div class="s-label">总预算剩余</div>
          <div class="s-num">{{ fmtWan(summary.budget_remaining) }}</div>
        </div>
      </div>

      <!-- 工具条 -->
      <div class="toolbar">
        <el-input v-model="keyword" placeholder="搜索项目名…" clearable style="width: 220px" @input="debouncedLoad" />
        <div class="toolbar-actions">
          <el-button type="primary" @click="openItemCreate">+ 新建条目</el-button>
          <el-button :loading="exporting" @click="doExport">📥 导出 Excel</el-button>
        </div>
      </div>

      <!-- 条目表格 -->
      <el-table :data="items" v-loading="loading" border stripe row-key="id">
        <el-table-column type="expand">
          <template #default="{ row }">
            <div class="expand-box">
              <div class="expand-head">
                <span class="expand-title">{{ row.name }} — 支付明细</span>
                <el-button size="small" type="primary" @click="openRecordCreate(row)">+ 记一笔支付</el-button>
              </div>
              <el-table :data="recordsByItem(row.id)" border size="small">
                <el-table-column label="金额" width="140">
                  <template #default="{ row: r }">¥ {{ Number(r.amount).toLocaleString() }}</template>
                </el-table-column>
                <el-table-column label="支付日期" width="130">
                  <template #default="{ row: r }">{{ r.payment_date }}</template>
                </el-table-column>
                <el-table-column label="备注" min-width="120">
                  <template #default="{ row: r }">{{ r.remark || '-' }}</template>
                </el-table-column>
                <el-table-column label="记录人" width="90">
                  <template #default="{ row: r }">{{ r.operator || '-' }}</template>
                </el-table-column>
                <el-table-column label="操作" width="120" fixed="right">
                  <template #default="{ row: r }">
                    <el-button size="small" @click="openRecordEdit(r)">✏️</el-button>
                    <el-button size="small" type="danger" @click="doRecordDelete(r)">🗑️</el-button>
                  </template>
                </el-table-column>
              </el-table>
              <el-empty v-if="recordsByItem(row.id).length === 0" description="暂无支付记录" :image-size="48" />
            </div>
          </template>
        </el-table-column>
        <el-table-column label="序号" prop="seq" width="60" />
        <el-table-column label="项目" prop="name" min-width="130" />
        <el-table-column label="总需支出" min-width="150">
          <template #default="{ row }">
            <span>{{ row.is_estimate ? '预估 ' : '' }}{{ fmtWan(row.total_amount) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="已支付" min-width="140">
          <template #default="{ row }">{{ fmtWan(row.paid_total) }}</template>
        </el-table-column>
        <el-table-column label="剩余未付" min-width="140">
          <template #default="{ row }">
            <span :class="{ 'over-pay': row.remaining < 0 }">{{ fmtWan(row.remaining) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="笔数" prop="record_count" width="60" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="openRecordCreate(row)">付款</el-button>
            <el-button size="small" @click="openItemEdit(row)">改</el-button>
            <el-button size="small" type="danger" @click="doItemDelete(row)">删</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!loading && items.length === 0" description="还没有条目，点右上「+ 新建条目」开始" />
    </main>

    <!-- 条目弹窗 -->
    <el-dialog v-model="itemDialog.visible" :title="itemDialog.isEdit ? '修改条目' : '新建条目'" width="420px">
      <el-form :model="itemDialog.form" label-width="90px">
        <el-form-item label="项目名称">
          <el-input v-model="itemDialog.form.name" placeholder="如：装修公司 / 土建 / 门窗" maxlength="100" />
        </el-form-item>
        <el-form-item label="总需支出">
          <el-input-number v-model="itemDialog.form.total_amount" :min="0" :step="1000" style="width: 180px" />
          <span class="hint">元</span>
        </el-form-item>
        <el-form-item label="是否预估">
          <el-switch v-model="itemDialog.form.is_estimate" />
          <span class="hint">金额未最终确定时打开</span>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="itemDialog.form.remark" type="textarea" :rows="2" maxlength="500" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="itemDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveItem">保存</el-button>
      </template>
    </el-dialog>

    <!-- 支付弹窗 -->
    <el-dialog v-model="recordDialog.visible" :title="recordDialog.isEdit ? '修改支付' : `记一笔支付 — ${recordDialog.itemName}`" width="400px">
      <el-form :model="recordDialog.form" label-width="80px">
        <el-form-item label="金额">
          <el-input-number v-model="recordDialog.form.amount" :min="0.01" :step="1000" style="width: 180px" />
          <span class="hint">元</span>
        </el-form-item>
        <el-form-item label="支付日期">
          <el-date-picker v-model="recordDialog.form.payment_date" type="date" value-format="YYYY-MM-DD" style="width: 180px" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="recordDialog.form.remark" maxlength="500" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="recordDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveRecord">保存</el-button>
      </template>
    </el-dialog>

    <!-- 预算弹窗 -->
    <el-dialog v-model="budgetVisible" title="修改总预算" width="360px">
      <el-form label-width="80px">
        <el-form-item label="总预算">
          <el-input-number v-model="budgetForm.budget_total" :min="0" :step="10000" style="width: 200px" />
          <span class="hint">元</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="budgetVisible = false">取消</el-button>
        <el-button type="primary" @click="saveBudget">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import payoutApi from '@/payout/api'
import { usePayoutStore } from '@/payout/payoutStore'

const router = useRouter()
const store = usePayoutStore()

const loading = ref(false)
const saving = ref(false)
const exporting = ref(false)
const keyword = ref('')
const items = ref([])
const records = ref([])
const summary = ref({ budget_total: 650000, need_total: 0, paid_total: 0, budget_remaining: 650000, item_count: 0 })

const itemDialog = reactive({ visible: false, isEdit: false, editId: null, form: { name: '', total_amount: 0, is_estimate: false, remark: '' } })
const recordDialog = reactive({ visible: false, isEdit: false, editId: null, itemId: null, itemName: '', form: { amount: 0, payment_date: today(), remark: '' } })
const budgetVisible = ref(false)
const budgetForm = reactive({ budget_total: 650000 })

function today() {
  return new Date().toISOString().slice(0, 10)
}

function fmtWan(v) {
  const n = Number(v) || 0
  return `${n.toLocaleString('zh-CN')}${n ? `（${+(n / 10000).toFixed(4)}万）` : ''}`
}

function recordsByItem(itemId) {
  return records.value.filter(r => r.item_id === itemId)
}

let debounceTimer = null
function debouncedLoad() {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadAll, 300)
}

async function loadAll() {
  loading.value = true
  try {
    const [it, rs, sm] = await Promise.all([
      payoutApi.get('/api/payout/items', { params: keyword.value ? { keyword: keyword.value } : {} }),
      payoutApi.get('/api/payout/records'),
      payoutApi.get('/api/payout/summary'),
    ])
    items.value = it || []
    records.value = rs || []
    summary.value = sm || summary.value
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  const s = await store.checkSession().catch(() => ({ loggedIn: false }))
  if (!s.loggedIn) {
    router.replace('/payout/login')
    return
  }
  await loadAll()
})

async function doLogout() {
  await store.logout()
  router.replace('/payout/login')
}

// ---- 条目 ----
function openItemCreate() {
  itemDialog.isEdit = false
  itemDialog.editId = null
  itemDialog.form = { name: '', total_amount: 0, is_estimate: false, remark: '' }
  itemDialog.visible = true
}

function openItemEdit(row) {
  itemDialog.isEdit = true
  itemDialog.editId = row.id
  itemDialog.form = { name: row.name, total_amount: row.total_amount, is_estimate: row.is_estimate, remark: row.remark || '' }
  itemDialog.visible = true
}

async function saveItem() {
  if (!itemDialog.form.name.trim()) { ElMessage.warning('项目名称必填'); return }
  saving.value = true
  try {
    if (itemDialog.isEdit) {
      await payoutApi.put(`/api/payout/items/${itemDialog.editId}`, itemDialog.form)
      ElMessage.success('条目已更新')
    } else {
      await payoutApi.post('/api/payout/items', itemDialog.form)
      ElMessage.success('条目已创建')
    }
    itemDialog.visible = false
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally {
    saving.value = false
  }
}

async function doItemDelete(row) {
  await ElMessageBox.confirm(`删除「${row.name}」及其 ${row.record_count} 笔支付记录？`, '确认删除', { type: 'warning' })
  await payoutApi.delete(`/api/payout/items/${row.id}`)
  ElMessage.success('已删除')
  await loadAll()
}

// ---- 支付 ----
function openRecordCreate(row) {
  recordDialog.isEdit = false
  recordDialog.itemId = row.id
  recordDialog.itemName = row.name
  recordDialog.form = { amount: 0, payment_date: today(), remark: '' }
  recordDialog.visible = true
}

function openRecordEdit(r) {
  recordDialog.isEdit = true
  recordDialog.editId = r.id
  recordDialog.itemId = r.item_id
  recordDialog.itemName = r.item_name
  recordDialog.form = { amount: r.amount, payment_date: r.payment_date, remark: r.remark || '' }
  recordDialog.visible = true
}

async function saveRecord() {
  if (!recordDialog.form.amount || recordDialog.form.amount <= 0) { ElMessage.warning('金额必须大于 0'); return }
  saving.value = true
  try {
    if (recordDialog.isEdit) {
      await payoutApi.put(`/api/payout/records/${recordDialog.editId}`, recordDialog.form)
      ElMessage.success('支付已更新')
    } else {
      await payoutApi.post(`/api/payout/items/${recordDialog.itemId}/records`, recordDialog.form)
      ElMessage.success('已记录支付')
    }
    recordDialog.visible = false
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally {
    saving.value = false
  }
}

async function doRecordDelete(r) {
  await ElMessageBox.confirm(`删除这笔支付 ¥${r.amount}（${r.payment_date}）？`, '确认删除', { type: 'warning' })
  await payoutApi.delete(`/api/payout/records/${r.id}`)
  ElMessage.success('已删除')
  await loadAll()
}

// ---- 预算 ----
function openBudget() {
  budgetForm.budget_total = summary.value.budget_total
  budgetVisible.value = true
}

async function saveBudget() {
  await payoutApi.put('/api/payout/settings/budget', { budget_total: budgetForm.budget_total })
  ElMessage.success('总预算已更新')
  budgetVisible.value = false
  await loadAll()
}

// ---- 导出 ----
async function doExport() {
  exporting.value = true
  try {
    const res = await payoutApi.get('/api/payout/export', { responseType: 'blob' })
    const url = URL.createObjectURL(res)
    const a = document.createElement('a')
    a.href = url
    a.download = `装修支出表_${today().replace(/-/g, '')}.xlsx`
    a.click()
    URL.revokeObjectURL(url)
  } catch { /* 拦截器已提示 */ } finally {
    exporting.value = false
  }
}
</script>

<style scoped>
.payout-shell {
  min-height: 100vh;
  background: #f5f7fa;
  display: flex;
  flex-direction: column;
}

.payout-header {
  height: 52px;
  background: #2c3e50;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
}

.brand {
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 1px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user {
  font-size: 13px;
  opacity: 0.85;
}

.payout-main {
  flex: 1;
  width: 100%;
  max-width: 1100px;
  margin: 0 auto;
  padding: 20px;
}

.summary-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 14px;
  margin-bottom: 16px;
}

.s-card {
  background: #fff;
  border-radius: 8px;
  padding: 14px 18px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}

.s-card.highlight { border-top: 3px solid #409eff; }
.s-card.warn .s-num { color: #f56c6c; }

.s-label {
  font-size: 12px;
  color: #909399;
  display: flex;
  align-items: center;
  gap: 6px;
}

.edit-icon { cursor: pointer; color: #409eff; }

.s-num {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin-top: 6px;
  font-variant-numeric: tabular-nums;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  flex-wrap: wrap;
  gap: 10px;
}

.expand-box { padding: 8px 20px 16px; background: #fafbfd; }
.expand-head { display: flex; justify-content: space-between; align-items: center; margin: 6px 0; }
.expand-title { font-size: 13px; color: #606266; font-weight: 600; }

.hint { margin-left: 8px; font-size: 12px; color: #909399; }
.over-pay { color: #f56c6c; }
</style>
