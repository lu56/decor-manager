<template>
  <div class="po-shell">
    <!-- 顶栏 -->
    <header class="po-header">
      <div class="po-brand">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6l9-2v16l-9-2V6z"/><path d="M12 4l9 2v12l-9-2"/><path d="M12 22V4"/></svg>
        <span>装修支出台账</span>
      </div>
      <div class="po-header-right">
        <span v-if="store.displayName" class="po-user">{{ store.displayName }}</span>
        <button class="po-btn-ghost sm" @click="doLogout">退出</button>
      </div>
    </header>

    <main class="po-main">
      <!-- 汇总区 2x2 -->
      <section class="po-sum">
        <div class="po-sum-card">
          <span class="po-sum-label">总预算 <button class="po-edit" aria-label="修改总预算" @click="openBudget"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4L16.5 3.5z"/></svg></button></span>
          <span class="po-sum-num">{{ fmtWan(summary.budget_total) }}</span>
        </div>
        <div class="po-sum-card">
          <span class="po-sum-label">总需支出</span>
          <span class="po-sum-num">{{ fmtWan(summary.need_total) }}</span>
        </div>
        <div class="po-sum-card accent">
          <span class="po-sum-label">已支付</span>
          <span class="po-sum-num">{{ fmtWan(summary.paid_total) }}</span>
        </div>
        <div class="po-sum-card" :class="{ warn: summary.budget_remaining < 0 }">
          <span class="po-sum-label">预算剩余</span>
          <span class="po-sum-num">{{ fmtWan(summary.budget_remaining) }}</span>
        </div>
      </section>

      <!-- 工具条 -->
      <section class="po-toolbar">
        <button class="po-btn-primary po-add" @click="openItemCreate">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
          新建条目
        </button>
        <button class="po-btn-ghost" :disabled="exporting" @click="doExport">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><path d="M7 10l5 5 5-5"/><path d="M12 15V3"/></svg>
          {{ exporting ? '导出中…' : '导出' }}
        </button>
      </section>

      <!-- 搜索 -->
      <div class="po-search">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35"/></svg>
        <input v-model.trim="keyword" placeholder="搜索项目名" @input="debouncedLoad" />
        <button v-if="keyword" aria-label="清空搜索" @click="keyword = ''; loadAll()">✕</button>
      </div>

      <!-- 条目卡片流 -->
      <div v-if="items.length" class="po-list">
        <article v-for="it in items" :key="it.id" class="po-card">
          <div class="po-card-head" @click="toggle(it.id)">
            <div class="po-card-title">
              <span class="po-seq">{{ it.seq }}</span>
              <strong>{{ it.name }}</strong>
              <em v-if="it.is_estimate" class="po-tag">预估</em>
            </div>
            <div class="po-card-actions">
              <button class="po-mini" aria-label="记一笔支付" @click.stop="openRecordCreate(it)">付款</button>
              <button class="po-mini ghost" aria-label="编辑条目" @click.stop="openItemEdit(it)">改</button>
              <button class="po-mini danger" aria-label="删除条目" @click.stop="doItemDelete(it)">删</button>
              <svg class="po-caret" :class="{ open: expanded === it.id }" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
            </div>
          </div>

          <div class="po-card-body" @click="toggle(it.id)">
            <div class="po-progress" :style="{ width: progressPct(it) }" :class="{ over: it.paid_total > it.total_amount }" />
            <div class="po-nums">
              <div class="po-num">
                <span class="po-num-label">已付 {{ it.record_count }}笔</span>
                <span class="po-num-val">{{ fmtWan(it.paid_total) }}</span>
              </div>
              <div class="po-num">
                <span class="po-num-label">总需</span>
                <span class="po-num-val dim">{{ fmtWan(it.total_amount) }}</span>
              </div>
              <div class="po-num right">
                <span class="po-num-label">剩余</span>
                <span class="po-num-val" :class="{ over: it.remaining < 0 }">{{ fmtWan(it.remaining) }}</span>
              </div>
            </div>
          </div>

          <!-- 展开明细 -->
          <div v-if="expanded === it.id" class="po-detail">
            <button class="po-btn-primary po-pay" @click="openRecordCreate(it)">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
              记一笔支付
            </button>
            <div v-for="r in recordsByItem(it.id)" :key="r.id" class="po-rec">
              <div class="po-rec-row">
                <strong class="po-rec-amt">¥{{ r.amount.toLocaleString() }}</strong>
                <span class="po-rec-date">{{ r.payment_date }}</span>
              </div>
              <div class="po-rec-row sub">
                <span v-if="r.remark" class="po-rec-remark">{{ r.remark }}</span>
                <span v-else class="po-rec-remark dim">无备注</span>
                <span class="po-rec-meta">{{ r.operator_display || r.operator || '-' }}</span>
              </div>
              <!-- 凭证图 -->
              <div v-if="r.images && r.images.length" class="po-rec-imgs">
                <el-image v-for="img in r.images" :key="img.id" class="po-thumb"
                  :src="`/api/payout/images/${img.id}/file`"
                  :preview-src-list="r.images.map(i => `/api/payout/images/${i.id}/file`)"
                  :alt="img.file_name" fit="cover" lazy />
              </div>
              <div class="po-rec-ops">
                <label class="po-upload">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><path d="M17 8l-5-5-5 5"/><path d="M12 3v12"/></svg>
                  传凭证
                  <input type="file" accept="image/*" hidden @change="e => doUpload(r, e)" />
                </label>
                <button class="po-mini ghost" @click="openRecordEdit(r)">编辑</button>
                <button class="po-mini danger" @click="doRecordDelete(r)">删除</button>
              </div>
            </div>
            <p v-if="!recordsByItem(it.id).length" class="po-empty-hint">还没有支付记录，点上面按钮记第一笔</p>
          </div>
        </article>
      </div>

      <div v-else-if="!loading" class="po-empty">
        <svg viewBox="0 0 24 24" width="40" height="40" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6l9-2v16l-9-2V6z"/><path d="M12 4l9 2v12l-9-2"/><path d="M12 22V4"/></svg>
        <p>还没有条目，点「新建条目」开始记账</p>
      </div>

      <div v-if="loading" class="po-loading">加载中…</div>
    </main>

    <!-- 条目弹窗 -->
    <el-dialog v-model="itemDialog.visible" class="po-dialog" :title="itemDialog.isEdit ? '修改条目' : '新建条目'" width="92%" style="max-width:420px">
      <el-form :model="itemDialog.form" label-position="top">
        <el-form-item label="项目名称">
          <el-input v-model="itemDialog.form.name" placeholder="装修公司 / 土建 / 门窗" maxlength="100" />
        </el-form-item>
        <el-form-item label="总需支出（元）">
          <el-input-number v-model="itemDialog.form.total_amount" :min="0" :step="1000" style="width:100%" />
        </el-form-item>
        <el-form-item label="金额未最终确定（预估）">
          <el-switch v-model="itemDialog.form.is_estimate" />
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
    <el-dialog v-model="recordDialog.visible" class="po-dialog" :title="recordDialog.isEdit ? '修改支付' : `记一笔 — ${recordDialog.itemName}`" width="92%" style="max-width:400px">
      <el-form :model="recordDialog.form" label-position="top">
        <el-form-item label="金额（元）">
          <el-input-number v-model="recordDialog.form.amount" :min="0.01" :step="1000" style="width:100%" />
        </el-form-item>
        <el-form-item label="支付日期">
          <el-date-picker v-model="recordDialog.form.payment_date" type="date" value-format="YYYY-MM-DD" style="width:100%" />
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
    <el-dialog v-model="budgetVisible" class="po-dialog" title="修改总预算" width="90%" style="max-width:340px">
      <el-form label-position="top">
        <el-form-item label="总预算（元）">
          <el-input-number v-model="budgetForm.budget_total" :min="0" :step="10000" style="width:100%" />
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
const expanded = ref(null)
const items = ref([])
const records = ref([])
const summary = ref({ budget_total: 650000, need_total: 0, paid_total: 0, budget_remaining: 650000, item_count: 0 })

const itemDialog = reactive({ visible: false, isEdit: false, editId: null, form: { name: '', total_amount: 0, is_estimate: false, remark: '' } })
const recordDialog = reactive({ visible: false, isEdit: false, editId: null, itemId: null, itemName: '', form: { amount: 0, payment_date: today(), remark: '' } })
const budgetVisible = ref(false)
const budgetForm = reactive({ budget_total: 650000 })

function today() { return new Date().toISOString().slice(0, 10) }

function fmtWan(v) {
  const n = Number(v) || 0
  const sign = n < 0 ? '-' : ''
  return `${sign}${Math.abs(n).toLocaleString('zh-CN')}${Math.abs(n) ? `（${+(Math.abs(n) / 10000).toFixed(4)}万）` : ''}`
}

function progressPct(it) {
  if (!it.total_amount) return '0%'
  return `${Math.min(100, Math.round((it.paid_total / it.total_amount) * 100))}%`
}

function recordsByItem(itemId) { return records.value.filter(r => r.item_id === itemId) }

function toggle(id) { expanded.value = expanded.value === id ? null : id }

let debounceTimer = null
function debouncedLoad() { clearTimeout(debounceTimer); debounceTimer = setTimeout(loadAll, 300) }

async function loadAll() {
  loading.value = true
  try {
    const [it, rs, sm] = await Promise.all([
      payoutApi.get('/api/payout/items', { params: keyword.value ? { keyword: keyword.value } : {} }),
      payoutApi.get('/api/payout/records'),
      payoutApi.get('/api/payout/summary'),
    ])
    items.value = it || []
    records.value = (rs || []).map(r => ({ ...r, images: r.images || [] }))
    summary.value = sm || summary.value
  } finally { loading.value = false }
}

onMounted(async () => {
  const s = await store.checkSession().catch(() => ({ loggedIn: false }))
  if (!s.loggedIn) { router.replace('/payout/login'); return }
  await loadAll()
})

async function doLogout() { await store.logout(); router.replace('/payout/login') }

// ---- 条目 ----
function openItemCreate() {
  itemDialog.isEdit = false; itemDialog.editId = null
  itemDialog.form = { name: '', total_amount: 0, is_estimate: false, remark: '' }
  itemDialog.visible = true
}
function openItemEdit(row) {
  itemDialog.isEdit = true; itemDialog.editId = row.id
  itemDialog.form = { name: row.name, total_amount: row.total_amount, is_estimate: row.is_estimate, remark: row.remark || '' }
  itemDialog.visible = true
}
async function saveItem() {
  if (!itemDialog.form.name.trim()) { ElMessage.warning('项目名称必填'); return }
  saving.value = true
  try {
    if (itemDialog.isEdit) {
      await payoutApi.put(`/api/payout/items/${itemDialog.editId}`, itemDialog.form)
      ElMessage.success('已更新')
    } else {
      await payoutApi.post('/api/payout/items', itemDialog.form)
      ElMessage.success('已创建')
    }
    itemDialog.visible = false
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally { saving.value = false }
}
async function doItemDelete(row) {
  await ElMessageBox.confirm(`删除「${row.name}」及其 ${row.record_count} 笔支付记录？`, '确认删除', { type: 'warning', customClass: 'po-dialog' })
  await payoutApi.delete(`/api/payout/items/${row.id}`)
  ElMessage.success('已删除')
  await loadAll()
}

// ---- 支付 ----
function openRecordCreate(row) {
  recordDialog.isEdit = false
  recordDialog.itemId = row.id; recordDialog.itemName = row.name
  recordDialog.form = { amount: 0, payment_date: today(), remark: '' }
  recordDialog.visible = true
  expanded.value = row.id
}
function openRecordEdit(r) {
  recordDialog.isEdit = true; recordDialog.editId = r.id
  recordDialog.itemId = r.item_id; recordDialog.itemName = r.item_name
  recordDialog.form = { amount: r.amount, payment_date: r.payment_date, remark: r.remark || '' }
  recordDialog.visible = true
}
async function saveRecord() {
  if (!recordDialog.form.amount || recordDialog.form.amount <= 0) { ElMessage.warning('金额必须大于 0'); return }
  saving.value = true
  try {
    if (recordDialog.isEdit) {
      await payoutApi.put(`/api/payout/records/${recordDialog.editId}`, recordDialog.form)
      ElMessage.success('已更新')
    } else {
      await payoutApi.post(`/api/payout/items/${recordDialog.itemId}/records`, recordDialog.form)
      ElMessage.success('已记录')
    }
    recordDialog.visible = false
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally { saving.value = false }
}
async function doRecordDelete(r) {
  await ElMessageBox.confirm(`删除这笔支付 ¥${r.amount}（${r.payment_date}）？`, '确认删除', { type: 'warning', customClass: 'po-dialog' })
  await payoutApi.delete(`/api/payout/records/${r.id}`)
  ElMessage.success('已删除')
  await loadAll()
}

// ---- 凭证图 ----
async function doUpload(r, e) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f) return
  if (f.size > 20 * 1024 * 1024) { ElMessage.warning('最大 20MB'); return }
  const fd = new FormData()
  fd.append('file', f)
  try {
    await payoutApi.post(`/api/payout/records/${r.id}/images`, fd)
    ElMessage.success('凭证已上传')
    await loadAll()
  } catch { /* 拦截器已提示 */ }
}

// ---- 预算 / 导出 ----
function openBudget() { budgetForm.budget_total = summary.value.budget_total; budgetVisible.value = true }
async function saveBudget() {
  await payoutApi.put('/api/payout/settings/budget', { budget_total: budgetForm.budget_total })
  ElMessage.success('总预算已更新')
  budgetVisible.value = false
  await loadAll()
}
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
  } catch { /* 拦截器已提示 */ } finally { exporting.value = false }
}
</script>

<style scoped>
/* ===== 移动优先 · 深色金融风 ===== */
.po-shell {
  min-height: 100vh;
  min-height: 100dvh;
  background: #0f172a;
  color: #e2e8f0;
  --blue: #3b82f6;
  --green: #10b981;
  --red: #ef4444;
  --card: #1e293b;
  --line: rgba(148, 163, 184, 0.14);
}

/* 顶栏 */
.po-header {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 52px;
  padding: 0 16px;
  background: rgba(15, 23, 42, 0.92);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--line);
}

.po-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  font-size: 16px;
  color: #f8fafc;
}

.po-brand svg { color: var(--blue); }

.po-header-right { display: flex; align-items: center; gap: 10px; }
.po-user { font-size: 13px; color: #94a3b8; }
.po-btn-ghost.sm { min-height: 36px; padding: 0 12px; font-size: 13px; }

/* 主区：手机满宽，桌面窄栏居中 */
.po-main {
  max-width: 640px;
  margin: 0 auto;
  padding: 14px 14px 32px;
}

/* 汇总 2x2 */
.po-sum {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-bottom: 14px;
}

.po-sum-card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.po-sum-card.accent { box-shadow: inset 0 2px 0 0 var(--green); }
.po-sum-card.warn .po-sum-num { color: var(--red); }

.po-sum-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #94a3b8;
}

.po-edit {
  display: inline-flex;
  padding: 4px;
  border: none;
  background: none;
  color: var(--blue);
  cursor: pointer;
  border-radius: 6px;
}

.po-sum-num {
  font-size: 19px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: #f8fafc;
  line-height: 1.25;
  word-break: break-all;
}

/* 工具条 */
.po-toolbar { display: flex; gap: 10px; margin-bottom: 10px; }

.po-btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 44px;
  padding: 0 18px;
  border: none;
  border-radius: 12px;
  background: var(--blue);
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.2s;
}
.po-btn-primary:active { opacity: 0.85; }

.po-add { flex: 1; }

.po-btn-ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 44px;
  padding: 0 14px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--card);
  color: #cbd5e1;
  font-size: 14px;
  cursor: pointer;
  transition: background 0.2s;
}
.po-btn-ghost:active { background: #273449; }
.po-btn-ghost:disabled { opacity: 0.5; cursor: default; }

/* 搜索 */
.po-search {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 0 12px;
  margin-bottom: 14px;
  color: #64748b;
}
.po-search input {
  flex: 1;
  min-height: 44px;
  background: none;
  border: none;
  outline: none;
  color: #e2e8f0;
  font-size: 15px;
}
.po-search input::placeholder { color: #64748b; }
.po-search button { background: none; border: none; color: #64748b; font-size: 14px; padding: 8px; cursor: pointer; }

/* 条目卡片 */
.po-list { display: flex; flex-direction: column; gap: 12px; }

.po-card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 14px;
  overflow: hidden;
}

.po-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 12px 14px 4px;
  cursor: pointer;
}

.po-card-title { display: flex; align-items: center; gap: 8px; min-width: 0; }
.po-card-title strong { font-size: 16px; color: #f8fafc; }

.po-seq {
  flex-shrink: 0;
  width: 26px;
  height: 26px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  background: rgba(59, 130, 246, 0.15);
  color: var(--blue);
  font-size: 13px;
  font-weight: 700;
}

.po-tag {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(245, 158, 11, 0.15);
  color: #f59e0b;
  font-size: 11px;
  font-style: normal;
}

.po-card-actions { display: flex; align-items: center; gap: 8px; }

.po-caret { color: #64748b; transition: transform 0.25s; }
.po-caret.open { transform: rotate(180deg); }

.po-mini {
  min-height: 34px;
  padding: 0 12px;
  border: none;
  border-radius: 9px;
  background: var(--blue);
  color: #fff;
  font-size: 13px;
  cursor: pointer;
  transition: opacity 0.2s;
}
.po-mini:active { opacity: 0.8; }
.po-mini.ghost { background: rgba(148, 163, 184, 0.12); color: #cbd5e1; }
.po-mini.danger { background: rgba(239, 68, 68, 0.14); color: var(--red); }

/* 卡片主体：进度条 + 数字 */
.po-card-body { padding: 8px 14px 12px; cursor: pointer; }

.po-progress {
  height: 6px;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--green), #34d399);
  margin-bottom: 10px;
  transition: width 0.3s;
}
.po-progress.over { background: linear-gradient(90deg, var(--red), #f87171); }

.po-nums { display: flex; justify-content: space-between; gap: 10px; }

.po-num { display: flex; flex-direction: column; gap: 2px; }
.po-num.right { text-align: right; }

.po-num-label { font-size: 11px; color: #64748b; }

.po-num-val {
  font-size: 15px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: #f8fafc;
  white-space: nowrap;
}
.po-num-val.dim { color: #94a3b8; }
.po-num-val.over { color: var(--red); }

/* 展开明细 */
.po-detail { padding: 6px 14px 14px; border-top: 1px dashed var(--line); }

.po-pay { width: 100%; margin: 10px 0 12px; min-height: 42px; font-size: 14px; }

.po-rec {
  background: rgba(15, 23, 42, 0.45);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 10px 12px;
  margin-bottom: 10px;
}

.po-rec-row { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
.po-rec-amt { font-size: 17px; font-weight: 700; color: var(--green); font-variant-numeric: tabular-nums; }
.po-rec-date { font-size: 12px; color: #94a3b8; }

.po-rec-row.sub { margin-top: 2px; }
.po-rec-remark { font-size: 12px; color: #cbd5e1; }
.po-rec-remark.dim { color: #64748b; }
.po-rec-meta { font-size: 11px; color: #64748b; }

.po-rec-imgs { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }

.po-thumb {
  width: 64px;
  height: 64px;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid var(--line);
  cursor: zoom-in;
  background: #0f172a;
}

.po-rec-ops {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px dashed var(--line);
}

.po-upload {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-height: 34px;
  padding: 0 12px;
  border-radius: 9px;
  background: rgba(16, 185, 129, 0.14);
  color: var(--green);
  font-size: 13px;
  cursor: pointer;
}
.po-upload:active { opacity: 0.8; }

.po-empty-hint { text-align: center; font-size: 13px; color: #64748b; padding: 4px 0 2px; }

/* 空态 / 加载 */
.po-empty { text-align: center; color: #475569; padding: 48px 0; }
.po-empty svg { margin-bottom: 10px; }
.po-empty p { font-size: 14px; color: #64748b; }

.po-loading { text-align: center; color: #64748b; padding: 24px 0; font-size: 13px; }

/* 桌面增强 */
@media (min-width: 640px) {
  .po-main { padding-top: 20px; }
  .po-sum-card { padding: 14px 16px; }
  .po-sum-num { font-size: 22px; }
}
</style>

<style>
/* el-dialog/messagebox 挂在 body 下，scoped 管不到 ——
   用 .po-dialog 类精确限定作用范围，仅影响台账页面打开的弹窗，
   主系统的弹窗不受任何影响（零关联约束） */
.el-overlay .po-dialog { background: #1e293b; border: 1px solid rgba(148, 163, 184, 0.14); border-radius: 16px; }
.el-overlay .po-dialog .el-dialog__title { color: #f8fafc; }
.el-overlay .po-dialog .el-dialog__headerbtn .el-dialog__close { color: #94a3b8; }
.el-overlay .po-dialog .el-form-item__label { color: #cbd5e1; }
.el-overlay .po-dialog .el-input__wrapper,
.el-overlay .po-dialog .el-textarea__inner,
.el-overlay .po-dialog .el-input-number,
.el-overlay .po-dialog .el-select__wrapper { background: #0f172a; box-shadow: 0 0 0 1px rgba(148, 163, 184, 0.2) inset; }
.el-overlay .po-dialog .el-input__inner { color: #e2e8f0; }
.el-overlay .po-dialog .el-textarea__inner { color: #e2e8f0; }
.el-overlay .po-dialog .el-button--primary { background: #3b82f6; border-color: #3b82f6; }
.el-overlay .po-dialog .el-button--default { background: transparent; border-color: rgba(148,163,184,.3); color: #cbd5e1; }
.el-overlay .po-dialog .el-switch { --el-switch-off-color: #334155; }

/* 确认框（customClass 加在 el-message-box 上） */
.el-message-box.po-dialog { background: #1e293b; border: 1px solid rgba(148,163,184,.14); }
.el-message-box.po-dialog .el-message-box__title { color: #f8fafc; }
.el-message-box.po-dialog .el-message-box__message { color: #cbd5e1; }
.el-message-box.po-dialog .el-button--primary { background: #3b82f6; border-color: #3b82f6; }
.el-message-box.po-dialog .el-button--default { background: transparent; border-color: rgba(148,163,184,.3); color: #cbd5e1; }
</style>
