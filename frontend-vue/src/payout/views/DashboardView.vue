<template>
  <div class="po-page">
    <!-- 一行核心数字（V3.0.1 方案一：一屏账本） -->
    <section class="po-hero">
      <div class="po-hero-item"><b class="po-num">{{ money(d.net_total) }}</b><i>实际净支出</i></div>
      <div class="po-hero-item"><b class="po-num po-num-accent">{{ money(d.paid_total) }}</b><i>累计付款</i></div>
      <div class="po-hero-item"><b class="po-num po-num-green">{{ money(d.refund_total) }}</b><i>累计退款</i></div>
      <div class="po-hero-item"><b class="po-num po-num-red">{{ money(d.pending_total) }}</b><i>待付款</i></div>
    </section>

    <!-- 预算使用率细条 -->
    <div class="po-card po-usage">
      <div class="po-usage-head">
        <span>总预算 <b class="po-num">{{ money(d.budget_total) }}</b> · 使用率 <b class="po-num po-usage-pct">{{ d.budget_usage }}%</b></span>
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

    <!-- ═══ 装修费用全景（纯清单：图标 + 环节名 + 金额 + 进度徽标） ═══ -->
    <section class="po-panorama">
      <div class="po-pano-meta">
        <h3 class="po-section-title" style="margin:0">装修费用全景</h3>
        <span class="po-pano-count">{{ activeStages.length }} 个环节 · 已发生支出 {{ paidStagesCount }} · 尚无费用记录 {{ emptyStagesCount }}</span>
      </div>

      <div class="po-stage-list">
        <article v-for="s in activeStages" :key="s.id" class="po-card po-stagerow"
                 :class="{ 'is-empty': s.n_exp === 0 }" @click="goStage(s)">
          <span class="po-row-ic" :class="{ on: s.progress_status === '进行中' }">
            <StageIcon :name="s.name" :size="21" />
          </span>
          <strong class="po-row-name">{{ s.name }}</strong>
          <div class="po-row-right">
            <span class="po-row-amt">
              <b class="po-num" :class="s.net > 0 ? 'po-num-accent' : 'po-row-zero'">{{ money(s.net) }}</b>
              <i class="po-row-sub po-row-sub-pay" v-if="s.n_contract > 0 && s.n_contract - s.n_paid > 0">待付 {{ money(s.n_contract - s.n_paid) }}</i>
              <i class="po-row-sub po-row-sub-done" v-else-if="s.n_contract > 0">已付清</i>
              <i class="po-row-sub po-row-sub-off" v-else>无费用</i>
            </span>
            <span class="po-pill" :class="progressClass(s)" @click.stop="toggleProgress(s)" title="点击切换装修进度">
              {{ s.progress_status === '进行中' ? '进行中' : '未开始' }}
            </span>
          </div>
        </article>
      </div>
      <p class="po-pano-tip">点击环节行查看费用明细；金额旁徽标切换装修进度（与费用状态分开管理）</p>
    </section>

    <!-- 快捷操作（一行小按钮） -->
    <div class="po-quickrow">
      <button class="po-btn po-quickbtn" @click="router.push('/payout/expenses?new=1')">记一笔费用</button>
      <button class="po-btn po-btn-ghost po-quickbtn" @click="exportExcel">导出 Excel</button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { payoutV2 } from '@/payout/api'
import { money } from '@/payout/format'
import StageIcon from '@/payout/components/StageIcon.vue'

const router = useRouter()

const d = ref({
  budget_total: 0, paid_total: 0, refund_total: 0,
  net_total: 0, pending_total: 0, budget_usage: 0, remain: 0,
  stages: [],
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

function goSettings() { router.push('/payout/settings') }
function exportExcel() { location.href = payoutV2.exportUrl() }

onMounted(load)
</script>

<style scoped>
/* 一行核心数字：桌面 1×4，手机 2×2 */
.po-hero {
  margin-top: 14px; display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px;
}
@media (min-width: 769px) { .po-hero { grid-template-columns: repeat(4, 1fr); } }
.po-hero-item {
  display: flex; flex-direction: column; gap: 1px; padding: 4px 2px 2px;
  border-left: 3px solid rgba(216, 197, 172, .55); padding-left: 12px;
  b { font-size: 19px; line-height: 25px; }
  i { font-style: normal; font-size: 11px; color: var(--po-text-sub); }
}

.po-usage { margin-top: 12px; padding: 12px 16px; }
.po-usage-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 12.5px; flex-wrap: wrap; }
.po-usage-pct { font-size: 15px; color: var(--po-accent); }
.po-usage-note-mini { color: var(--po-text-sub); display: inline-flex; align-items: center; gap: 8px; }
.po-mini-link { border: none; background: none; color: var(--po-main); cursor: pointer; font-size: 12px; padding: 0;
  &:hover { color: var(--po-accent); } }
.po-usage-bar { margin-top: 8px; height: 8px; border-radius: 999px; background: rgba(216, 197, 172, .3); overflow: hidden;
  .po-usage-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--po-sub), var(--po-main));
    transition: width .6s ease; &.over { background: linear-gradient(90deg, var(--po-red), var(--po-accent)); } } }

.po-panorama { margin-top: 14px; }
.po-pano-meta { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
.po-pano-count { font-size: 11.5px; color: var(--po-text-sub); }

/* 纯清单环节列表 */
.po-stage-list { display: flex; flex-direction: column; gap: 6px; }
.po-stagerow {
  display: flex; align-items: center; gap: 12px; padding: 9px 14px; cursor: pointer;
  transition: box-shadow .2s, transform .15s;
  &:hover { box-shadow: 0 4px 14px rgba(122, 103, 81, .14); transform: translateY(-1px); }
  &.is-empty { background: rgba(255, 253, 248, .6); }
}
.po-row-ic {
  width: 36px; height: 36px; border-radius: 11px; flex: none;
  display: inline-flex; align-items: center; justify-content: center;
  background: rgba(216, 197, 172, .32); color: var(--po-main);
  transition: background .25s, color .25s;
  &.on { background: rgba(185, 120, 92, .16); color: var(--po-accent); }
}
.po-row-name { flex: 1; min-width: 0; font-size: 14.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.po-row-right { display: flex; align-items: center; gap: 10px; flex: none; }
.po-row-amt { display: flex; flex-direction: column; align-items: flex-end; gap: 1px;
  b { font-size: 16px; line-height: 21px; } }
.po-row-sub { font-style: normal; font-size: 10.5px; color: var(--po-text-sub); font-weight: 400; line-height: 13px; }
.po-row-sub-pay { color: var(--po-accent); }
.po-row-sub-done { color: var(--po-green); }
.po-row-sub-off { opacity: .5; }
.po-row-zero { color: var(--po-text-sub); opacity: .55; }
.po-pano-tip { margin: 10px 0 0; font-size: 11.5px; color: var(--po-text-sub); text-align: center; }

.po-quickrow { margin-top: 14px; display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }
.po-quickbtn { padding: 8px 18px; font-size: 13px; }
</style>
