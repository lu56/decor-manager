<template>
  <div class="po-page">
    <!-- 紧凑统计条（V3.0.1：全景为核心，统计压缩为一行小卡） -->
    <section class="po-stats-strip">
      <div class="po-strip-item"><i>总预算</i><b class="po-num">{{ money(d.budget_total) }}</b></div>
      <div class="po-strip-item"><i>合同总额</i><b class="po-num">{{ money(d.contract_total) }}</b></div>
      <div class="po-strip-item"><i>实际付款</i><b class="po-num po-num-accent">{{ money(d.paid_total) }}</b></div>
      <div class="po-strip-item"><i>退款</i><b class="po-num po-num-green">{{ money(d.refund_total) }}</b></div>
      <div class="po-strip-item"><i>实际净支出</i><b class="po-num">{{ money(d.net_total) }}</b></div>
      <div class="po-strip-item"><i>待付款</i><b class="po-num po-num-red">{{ money(d.pending_total) }}</b></div>
    </section>

    <!-- 预算使用率（细条） -->
    <div class="po-card po-usage">
      <div class="po-usage-head">
        <span>预算使用率 <b class="po-num po-usage-pct">{{ d.budget_usage }}%</b></span>
        <span class="po-usage-note-mini">
          <template v-if="d.remain >= 0">还剩 <b class="po-num po-num-green">{{ money(d.remain) }}</b></template>
          <template v-else>已超 <b class="po-num po-num-red">{{ money(-d.remain) }}</b></template>
          <button class="po-mini-link" @click="goSettings">调整预算</button>
        </span>
      </div>
      <div class="po-usage-bar">
        <div class="po-usage-fill" :style="{ width: Math.min(d.budget_usage, 100) + '%' }"
             :class="{ over: d.budget_usage > 100 }" />
      </div>
    </div>

    <!-- ═══ 装修费用全景（V3.0.1 主视觉） ═══ -->
    <section class="po-panorama">
      <div class="po-pano-head po-card">
        <h3 class="po-section-title" style="margin:0">装修费用全景</h3>
        <div class="po-pano-stats">
          <span class="po-pano-stat"><b class="po-num">{{ activeStages.length }}</b><i>装修环节</i></span>
          <span class="po-pano-stat"><b class="po-num po-num-green">{{ paidStagesCount }}</b><i>已发生支出环节</i></span>
          <span class="po-pano-stat"><b class="po-num">{{ emptyStagesCount }}</b><i>尚无费用记录</i></span>
          <span class="po-pano-stat"><b class="po-num po-num-accent">{{ money(d.paid_total) }}</b><i>累计付款</i></span>
          <span class="po-pano-stat"><b class="po-num po-num-green">{{ money(d.refund_total) }}</b><i>累计退款</i></span>
          <span class="po-pano-stat"><b class="po-num">{{ money(d.net_total) }}</b><i>实际净支出</i></span>
        </div>
      </div>

      <div class="po-pano-grid">
        <article v-for="s in activeStages" :key="s.id" class="po-card po-stagecard"
                 :class="{ 'is-empty': s.n_exp === 0 }" @click="goStage(s)">
          <div class="po-stage-top">
            <strong class="po-stage-name">{{ s.name }}</strong>
            <span class="po-pill" :class="progressClass(s)" @click.stop="toggleProgress(s)" title="点击切换装修进度">
              {{ s.progress_status === '进行中' ? '进行中' : '未开始' }}
            </span>
          </div>
          <div class="po-stage-fee">
            <span v-if="s.n_paid > 0" class="po-pill po-pill-green">已发生支出</span>
            <span v-if="s.n_exp === 0" class="po-pill po-pill-off">尚无费用记录</span>
          </div>
          <div class="po-stage-nums">
            <b class="po-num" :class="s.net > 0 ? 'po-num-accent' : ''">{{ money(s.net) }}</b>
            <span class="po-stage-sub">
              付款 {{ money(s.n_paid) }}<template v-if="s.n_refund > 0"> · 退款 {{ money(s.n_refund) }}</template>
            </span>
            <span class="po-stage-rec">{{ s.n_exp }} 笔记录<template v-if="s.share"> · 占比 {{ s.share }}%</template></span>
          </div>
        </article>
      </div>
      <p class="po-pano-tip">点击环节卡片查看该环节全部费用明细；卡片右上角徽标可切换装修进度（与费用状态分开管理）</p>
    </section>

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
        <h3 class="po-section-title">快捷操作</h3>
        <div class="po-quick">
          <button class="po-btn" @click="router.push('/payout/expenses?new=1')">记一笔费用</button>
          <button class="po-btn po-btn-ghost" @click="exportExcel">导出 Excel</button>
        </div>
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
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { payoutV2, imgUrl } from '@/payout/api'
import { money } from '@/payout/format'

const router = useRouter()

const d = ref({
  budget_total: 0, contract_total: 0, paid_total: 0, refund_total: 0,
  net_total: 0, pending_total: 0, budget_usage: 0, remain: 0,
  stages: [], status_amount: { '已付清': 0, '部分付款': 0, '未付款': 0 },
  recent_changes: [], recent_images: [],
})

const activeStages = computed(() => d.value.stages || [])
const paidStagesCount = computed(() => activeStages.value.filter(s => s.n_paid > 0).length)
const emptyStagesCount = computed(() => activeStages.value.filter(s => s.n_exp === 0).length)

async function load() {
  d.value = await payoutV2.dashboard()
}

function goStage(s) {
  router.push(`/payout/expenses?stage_id=${s.id}`)
}

function progressClass(s) {
  return s.progress_status === '进行中' ? 'po-pill-accent' : 'po-pill-off'
}

async function toggleProgress(s) {
  const next = s.progress_status === '进行中' ? '未开始' : '进行中'
  await payoutV2.updateStage(s.id, { progress_status: next })
  s.progress_status = next
  ElMessage.success(`「${s.name}」进度：${next}`)
}

function preview(g) { window.open(imgUrl(g.id), '_blank') }
function onImgErr(e) { e.target.style.display = 'none' }
function goSettings() { router.push('/payout/settings') }
function exportExcel() { location.href = payoutV2.exportUrl() }

onMounted(load)
</script>

<style scoped>
.po-stats-strip {
  margin-top: 12px;
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
}
@media (min-width: 769px) { .po-stats-strip { grid-template-columns: repeat(6, 1fr); } }
.po-strip-item {
  background: var(--po-card); border-radius: var(--po-radius-sm);
  border: 1px solid rgba(232, 223, 209, .8); box-shadow: var(--po-shadow);
  padding: 8px 12px; display: flex; flex-direction: column; gap: 1px;
  i { font-style: normal; font-size: 11px; color: var(--po-text-sub); }
  b { font-size: 14.5px; }
}

.po-usage { margin-top: 10px; padding: 12px 16px; }
.po-usage-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 12.5px; flex-wrap: wrap; }
.po-usage-pct { font-size: 15px; color: var(--po-accent); }
.po-usage-note-mini { color: var(--po-text-sub); display: inline-flex; align-items: center; gap: 8px; }
.po-mini-link { border: none; background: none; color: var(--po-main); cursor: pointer; font-size: 12px; padding: 0;
  &:hover { color: var(--po-accent); } }
.po-usage-bar { margin-top: 8px; height: 8px; border-radius: 999px; background: rgba(216, 197, 172, .3); overflow: hidden;
  .po-usage-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--po-sub), var(--po-main));
    transition: width .6s ease; &.over { background: linear-gradient(90deg, var(--po-red), var(--po-accent)); } } }

.po-panorama { margin-top: 12px; }
.po-pano-head { display: flex; flex-direction: column; gap: 12px; padding: 14px 16px; }
.po-pano-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px 6px; }
@media (min-width: 769px) { .po-pano-stats { grid-template-columns: repeat(6, 1fr); } }
.po-pano-stat { display: flex; flex-direction: column; gap: 1px; align-items: center; text-align: center;
  b { font-size: 15px; } i { font-style: normal; font-size: 11px; color: var(--po-text-sub); } }

.po-pano-grid { margin-top: 12px; display: grid; grid-template-columns: 1fr; gap: 10px; }
@media (min-width: 600px) { .po-pano-grid { grid-template-columns: repeat(2, 1fr); } }
@media (min-width: 1000px) { .po-pano-grid { grid-template-columns: repeat(3, 1fr); } }
.po-stagecard {
  padding: 14px 16px; cursor: pointer; display: flex; flex-direction: column; gap: 8px;
  transition: box-shadow .2s, transform .15s;
  &:hover { box-shadow: 0 5px 18px rgba(122, 103, 81, .16); transform: translateY(-1px); }
  &.is-empty { background: rgba(255, 253, 248, .6); }
}
.po-stage-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.po-stage-name { font-size: 14.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.po-stage-fee { display: flex; gap: 6px; flex-wrap: wrap; min-height: 20px; }
.po-stage-nums { display: flex; flex-direction: column; gap: 2px;
  b { font-size: 18px; line-height: 24px; } }
.po-stage-sub { font-size: 11.5px; color: var(--po-text-sub); }
.po-stage-rec { font-size: 11px; color: var(--po-text-sub); opacity: .85; }
.po-pano-tip { margin: 12px 0 0; font-size: 11.5px; color: var(--po-text-sub); text-align: center; }

.po-two-col { margin-top: 12px; display: grid; grid-template-columns: 1fr; gap: 12px; }
@media (min-width: 769px) { .po-two-col { grid-template-columns: 1.2fr 1fr; } }
.po-changes { list-style: none; padding: 0; margin: 0 0 4px; display: flex; flex-direction: column; gap: 11px; }
.po-changes li { display: flex; align-items: center; gap: 8px; font-size: 13px; flex-wrap: wrap; }
.po-chg-name { max-width: 46%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.po-chg-date { margin-left: auto; color: var(--po-text-sub); font-size: 11.5px; }
.po-quick { display: flex; flex-wrap: wrap; gap: 10px; }
.po-gallery { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
  img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 10px; cursor: zoom-in;
       border: 1px solid var(--po-border); } }
</style>
