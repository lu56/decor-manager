<template>
  <div class="po-page">
    <h2 class="po-stats-title">装修费用统计分析</h2>

    <div class="po-card">
      <h3 class="po-section-title" style="margin-top:4px">各阶段实际净支出</h3>
      <div ref="barEl" class="po-chart" />
    </div>

    <div class="po-two">
      <div class="po-card">
        <h3 class="po-section-title" style="margin-top:4px">支出 / 退款月度趋势</h3>
        <div ref="trendEl" class="po-chart" />
      </div>
      <div class="po-card">
        <h3 class="po-section-title" style="margin-top:4px">预算构成对比</h3>
        <div ref="pieEl" class="po-chart" />
        <p class="po-legend-note">陶土色=已付净支出，奶咖色=待付款，绿=退款抵回</p>
      </div>
    </div>

    <div class="po-card">
      <h3 class="po-section-title" style="margin-top:4px">分类支出排行（净支出 Top）</h3>
      <div class="po-cat-rank">
        <div v-for="(c, i) in topCats" :key="c.cat + i" class="po-cat-row">
          <span class="po-rank" :class="{ top3: i < 3 }">{{ i + 1 }}</span>
          <div class="po-cat-info">
            <b>{{ c.cat }} <i class="po-cat-stage">{{ c.stage }}</i></b>
            <div class="po-cat-bar"><div class="po-cat-fill" :style="{ width: catPct(c) }" /></div>
          </div>
          <span class="po-cat-amt po-num">{{ money(c.net) }} <i>· {{ c.n_exp }}笔</i></span>
        </div>
        <p v-if="!topCats.length" class="po-empty">暂无数据</p>
      </div>
    </div>

    <div class="po-card">
      <h3 class="po-section-title" style="margin-top:4px">待付款汇总（{{ pendingList.length }} 项）</h3>
      <table class="po-table" v-if="pendingList.length">
        <thead><tr><th>费用</th><th>阶段</th><th>合同金额</th><th>已付</th><th>待付</th><th>状态</th></tr></thead>
        <tbody>
          <tr v-for="p in pendingList" :key="p.id">
            <td class="po-td-name">{{ p.name }}</td>
            <td>{{ p.stage_name || '—' }}</td>
            <td class="po-num">{{ money(p.contract_amount) }}</td>
            <td class="po-num">{{ money(p.paid) }}</td>
            <td class="po-num po-num-red">{{ money(p.pending) }}</td>
            <td><span class="po-pill po-pill-accent">{{ p.status }}</span></td>
          </tr>
        </tbody>
      </table>
      <p v-else class="po-empty">太好了，没有待付款项目</p>
    </div>

    <div class="po-recent">
      <div class="po-card">
        <h3 class="po-section-title" style="margin-top:4px">最近费用变动</h3>
        <ul class="po-changes">
          <li v-for="(c, i) in recentChanges" :key="i">
            <span class="po-pill" :class="c.kind === 'refund' ? 'po-pill-green' : (c.kind === 'payment' ? 'po-pill-accent' : 'po-pill-off')">
              {{ c.kind === 'payment' ? '付款' : c.kind === 'refund' ? '退款' : '新增' }}
            </span>
            <span class="po-chg-name">{{ c.expense_name }}</span>
            <b class="po-num" :class="c.amount >= 0 ? 'po-num-accent' : 'po-num-green'">
              {{ c.amount >= 0 ? '+' : '' }}{{ money(Math.abs(c.amount)) }}
            </b>
            <span class="po-chg-date">{{ c.date }}</span>
          </li>
          <li v-if="!recentChanges.length" class="po-empty" style="padding:10px 0">暂无动态</li>
        </ul>
      </div>
      <div class="po-card">
        <h3 class="po-section-title" style="margin-top:4px">最近票据凭证</h3>
        <div class="po-gallery">
          <template v-for="g in recentImages" :key="g.id">
            <img :src="imgUrl(g.id)" :alt="g.file_name" @error="onImgErr($event)" @click="previewImg(g)">
          </template>
          <p v-if="!recentImages.length" class="po-empty" style="padding:10px 0">还没有上传凭证</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { payoutV2, imgUrl } from '@/payout/api'
import { money } from '@/payout/format'

const s = ref({ stages: [], categories: [], trend: [], pending_list: [],
                 budget_total: 0, contract_total: 0, paid_total: 0, refund_total: 0, net_total: 0, pending_total: 0 })
const barEl = ref(null), trendEl = ref(null), pieEl = ref(null)
let charts = []

const topCats = computed(() => (s.value.categories || []).filter(c => c.paid > 0).slice(0, 12))
const pendingList = computed(() => s.value.pending_list || [])
const recentChanges = ref([])
const recentImages = ref([])

function previewImg(g) { window.open(imgUrl(g.id), '_blank') }
function onImgErr(e) { e.target.style.display = 'none' }
function catPct(c) {
  const max = Math.max(...topCats.value.map(x => x.paid), 1)
  return (c.paid / max * 100).toFixed(1) + '%'
}

const COLORS = ['#B69A7B', '#B9785C', '#D8C5AC', '#7D9B76', '#C08A6D', '#E0CCA8', '#93866F', '#8FA68A']

function mk(el, option) {
  if (!el) return
  const c = echarts.init(el)
  c.setOption(option)
  charts.push(c)
}

async function load() {
  s.value = await payoutV2.stats()
  payoutV2.dashboard().then(d => { recentChanges.value = d.recent_changes || []; recentImages.value = d.recent_images || [] }).catch(() => {})
  await nextTick()
  const d = s.value
  if (barEl.value) mk(barEl.value, {
    grid: { left: 8, right: 16, top: 24, bottom: 8, containLabel: true },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'value', splitLine: { lineStyle: { color: '#EEE7DB' } } },
    yAxis: { type: 'category', data: d.stages.map(x => x.name).reverse(), axisLabel: { fontSize: 11, color: '#97897B' } },
    series: [{
      type: 'bar', barWidth: 12, itemStyle: { borderRadius: 6, color: '#B9785C' },
      data: d.stages.map(x => x.net).reverse(),
    }],
  })
  if (trendEl.value) mk(trendEl.value, {
    grid: { left: 8, right: 16, top: 30, bottom: 8, containLabel: true },
    legend: { data: ['付款', '退款'], textStyle: { color: '#51483F' } },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: d.trend.map(t => t.ym), axisLabel: { fontSize: 11, color: '#97897B' } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: '#EEE7DB' } } },
    series: [
      { name: '付款', type: 'line', smooth: true, symbolSize: 7, lineStyle: { width: 3 }, areaStyle: { opacity: .12 }, color: '#B9785C', data: d.trend.map(t => t.paid) },
      { name: '退款', type: 'line', smooth: true, symbolSize: 7, lineStyle: { width: 3, type: 'dashed' }, color: '#7D9B76', data: d.trend.map(t => t.refund) },
    ],
  })
  if (pieEl.value) mk(pieEl.value, {
    tooltip: { trigger: 'item' },
    series: [{
      type: 'pie', radius: ['48%', '74%'],
      itemStyle: { borderRadius: 8, borderColor: '#FFFDF8', borderWidth: 3 },
      label: { show: false },
      data: [
        { name: '已付净支出', value: d.net_total, itemStyle: { color: '#B9785C' } },
        { name: '待付款', value: d.pending_total, itemStyle: { color: '#B69A7B' } },
        { name: '退款抵回', value: d.refund_total, itemStyle: { color: '#7D9B76' } },
      ].filter(x => x.value > 0),
    }],
  })
}

const onResize = () => charts.forEach(c => c.resize())
onMounted(async () => { await load(); window.addEventListener('resize', onResize) })
onBeforeUnmount(() => { window.removeEventListener('resize', onResize); charts.forEach(c => c.dispose()) })
</script>

<style scoped>
.po-stats-title { font-size: 18px; font-weight: 800; margin: 12px 0 0; }
.po-chart { width: 100%; height: 280px; }
.po-two { display: grid; grid-template-columns: 1fr; gap: 12px; margin-top: 12px; }
@media (min-width: 769px) { .po-two { grid-template-columns: 1.3fr 1fr; } }
.po-legend-note { font-size: 11.5px; color: var(--po-text-sub); margin: 8px 0 0; text-align: center; }
.po-cat-rank { display: flex; flex-direction: column; gap: 12px; }
.po-cat-row { display: flex; align-items: center; gap: 12px; }
.po-rank {
  flex: none; width: 26px; height: 26px; border-radius: 999px; text-align: center; line-height: 26px;
  background: rgba(216, 197, 172, .3); color: var(--po-text-sub); font-size: 12px; font-weight: 700;
  &.top3 { background: var(--po-accent); color: #fff; } }
.po-cat-info { flex: 1; min-width: 0;
  b { font-size: 13.5px; display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .po-cat-stage { font-style: normal; font-size: 11px; color: var(--po-text-sub); margin-left: 6px; } }
.po-cat-bar { height: 7px; border-radius: 999px; background: rgba(216, 197, 172, .25); margin-top: 5px; overflow: hidden; }
.po-cat-fill { height: 100%; border-radius: 999px; background: var(--po-main); }
.po-cat-amt { font-size: 13.5px; white-space: nowrap;
  i { font-style: normal; font-size: 11px; color: var(--po-text-sub); font-weight: 400; } }
.po-table { width: 100%; border-collapse: collapse; font-size: 13px;
  th { text-align: left; color: var(--po-text-sub); font-weight: 600; padding: 6px 8px; border-bottom: 1.5px solid var(--po-border); }
  td { padding: 9px 8px; border-bottom: 1px dashed var(--po-border); } }
.po-td-name { max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.po-changes { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 11px; }
.po-changes li { display: flex; align-items: center; gap: 8px; font-size: 13px; flex-wrap: wrap; }
.po-chg-name { max-width: 46%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.po-chg-date { margin-left: auto; color: var(--po-text-sub); font-size: 11.5px; }
.po-recent { display: grid; grid-template-columns: 1fr; gap: 12px; margin-top: 12px; }
@media (min-width: 769px) { .po-recent { grid-template-columns: 1.15fr 1fr; } }
.po-gallery { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
  img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 10px; cursor: zoom-in;
        border: 1px solid var(--po-border); } }
</style>
