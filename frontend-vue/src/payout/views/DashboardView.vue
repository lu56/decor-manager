<template>
  <div class="po-page">
    <!-- 六宫格统计卡 -->
    <section class="po-stats-grid">
      <div class="po-card po-stat">
        <span class="po-stat-label">装修总预算</span>
        <span class="po-num po-num-main">{{ money(d.budget_total) }}</span>
        <button class="po-stat-edit" @click="goSettings">调整</button>
      </div>
      <div class="po-card po-stat">
        <span class="po-stat-label">累计合同金额</span>
        <span class="po-num po-num-main">{{ money(d.contract_total) }}</span>
        <span class="po-stat-sub">{{ d.stages.length }} 个在用阶段</span>
      </div>
      <div class="po-card po-stat">
        <span class="po-stat-label">累计实际付款</span>
        <span class="po-num po-num-main po-num-accent">{{ money(d.paid_total) }}</span>
      </div>
      <div class="po-card po-stat">
        <span class="po-stat-label">累计退款</span>
        <span class="po-num po-num-main po-num-green">{{ money(d.refund_total) }}</span>
      </div>
      <div class="po-card po-stat">
        <span class="po-stat-label">实际净支出</span>
        <span class="po-num po-num-main">{{ money(d.net_total) }}</span>
        <span class="po-stat-sub">付款 − 退款</span>
      </div>
      <div class="po-card po-stat">
        <span class="po-stat-label">待付款</span>
        <span class="po-num po-num-main po-num-red">{{ money(d.pending_total) }}</span>
      </div>
    </section>

    <!-- 预算使用率 -->
    <div class="po-card po-usage">
      <div class="po-usage-head">
        <span class="po-section-title" style="margin:0">预算使用率</span>
        <span class="po-usage-pct po-num">{{ d.budget_usage }}%</span>
      </div>
      <div class="po-usage-bar">
        <div class="po-usage-fill" :style="{ width: Math.min(d.budget_usage, 100) + '%' }"
             :class="{ over: d.budget_usage > 100 }" />
      </div>
      <p class="po-usage-note">
        净支出 {{ money(d.net_total) }} / 预算 {{ money(d.budget_total) }}，
        <template v-if="d.remain >= 0">预算还剩 <b class="po-num-green">{{ money(d.remain) }}</b></template>
        <template v-else>已超预算 <b class="po-num-red">{{ money(-d.remain) }}</b></template>
      </p>
    </div>

    <div class="po-two-col">
      <!-- 阶段费用占比 -->
      <div class="po-card">
        <h3 class="po-section-title" style="margin-top:4px">各阶段费用占比</h3>
        <div ref="pieEl" class="po-chart po-chart-pie" />
        <p v-if="!hasNet" class="po-empty" style="padding:10px">还没有付款记录，先去记一笔吧</p>
      </div>
      <!-- 付款状态分布 + 快捷入口 -->
      <div class="po-card">
        <h3 class="po-section-title" style="margin-top:4px">付款状态（按合同金额）</h3>
        <ul class="po-status-list">
          <li><span class="po-pill po-pill-green">已付清</span><b class="po-num">{{ money(d.status_amount['已付清']) }}</b></li>
          <li><span class="po-pill po-pill-accent">部分付款</span><b class="po-num">{{ money(d.status_amount['部分付款']) }}</b></li>
          <li><span class="po-pill po-pill-off">未付款</span><b class="po-num">{{ money(d.status_amount['未付款']) }}</b></li>
        </ul>
        <h3 class="po-section-title">快捷操作</h3>
        <div class="po-quick">
          <button class="po-btn" @click="$router.push('/payout/expenses?new=1')">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>记一笔费用
          </button>
          <button class="po-btn po-btn-ghost" @click="$router.push('/payout/expenses')">费用明细</button>
          <button class="po-btn po-btn-ghost" @click="exportExcel">导出 Excel</button>
        </div>
      </div>
    </div>

    <!-- 最近动态 + 凭证 -->
    <div class="po-two-col">
      <div class="po-card">
        <h3 class="po-section-title" style="margin-top:4px">最近费用变动</h3>
        <ul class="po-changes">
          <li v-for="(c, i) in d.recent_changes" :key="i">
            <span class="po-pill" :class="c.kind === 'refund' ? 'po-pill-green' : (c.kind === 'payment' ? 'po-pill-accent' : 'po-pill-off')">
              {{ c.kind === 'payment' ? '付款' : c.kind === 'refund' ? '退款' : '新增' }}
            </span>
            <span class="po-chg-name">{{ c.expense_name }}</span>
            <b class="po-num" :class="c.amount >= 0 ? 'po-num-accent' : 'po-num-green'">
              {{ c.amount >= 0 ? '+' : '' }}{{ money(Math.abs(c.amount)) }}
            </b>
            <span class="po-chg-date">{{ c.date }}</span>
          </li>
          <li v-if="!d.recent_changes.length" class="po-empty" style="padding:10px">暂无动态</li>
        </ul>
      </div>
      <div class="po-card">
        <h3 class="po-section-title" style="margin-top:4px">最近票据凭证</h3>
        <div class="po-gallery">
          <template v-for="g in d.recent_images" :key="g.id">
            <img :src="imgUrl(g.id)" :alt="g.file_name" @error="onImgErr($event)" @click="preview(g)">
          </template>
          <p v-if="!d.recent_images.length" class="po-empty" style="padding:10px">还没有上传凭证</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { payoutV2, imgUrl } from '@/payout/api'
import { money } from '@/payout/format'

const router = useRouter()

const d = ref({
  budget_total: 0, contract_total: 0, paid_total: 0, refund_total: 0,
  net_total: 0, pending_total: 0, budget_usage: 0, remain: 0,
  stages: [], status_amount: { '已付清': 0, '部分付款': 0, '未付款': 0 },
  recent_changes: [], recent_images: [],
})
const pieEl = ref(null)
let chart = null

const hasNet = computed(() => d.value.net_total > 0)

async function load() {
  d.value = await payoutV2.dashboard()
  await nextTick()
  renderPie()
}

function renderPie() {
  if (!pieEl.value) return
  const items = d.value.stages.filter(s => s.net > 0)
  if (!chart) chart = echarts.init(pieEl.value)
  chart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}<br/>净支出 {c}（{d}%）' },
    color: ['#B69A7B', '#B9785C', '#D8C5AC', '#7D9B76', '#C08A6D', '#E0CCA8', '#93866F', '#C9A98A', '#85A08C', '#D9B8A4', '#A68868', '#CBBFA5', '#8FA68A', '#BCA48E'],
    series: [{
      type: 'pie', radius: ['52%', '78%'],
      itemStyle: { borderRadius: 8, borderColor: '#FFFDF8', borderWidth: 3 },
      label: { show: false },
      data: items.map(s => ({ name: `${s.name}·${s.n_exp}笔`, value: s.net })),
    }],
  })
}

function preview(g) {
  window.open(imgUrl(g.id), '_blank')
}
function onImgErr(e) { e.target.style.display = 'none' }
function goSettings() { router.push('/payout/settings') }
function exportExcel() { location.href = payoutV2.exportUrl() }

const onResize = () => chart && chart.resize()
onMounted(async () => { await load(); window.addEventListener('resize', onResize) })
onBeforeUnmount(() => { window.removeEventListener('resize', onResize); chart && chart.dispose() })
</script>

<style scoped>
.po-stats-grid {
  margin-top: 12px;
  display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px;
}
@media (min-width: 769px) { .po-stats-grid { grid-template-columns: repeat(3, 1fr); } }
.po-stat {
  position: relative;
  display: flex; flex-direction: column; gap: 6px; padding: 14px 16px;
  .po-stat-label { font-size: 12.5px; color: var(--po-text-sub); }
  .po-stat-sub { font-size: 11.5px; color: var(--po-text-sub); opacity: .8; }
  .po-stat-edit {
    position: absolute; top: 12px; right: 12px;
    border: none; background: rgba(216,197,172,.3); color: var(--po-text);
    border-radius: 999px; font-size: 11px; padding: 2px 10px; cursor: pointer;
    &:hover { background: var(--po-sub); }
  }
}
.po-usage { margin-top: 12px; padding: 18px 20px; }
.po-usage-head { display: flex; justify-content: space-between; align-items: center; }
.po-usage-pct { font-size: 24px; color: var(--po-accent); }
.po-usage-bar {
  margin-top: 14px; height: 12px; border-radius: 999px;
  background: rgba(216, 197, 172, .3); overflow: hidden;
  .po-usage-fill {
    height: 100%; border-radius: 999px;
    background: linear-gradient(90deg, var(--po-sub), var(--po-main));
    transition: width .6s ease;
    &.over { background: linear-gradient(90deg, var(--po-red), var(--po-accent)); }
  }
}
.po-usage-note { margin-top: 10px; font-size: 12.5px; color: var(--po-text-sub); }
.po-two-col {
  margin-top: 12px; display: grid; grid-template-columns: 1fr; gap: 12px;
}
@media (min-width: 769px) { .po-two-col { grid-template-columns: 1.2fr 1fr; } }
.po-chart-pie { width: 100%; height: 240px; }
.po-status-list { list-style: none; padding: 0; margin: 0 0 4px; display: flex; flex-direction: column; gap: 10px;
  li { display: flex; align-items: center; gap: 10px; font-size: 13px; b { margin-left: auto; } } }
.po-quick { display: flex; flex-wrap: wrap; gap: 10px; }
.po-changes { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 11px; }
.po-changes li { display: flex; align-items: center; gap: 8px; font-size: 13px; flex-wrap: wrap; }
.po-chg-name { max-width: 46%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.po-chg-date { margin-left: auto; color: var(--po-text-sub); font-size: 11.5px; }
.po-gallery {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
  img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 10px; cursor: zoom-in;
       border: 1px solid var(--po-border); }
}
</style>
