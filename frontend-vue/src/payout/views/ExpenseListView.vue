<template>
  <div class="po-page">
    <!-- V3.0.1 环节详情：从全景进入某阶段时显示阶段统计头 -->
    <div v-if="curStage" class="po-card po-stage-head-card">
      <button class="po-back" @click="router.push('/payout')">← 返回全景</button>
      <div class="po-stage-head-top">
        <h2 class="po-stage-head-name">{{ curStage.name }}</h2>
        <button class="po-btn po-btn-sm po-btn-accent" @click="openCreate()">新增本环节费用</button>
      </div>
      <div class="po-stage-head-nums">
        <div><i>累计付款</i><b class="po-num po-num-accent">{{ money(stagePaid) }}</b></div>
        <div><i>累计退款</i><b class="po-num po-num-green">{{ money(stageRefund) }}</b></div>
        <div><i>实际净支出</i><b class="po-num">{{ money(stagePaid - stageRefund) }}</b></div>
        <div><i>费用记录</i><b class="po-num">{{ list.length }} 笔</b></div>
      </div>
      <p class="po-stage-head-tip">新增费用已自动归属本环节；以下为该环节全部费用明细，仍可自由增删改、记付款退款与上传凭证</p>
    </div>

    <div class="po-list-head">
      <h2 class="po-page-title">费用记录 <span class="po-count">{{ list.length }} 笔</span></h2>
      <div class="po-list-actions">
        <button class="po-btn" @click="openCreate">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
          记一笔
        </button>
        <button class="po-btn po-btn-ghost" @click="exportExcel">导出</button>
      </div>
    </div>

    <!-- 筛选区 -->
    <div class="po-card po-filters">
      <div class="po-filter-row">
        <select v-model="filters.stage_id" class="po-select" @change="onFilter">
          <option value="">全部阶段</option>
          <option v-for="s in stages" :key="s.id" :value="s.id">{{ s.name }}</option>
        </select>
        <select v-model="filters.category_id" class="po-select" :disabled="!filters.stage_id" @change="onFilter">
          <option value="">{{ filters.stage_id ? '全部分类' : '先选阶段' }}</option>
          <option v-for="c in curCategories" :key="c.id" :value="c.id">{{ c.name }}</option>
        </select>
        <select v-model="filters.status" class="po-select" @change="onFilter">
          <option value="">全部状态</option>
          <option value="未付款">未付款</option>
          <option value="部分付款">部分付款</option>
          <option value="已付清">已付清</option>
        </select>
      </div>
      <div class="po-filter-row">
        <div class="po-search">
          <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35"/></svg>
          <input v-model.trim="filters.q" placeholder="搜名称 / 商家" @input="debouncedLoad">
        </div>
        <input v-model="filters.date_from" type="date" class="po-date" @change="load">
        <span class="po-dash">~</span>
        <input v-model="filters.date_to" type="date" class="po-date" @change="load">
        <select v-model="filters.sort" class="po-select" @change="load" style="max-width:110px">
          <option value="">最新创建</option>
          <option value="amount">金额最高</option>
          <option value="date">日期最近</option>
        </select>
      </div>
    </div>

    <!-- 列表 -->
    <p v-if="loading" class="po-empty">加载中…</p>
    <p v-else-if="!list.length && !hasFilter" class="po-empty">
      还没有费用记录。点右上角「记一笔」，把你的第一份合同或采购记进来吧。
    </p>
    <p v-else-if="!list.length" class="po-empty">没有符合条件的记录，换个筛选试试</p>
    <article v-for="e in list" :key="e.id" class="po-card po-row" @click="goDetail(e)">
      <div class="po-row-main">
        <div class="po-row-title">
          <strong>{{ e.name }}</strong>
          <span class="po-pill" :class="statusClass(e.status)">{{ e.status }}</span>
        </div>
        <span class="po-row-meta">
          {{ e.stage_name || '未分阶段' }} · {{ e.category_name || '未分类' }}{{ e.vendor ? ` · ${e.vendor}` : '' }}
        </span>
        <div class="po-row-nums">
          <span><i>合同</i><b class="po-num">{{ money(e.contract_amount) }}</b></span>
          <span><i>已付</i><b class="po-num po-num-accent">{{ money(e.paid) }}</b></span>
          <span v-if="e.refund > 0"><i>退款</i><b class="po-num po-num-green">{{ money(e.refund) }}</b></span>
          <span><i>待付</i><b class="po-num" :class="e.pending > 0 ? 'po-num-red' : ''">{{ money(e.pending) }}</b></span>
        </div>
        <div class="po-row-progress">
          <div class="po-row-bar">
            <div class="po-row-fill" :style="{ width: paidPct(e) }" />
          </div>
          <span class="po-row-pct">{{ paidPct(e) }}</span>
        </div>
      </div>
      <div class="po-row-side" @click.stop>
        <span class="po-pill" :class="e.photo_count ? '' : 'po-pill-off'">{{ e.photo_count ? `凭证 ×${e.photo_count}` : '无凭证' }}</span>
        <div class="po-row-btns">
          <button class="po-btn po-btn-sm po-btn-ghost" @click="openCreate(e)">改</button>
          <button class="po-btn po-btn-sm po-btn-ghost po-danger" @click="onDelete(e)">删</button>
        </div>
      </div>
    </article>

    <ExpenseDialog ref="dlg" :stages="stages" @saved="load" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { payoutV2 } from '@/payout/api'
import { money } from '@/payout/format'
import ExpenseDialog from '@/payout/components/ExpenseDialog.vue'

const route = useRoute()
const router = useRouter()

const stages = ref([])
const list = ref([])
const loading = ref(false)
const dlg = ref(null)
let searchTimer = null

const filters = ref({ stage_id: '', category_id: '', status: '', q: '', date_from: '', date_to: '', sort: '' })

const hasFilter = computed(() => Object.entries(filters.value).some(([, v]) => v))
const curCategories = computed(() =>
  (stages.value.find(s => s.id === filters.value.stage_id)?.categories) || [])
// V3.0.1：当前环节（从全景 stage_id 直达时）
const curStage = computed(() =>
  filters.value.stage_id ? stages.value.find(s => s.id === filters.value.stage_id) : null)
const stagePaid = computed(() => list.value.reduce((a, e) => a + e.paid, 0))
const stageRefund = computed(() => list.value.reduce((a, e) => a + e.refund, 0))

async function loadStages() {
  stages.value = await payoutV2.stages()
}

async function load() {
  loading.value = true
  try {
    const f = { ...filters.value }
    Object.keys(f).forEach(k => { if (!f[k]) delete f[k] })
    list.value = await payoutV2.expenses(f)
  } finally { loading.value = false }
}

function debouncedLoad() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(load, 350)
}
function onFilter() { load() }

function statusClass(s) {
  if (s.startsWith('部分')) return 'po-pill-accent'
  if (s.startsWith('已付清')) return 'po-pill-green'
  return 'po-pill-off'
}
function paidPct(e) {
  if (!e.contract_amount) return e.paid > 0 ? '100%' : '0%'
  return Math.min(Math.round(e.paid / e.contract_amount * 100), 999) + '%'
}
function goDetail(e) { router.push(`/payout/expenses/${e.id}`) }

function openCreate(item = null) {
  dlg.value.open(item, item ? null : { stage_id: filters.value.stage_id || '' })
}

async function onDelete(e) {
  try {
    await ElMessageBox.confirm(
      `删除「${e.name}」？其付款、退款记录将一并删除，图片文件也会移除。此操作不可恢复。`,
      '确认删除', { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning', customClass: 'po-msg-box' })
  } catch { return }
  await payoutV2.deleteExpense(e.id)
  ElMessage.success('已删除')
  load()
}

function exportExcel() { location.href = payoutV2.exportUrl() }

onMounted(async () => {
  await loadStages()
  // V3.0.1：全景/详情直达某环节
  if (route.query.stage_id) {
    filters.value.stage_id = String(route.query.stage_id)
  }
  await load()
  if (route.query.new === '1') openCreate()
})
</script>

<style scoped>
/* V3.0.1 环节详情头 */
.po-stage-head-card { margin-top: 12px; padding: 14px 16px 12px; display: flex; flex-direction: column; gap: 8px; }
.po-back { border: none; background: none; color: var(--po-text-sub); cursor: pointer; font-size: 12.5px; padding: 0; align-self: flex-start;
  &:hover { color: var(--po-accent); } }
.po-stage-head-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.po-stage-head-name { font-size: 18px; font-weight: 800; margin: 0; }
.po-stage-head-nums { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px 8px; margin-top: 2px;
  div { display: flex; flex-direction: column;
    i { font-style: normal; font-size: 11px; color: var(--po-text-sub); }
    b { font-size: 16px; } } }
@media (min-width: 600px) { .po-stage-head-nums { grid-template-columns: repeat(4, 1fr); } }
.po-stage-head-tip { margin: 2px 0 0; font-size: 11.5px; color: var(--po-text-sub); }
.po-list-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 12px; flex-wrap: wrap; }
.po-page-title { font-size: 18px; font-weight: 800; margin: 0; }
.po-count { font-size: 12px; color: var(--po-text-sub); font-weight: 500; margin-left: 4px; }
.po-list-actions { display: flex; gap: 10px; }
.po-filters { padding: 14px; margin-bottom: 4px; display: flex; flex-direction: column; gap: 10px; }
.po-filter-row { display: grid; gap: 10px; grid-template-columns: 1fr 1fr; }
.po-filter-row:last-child { grid-template-columns: 1.4fr 1fr auto 1fr 0.9fr; align-items: center; }
@media (max-width: 600px) {
  .po-filter-row { grid-template-columns: 1fr 1fr; }
  .po-filter-row:last-child { grid-template-columns: 1fr 1fr; }
  .po-dash { display: none; }
}
.po-search {
  display: flex; align-items: center; gap: 6px;
  border: 1.5px solid var(--po-border); border-radius: var(--po-radius-sm);
  background: var(--po-bg); padding: 0 10px;
  input { border: none; outline: none; background: transparent; padding: 9px 0; width: 100%; color: var(--po-text); font-family: inherit; }
  svg { color: var(--po-text-sub); flex: none; }
}
.po-date, .po-dash { border: 1.5px solid var(--po-border); border-radius: var(--po-radius-sm); background: var(--po-bg); color: var(--po-text); padding: 8px 8px; font-family: inherit; }
.po-dash { border: none; background: none; padding: 0; color: var(--po-text-sub); }
.po-row { display: flex; gap: 12px; padding: 16px; margin-top: 12px; cursor: pointer; transition: box-shadow .2s, transform .15s; }
.po-row:hover { box-shadow: 0 5px 18px rgba(122, 103, 81, .16); transform: translateY(-1px); }
.po-row-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 8px; }
.po-row-title { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; strong { font-size: 15.5px; } }
.po-row-meta { font-size: 12.5px; color: var(--po-text-sub); }
.po-row-nums { display: flex; gap: 14px; flex-wrap: wrap;
  span { display: flex; flex-direction: column;
    i { font-style: normal; font-size: 11px; color: var(--po-text-sub); }
    b { font-size: 14px; } } }
.po-row-progress { display: flex; align-items: center; gap: 8px; }
.po-row-bar { flex: 1; height: 8px; border-radius: 999px; background: rgba(216, 197, 172, .3); overflow: hidden; }
.po-row-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--po-sub), var(--po-accent)); transition: width .5s; }
.po-row-pct { font-size: 11.5px; color: var(--po-text-sub); min-width: 38px; text-align: right; }
.po-row-side { display: flex; flex-direction: column; align-items: flex-end; justify-content: space-between; gap: 8px; }
.po-row-btns { display: flex; gap: 6px; }
.po-danger:hover { border-color: var(--po-red); color: var(--po-red); }
</style>
