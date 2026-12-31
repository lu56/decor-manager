<template>
  <div class="po-page" v-if="e">
    <button class="po-back" @click="$router.back()">← 返回</button>
    <div class="po-card po-head-card">
      <div class="po-head-top">
        <h2 class="po-head-name">{{ e.name }}</h2>
        <span class="po-pill" :class="statusClass(e.status)">{{ e.status }}</span>
      </div>
      <p class="po-head-meta">
        {{ e.stage_name || '未分阶段' }} · {{ e.category_name || '未分类' }}{{ e.vendor ? ` · ${e.vendor}` : '' }}{{ e.expense_date ? ` · ${e.expense_date}` : '' }}
      </p>
      <div class="po-head-nums">
        <div><i>合同金额</i><b class="po-num">{{ money(e.contract_amount) }}</b></div>
        <div><i>已付款</i><b class="po-num po-num-accent">{{ money(e.paid) }}</b></div>
        <div><i>退款</i><b class="po-num po-num-green">{{ money(e.refund) }}</b></div>
        <div><i>净支出</i><b class="po-num">{{ money(e.net) }}</b></div>
        <div><i>待付款</i><b class="po-num" :class="e.pending > 0 ? 'po-num-red' : ''">{{ money(e.pending) }}</b></div>
      </div>
      <div class="po-head-progress">
        <div class="po-head-bar"><div class="po-head-fill" :style="{ width: pct }" /></div>
        <span>付款进度 {{ pct }}</span>
      </div>
      <p v-if="e.remark" class="po-head-remark">{{ e.remark }}</p>
      <div class="po-head-actions">
        <button class="po-btn po-btn-sm" @click="openExpenseEdit">编辑信息</button>
        <button class="po-btn po-btn-sm po-btn-accent" @click="payDlg = true">记一笔付款</button>
        <button class="po-btn po-btn-sm po-btn-green" @click="refundDlg = true">记退款</button>
        <button class="po-btn po-btn-sm po-btn-ghost po-del" @click="onDelete">删除费用</button>
      </div>
    </div>

    <!-- 付款列表 -->
    <h3 class="po-section-title">付款记录（{{ e.payments.length }} 笔）</h3>
    <div class="po-card" v-if="e.payments.length">
      <div v-for="p in e.payments" :key="p.id" class="po-item-row">
        <span class="po-pill po-pill-accent">{{ p.pay_type }}</span>
        <b class="po-item-amt po-num">{{ money(p.amount) }}</b>
        <span class="po-item-meta">{{ p.pay_date }}{{ p.pay_method ? ` · ${p.pay_method}` : '' }}{{ p.remark ? ` · ${p.remark}` : '' }}</span>
        <span class="po-item-meta po-op">{{ p.operator_display || p.operator || '—' }}</span>
        <span class="po-item-btns">
          <button class="po-linkbtn" @click="editPayment(p)">改</button>
          <button class="po-linkbtn po-link-red" @click="delPayment(p)">删</button>
        </span>
      </div>
    </div>
    <p v-else class="po-empty">还没有付款记录，点上方「记一笔付款」开始（定金 / 进度款 / 尾款各记一笔即可）</p>

    <!-- 退款列表 -->
    <h3 class="po-section-title">退款 / 收入（{{ e.refunds.length }} 笔）</h3>
    <div class="po-card" v-if="e.refunds.length">
      <div v-for="r in e.refunds" :key="r.id" class="po-item-row">
        <span class="po-pill po-pill-green">退款</span>
        <b class="po-item-amt po-num po-num-green">{{ money(r.amount) }}</b>
        <span class="po-item-meta">{{ r.refund_date }}{{ r.refund_source ? ` · ${r.refund_source}` : '' }}{{ r.refund_method ? ` · ${r.refund_method}` : '' }}</span>
        <span class="po-item-meta po-op">{{ r.operator_display || r.operator || '—' }}</span>
        <span class="po-item-btns">
          <button class="po-linkbtn" @click="editRefund(r)">改</button>
          <button class="po-linkbtn po-link-red" @click="delRefund(r)">删</button>
        </span>
      </div>
    </div>
    <p v-else class="po-empty">暂无退款。退款单独记录，不会改动上面的原始支出金额。</p>

    <!-- 凭证图集 -->
    <h3 class="po-section-title">票据凭证（{{ e.images.length }} 张）</h3>
    <div class="po-card">
      <div class="po-cards-grid">
        <div v-for="g in e.images" :key="g.id" class="po-photo">
          <img :src="imgUrl(g.id)" :alt="g.file_name" @click="previewUrl = imgUrl(g.id); previewShow = true">
          <button class="po-photo-del" @click="delImage(g)">×</button>
          <span class="po-photo-name" :title="g.file_name">{{ g.file_name }}</span>
        </div>
        <button class="po-photo-add" :disabled="uploading" @click="pick()">
          {{ uploading ? '上传中…' : '+ 上传凭证' }}
        </button>
      </div>
      <p class="po-upload-hint">支持合同、收据、付款截图、商品照片，jpg/png/webp 等 ≤20MB，可多张</p>
    </div>

    <!-- 全屏预览 -->
    <div v-if="previewShow" class="po-preview" @click="previewShow = false">
      <img :src="previewUrl">
      <p>点击任意处关闭</p>
    </div>

    <!-- 编辑费用 -->
    <ExpenseDialog ref="dlg" :stages="allStages" @saved="load(true)" />

    <!-- 记付款 -->
    <el-dialog v-model="payDlg" title="记一笔付款" width="92%" class="po-dialog" :close-on-click-modal="false">
      <div class="po-grid-2">
        <label class="po-field">
          <span class="po-label">付款类型</span>
          <select v-model="payForm.pay_type" class="po-select">
            <option v-for="t in payTypes" :key="t" :value="t">{{ t }}</option>
          </select>
        </label>
        <label class="po-field">
          <span class="po-label">金额 *</span>
          <input v-model.number="payForm.amount" type="number" min="0.01" step="0.01" class="po-input" required>
        </label>
      </div>
      <div class="po-grid-2">
        <label class="po-field">
          <span class="po-label">付款日期</span>
          <input v-model="payForm.pay_date" type="date" class="po-input">
        </label>
        <label class="po-field">
          <span class="po-label">付款方式</span>
          <select v-model="payForm.pay_method" class="po-select">
            <option value="">不填</option>
            <option v-for="m in payMethods" :key="m" :value="m">{{ m }}</option>
          </select>
        </label>
      </div>
      <label class="po-field">
        <span class="po-label">备注</span>
        <input v-model.trim="payForm.remark" class="po-input" maxlength="200" placeholder="选填">
      </label>
      <template #footer>
        <button class="po-btn po-btn-ghost" @click="payDlg = false">取消</button>
        <button class="po-btn" @click="savePayment">记一笔付款</button>
      </template>
    </el-dialog>
    <!-- 改付款 -->
    <el-dialog v-model="payEditDlg" title="修改付款" width="92%" class="po-dialog" :close-on-click-modal="false">
      <span class="po-pill po-pill-accent" style="margin-bottom:8px">{{ editingPayment?.pay_type }}</span>
      <div class="po-grid-2">
        <label class="po-field"><span class="po-label">金额</span>
          <input v-model.number="payForm.amount" type="number" min="0.01" step="0.01" class="po-input"></label>
        <label class="po-field"><span class="po-label">付款日期</span>
          <input v-model="payForm.pay_date" type="date" class="po-input"></label>
      </div>
      <div class="po-grid-2">
        <label class="po-field"><span class="po-label">付款方式</span>
          <select v-model="payForm.pay_method" class="po-select">
            <option value="">不填</option>
            <option v-for="m in payMethods" :key="m" :value="m">{{ m }}</option>
          </select></label>
        <label class="po-field"><span class="po-label">备注</span>
          <input v-model.trim="payForm.remark" class="po-input" maxlength="200"></label>
      </div>
      <template #footer>
        <button class="po-btn po-btn-ghost" @click="payEditDlg = false">取消</button>
        <button class="po-btn" @click="savePayment">保存</button>
      </template>
    </el-dialog>

    <!-- 记退款 -->
    <el-dialog v-model="refundDlg" title="记退款 / 收入" width="92%" class="po-dialog" :close-on-click-modal="false">
      <div class="po-grid-2">
        <label class="po-field"><span class="po-label">名称 *</span>
          <input v-model.trim="refundForm.name" class="po-input" maxlength="100" placeholder="例：瓷砖退货退款" required></label>
        <label class="po-field"><span class="po-label">金额 *</span>
          <input v-model.number="refundForm.amount" type="number" min="0.01" step="0.01" class="po-input" required></label>
      </div>
      <div class="po-grid-2">
        <label class="po-field"><span class="po-label">到账日期</span>
          <input v-model="refundForm.refund_date" type="date" class="po-input"></label>
        <label class="po-field"><span class="po-label">退款方式</span>
          <select v-model="refundForm.refund_method" class="po-select">
            <option value="">不填</option>
            <option v-for="m in payMethods" :key="m" :value="m">{{ m }}</option>
          </select></label>
      </div>
      <label class="po-field"><span class="po-label">退款来源说明</span>
        <input v-model.trim="refundForm.refund_source" class="po-input" maxlength="100" placeholder="例：商家退回多付的进度款"></label>
      <label class="po-field"><span class="po-label">备注</span>
        <input v-model.trim="refundForm.remark" class="po-input" maxlength="200"></label>
      <p class="po-hint-block">本退款将关联到「{{ e.name }}」，归属阶段 {{ e.stage_name || '未分阶段' }}；金额单列，不冲改原支出。</p>
      <template #footer>
        <button class="po-btn po-btn-ghost" @click="refundDlg = false">取消</button>
        <button class="po-btn po-btn-green" @click="saveRefund">记退款</button>
      </template>
    </el-dialog>
    <!-- 改退款 -->
    <el-dialog v-model="refundEditDlg" title="修改退款" width="92%" class="po-dialog" :close-on-click-modal="false">
      <div class="po-grid-2">
        <label class="po-field"><span class="po-label">金额</span>
          <input v-model.number="refundForm.amount" type="number" min="0.01" step="0.01" class="po-input"></label>
        <label class="po-field"><span class="po-label">到账日期</span>
          <input v-model="refundForm.refund_date" type="date" class="po-input"></label>
      </div>
      <label class="po-field"><span class="po-label">退款来源</span>
        <input v-model.trim="refundForm.refund_source" class="po-input" maxlength="100"></label>
      <template #footer>
        <button class="po-btn po-btn-ghost" @click="refundEditDlg = false">取消</button>
        <button class="po-btn po-btn-green" @click="saveRefund">保存</button>
      </template>
    </el-dialog>
  </div>
  <div v-else class="po-page"><p class="po-empty">加载中…</p></div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { payoutV2, imgUrl } from '@/payout/api'
import { money, todayStr } from '@/payout/format'
import ExpenseDialog from '@/payout/components/ExpenseDialog.vue'

const route = useRoute()
const router = useRouter()

const e = ref(null)
const allStages = ref([])
const dlg = ref(null)
const payTypes = ['定金', '预付款', '首付款', '进度款', '中期款', '尾款', '追加款', '其他付款']
const payMethods = ['微信', '支付宝', '银行转账', '现金', '刷卡', '其他']

const payDlg = ref(false)
const payEditDlg = ref(false)
const refundDlg = ref(false)
const refundEditDlg = ref(false)
const editingPayment = ref(null)
const editingRefund = ref(null)
const uploading = ref(false)
const previewShow = ref(false)
const previewUrl = ref('')

const payForm = ref({})
const refundForm = ref({})

const pct = computed(() => {
  if (!e.value) return '0%'
  const c = e.value.contract_amount
  if (!c) return e.value.paid > 0 ? '100%' : '0%'
  return Math.min(Math.round(e.value.paid / c * 100), 999) + '%'
})

async function load(keepStages = false) {
  if (!keepStages || !allStages.value.length) {
    allStages.value = await payoutV2.stages()
  }
  e.value = await payoutV2.expense(route.params.id)
}

function statusClass(s) {
  if (s.startsWith('部分')) return 'po-pill-accent'
  if (s.startsWith('已付清')) return 'po-pill-green'
  return 'po-pill-off'
}

function openExpenseEdit() { dlg.value.open(e.value) }

// ---- 付款 ----
function blankPay() { return { pay_type: '定金', amount: '', pay_date: todayStr(), pay_method: '', remark: '' } }
function blankRefund() { return { name: '', amount: '', refund_date: todayStr(), refund_source: '', refund_method: '', remark: '' } }

async function savePayment() {
  if (!(payForm.value.amount > 0)) { ElMessage.warning('金额需大于 0'); return }
  try {
    if (payEditDlg.value) {
      await payoutV2.updatePayment(editingPayment.value.id, clean(payForm.value))
      ElMessage.success('付款已更新')
    } else {
      await payoutV2.createPayment(route.params.id, clean(payForm.value))
      ElMessage.success('付款已记录')
    }
    payDlg.value = payEditDlg.value = false
    await load(true)
  } catch { /* 拦截器已提示 */ }
}
function editPayment(p) {
  editingPayment.value = p
  payForm.value = { pay_type: p.pay_type, amount: p.amount, pay_date: p.pay_date, pay_method: p.pay_method || '', remark: p.remark || '' }
  payEditDlg.value = true
}
async function delPayment(p) {
  try {
    await ElMessageBox.confirm(`删除这笔 ${p.pay_type} ${money(p.amount)}？`, '确认', { type: 'warning', customClass: 'po-msg-box' })
  } catch { return }
  await payoutV2.deletePayment(p.id)
  ElMessage.success('已删除')
  load(true)
}

// ---- 退款 ----
async function saveRefund() {
  if (!refundForm.value.name || !(refundForm.value.amount > 0)) { ElMessage.warning('请填名称和金额'); return }
  try {
    if (refundEditDlg.value) {
      await payoutV2.updateRefund(editingRefund.value.id, clean(refundForm.value))
      ElMessage.success('退款已更新')
    } else {
      await payoutV2.createRefund({ ...refundForm.value, expense_id: route.params.id })
      ElMessage.success('退款已记录')
    }
    refundDlg.value = refundEditDlg.value = false
    await load(true)
  } catch { /* 拦截器已提示 */ }
}
function editRefund(r) {
  editingRefund.value = r
  refundForm.value = { name: r.name, amount: r.amount, refund_date: r.refund_date, refund_source: r.refund_source || '', refund_method: r.refund_method || '', remark: r.remark || '' }
  refundEditDlg.value = true
}
async function delRefund(r) {
  try {
    await ElMessageBox.confirm(`删除退款「${r.name}」${money(r.amount)}？`, '确认', { type: 'warning', customClass: 'po-msg-box' })
  } catch { return }
  await payoutV2.deleteRefund(r.id)
  ElMessage.success('已删除')
  load(true)
}

function clean(o) { const c = { ...o }; Object.keys(c).forEach(k => { if (c[k] === '' || c[k] == null) delete c[k] }); return c }

// ---- 图片 ----
function pick() { fileInput().click() }
function fileInput() {
  let el = document.getElementById('po-file-input')
  if (!el) {
    el = document.createElement('input')
    el.id = 'po-file-input'
    el.type = 'file'
    el.accept = '.jpg,.jpeg,.png,.webp,.gif,.bmp,.heic'
    el.multiple = true
    el.style.display = 'none'
    el.addEventListener('change', onFiles)
    document.body.appendChild(el)
  }
  return el
}
async function onFiles(ev) {
  const files = [...ev.target.files]
  ev.target.value = ''
  if (!files.length) return
  uploading.value = true
  try {
    for (const f of files) {
      const fd = new FormData()
      fd.append('file', f)
      await payoutV2.uploadImage('expense', route.params.id, fd)
    }
    ElMessage.success(`已上传 ${files.length} 张`)
    await load(true)
  } catch { /* 已提示 */ } finally { uploading.value = false }
}
async function delImage(g) {
  try {
    await ElMessageBox.confirm(`删除凭证「${g.file_name}」？`, '确认', { type: 'warning', customClass: 'po-msg-box' })
  } catch { return }
  await payoutV2.deleteImage(g.id)
  ElMessage.success('已删除')
  load(true)
}

async function onDelete() {
  try {
    await ElMessageBox.confirm(
      `删除费用「${e.value.name}」？其 ${e.value.payments.length} 笔付款、${e.value.refunds.length} 笔退款和 ${e.value.images.length} 张凭证将一并删除，不可恢复。`,
      '确认删除', { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning', customClass: 'po-msg-box' })
  } catch { return }
  await payoutV2.deleteExpense(route.params.id)
  ElMessage.success('已删除')
  router.push('/payout/expenses')
}

onMounted(load)
</script>

<style scoped>
.po-back {
  margin-top: 12px; border: none; background: none; color: var(--po-text-sub);
  cursor: pointer; font-size: 13px; padding: 4px 6px;
  &:hover { color: var(--po-accent); }
}
.po-head-card { margin-top: 10px; padding: 18px 20px; }
.po-head-top { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.po-head-name { margin: 0; font-size: 19px; font-weight: 800; }
.po-head-meta { margin: 6px 0 0; font-size: 12.5px; color: var(--po-text-sub); }
.po-head-nums {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px 8px; margin: 16px 0 12px;
  div { display: flex; flex-direction: column;
    i { font-style: normal; font-size: 11px; color: var(--po-text-sub); }
    b { font-size: 16.5px; } } }
@media (min-width: 769px) { .po-head-nums { grid-template-columns: repeat(5, 1fr); } }
.po-head-progress { display: flex; align-items: center; gap: 10px; font-size: 12px; color: var(--po-text-sub); }
.po-head-bar { flex: 1; height: 10px; border-radius: 999px; background: rgba(216, 197, 172, .3); overflow: hidden; }
.po-head-fill { height: 100%; background: linear-gradient(90deg, var(--po-sub), var(--po-accent)); border-radius: 999px; transition: width .5s; }
.po-head-remark { margin: 12px 0 0; font-size: 13px; color: var(--po-text-sub); background: rgba(247, 243, 236, .8); border-radius: 10px; padding: 10px 12px; }
.po-head-actions { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 14px; }
.po-del:hover { border-color: var(--po-red); color: var(--po-red); }
.po-item-row {
  display: flex; align-items: center; gap: 10px; padding: 11px 4px; flex-wrap: wrap;
  & + & { border-top: 1px dashed var(--po-border); }
}
.po-item-amt { font-size: 15px; min-width: 90px; }
.po-item-meta { font-size: 12.5px; color: var(--po-text-sub); flex: 1; min-width: 140px; }
.po-op { min-width: 60px; }
.po-item-btns { display: flex; gap: 4px; margin-left: auto; }
.po-linkbtn { border: none; background: none; color: var(--po-main); font-size: 12.5px; cursor: pointer; padding: 2px 6px; &:hover { color: var(--po-accent); } }
.po-link-red { color: var(--po-text-sub); &:hover { color: var(--po-red); } }
.po-cards-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
@media (min-width: 769px) { .po-cards-grid { grid-template-columns: repeat(4, 1fr); } }
.po-photo { position: relative; img {
  width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 12px; cursor: zoom-in;
  border: 1px solid var(--po-border); display: block; } }
.po-photo-del {
  position: absolute; top: 6px; right: 6px; width: 24px; height: 24px; border-radius: 999px;
  border: none; background: rgba(81, 72, 63, .75); color: #fff; font-size: 15px; cursor: pointer;
  line-height: 24px; padding: 0; &:hover { background: var(--po-red); } }
.po-photo-name {
  display: block; font-size: 11px; color: var(--po-text-sub);
  max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-top: 4px; }
.po-photo-add {
  aspect-ratio: 1; border: 2px dashed var(--po-sub); border-radius: 12px; background: transparent;
  color: var(--po-main); cursor: pointer; font-size: 13px; font-weight: 600;
  transition: all .2s; min-height: 90px;
  &:hover { border-color: var(--po-accent); color: var(--po-accent); background: rgba(247, 243, 236, .6); }
  &:disabled { opacity: .6; cursor: wait; } }
.po-upload-hint { margin: 12px 0 0; font-size: 11.5px; color: var(--po-text-sub); }
.po-preview {
  position: fixed; inset: 0; z-index: 999; background: rgba(46, 40, 34, .88);
  display: flex; flex-direction: column; align-items: center; justify-content: center; cursor: zoom-out;
  img { max-width: 92vw; max-height: 82vh; border-radius: 12px; }
  p { color: #f0e9df; font-size: 12px; margin-top: 12px; } }
.po-hint-block { font-size: 12px; color: var(--po-text-sub); background: rgba(247,243,236,.9); padding: 8px 10px; border-radius: 10px; margin: 0; }
</style>
