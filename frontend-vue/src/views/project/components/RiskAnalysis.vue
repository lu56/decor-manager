<template>
  <el-card v-if="hasRiskData" class="risk-analysis" shadow="never">
    <template #header>
      <div class="card-header-flex">
        <span>风险分析</span>
        <el-tag :type="riskTagType" size="small" effect="light">{{ riskLabel }}</el-tag>
      </div>
    </template>

    <!-- 概览指标 -->
    <div class="risk-overview">
      <div class="risk-stat" :style="{ borderLeftColor: riskColor }">
        <div class="risk-stat-label">问题闭环</div>
        <div class="risk-stat-value">{{ issueClosed }} / {{ issueTotal }}</div>
        <div class="risk-stat-sub">未闭环 {{ issueRemaining }} | 平均 {{ avgDays }} 天</div>
      </div>
      <div class="risk-stat">
        <div class="risk-stat-label">事件自动化</div>
        <div class="risk-stat-value">{{ autoCoverage }}%</div>
        <div class="risk-stat-sub">自动 {{ autoCount }} | 手动 {{ manualCount }}</div>
      </div>
      <div class="risk-stat">
        <div class="risk-stat-label">整改进度</div>
        <div class="risk-stat-value">{{ closePct }}%</div>
        <el-progress :percentage="closePct" :stroke-width="6" :show-text="false" class="risk-progress" />
      </div>
    </div>

    <!-- 详细分析（折叠） -->
    <el-collapse v-model="detailExpanded" class="risk-detail">
      <el-collapse-item title="详细分析" name="detail">
        <!-- 风险原因 -->
        <div v-if="riskReasons.length > 0" class="risk-section">
          <div class="section-title">风险原因</div>
          <ul class="section-list">
            <li v-for="(r, i) in riskReasons" :key="i">{{ r }}</li>
          </ul>
        </div>

        <!-- 运营建议 -->
        <div v-if="suggestions.length > 0" class="risk-section">
          <div class="section-title">运营建议</div>
          <ul class="section-list">
            <li v-for="(s, i) in suggestions" :key="i">{{ s }}</li>
          </ul>
        </div>

        <!-- 超期信息 -->
        <div v-if="overdueCount > 0" class="risk-section">
          <div class="section-title">超期提醒</div>
          <el-tag type="danger" size="small">超期 {{ overdueCount }} 个</el-tag>
        </div>

        <!-- 问题等级分布 -->
        <div v-if="hasSeverityDist" class="risk-section">
          <div class="section-title">问题等级分布</div>
          <div class="severity-tags">
            <el-tag v-if="sevDist.high" type="danger" size="small" effect="plain">高危 {{ sevDist.high }}</el-tag>
            <el-tag v-if="sevDist.medium" type="warning" size="small" effect="plain">中等 {{ sevDist.medium }}</el-tag>
            <el-tag v-if="sevDist.low" type="success" size="small" effect="plain">低级 {{ sevDist.low }}</el-tag>
          </div>
        </div>

        <!-- 责任人分析 -->
        <div v-if="responsibleAnalysis.length > 0" class="risk-section">
          <div class="section-title">责任人整改进度</div>
          <el-table :data="responsibleAnalysis" size="small" stripe>
            <el-table-column prop="person" label="责任人" min-width="80" />
            <el-table-column prop="total" label="总数" width="60" />
            <el-table-column prop="closed" label="已闭环" width="70" />
            <el-table-column prop="remaining" label="未闭环" width="70" />
            <el-table-column label="闭环率" width="80">
              <template #default="{ row }">
                <span :style="{ color: responsiblePct(row) >= 80 ? '#10b981' : '#f59e0b' }">{{ responsiblePct(row) }}%</span>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- 运营摘要 -->
        <div v-if="operationSummary" class="risk-section">
          <div class="section-title">运营摘要</div>
          <p class="operation-text">{{ operationSummary }}</p>
        </div>
      </el-collapse-item>
    </el-collapse>
  </el-card>
</template>

<script setup>
import { ref, computed } from 'vue'
import { safeNumber } from '@/utils/format'

const props = defineProps({
  stats: { type: Object, default: null },
})

const detailExpanded = ref([])

// 风险等级
const riskLevel = computed(() => props.stats?.risk_level || 'normal')

const riskLabel = computed(() => {
  const map = { normal: '正常', attention: '需关注', high: '高风险' }
  return map[riskLevel.value] || '正常'
})

const riskTagType = computed(() => {
  const map = { normal: 'success', attention: 'warning', high: 'danger' }
  return map[riskLevel.value] || 'success'
})

const riskColor = computed(() => {
  const map = { normal: '#10b981', attention: '#f59e0b', high: '#ef4444' }
  return map[riskLevel.value] || '#10b981'
})

// 问题闭环分析
const issueAnalysis = computed(() => props.stats?.issue_analysis || {})
const issueTotal = computed(() => safeNumber(issueAnalysis.value.new_count))
const issueClosed = computed(() => safeNumber(issueAnalysis.value.closed_count))
const issueRemaining = computed(() => safeNumber(issueAnalysis.value.remaining_count))
const avgDays = computed(() => safeNumber(issueAnalysis.value.avg_close_days))
const overdueCount = computed(() => safeNumber(issueAnalysis.value.overdue_count))

const sevDist = computed(() => issueAnalysis.value.severity_distribution || {})
const hasSeverityDist = computed(() => safeNumber(sevDist.value.high) + safeNumber(sevDist.value.medium) + safeNumber(sevDist.value.low) > 0)

const closePct = computed(() => {
  return issueTotal.value > 0 ? Math.round((issueClosed.value / issueTotal.value) * 100) : 100
})

// 自动化分析
const automation = computed(() => props.stats?.automation || {})
const autoCount = computed(() => safeNumber(automation.value.auto_count))
const manualCount = computed(() => safeNumber(automation.value.manual_count))
const autoCoverage = computed(() => safeNumber(automation.value.auto_coverage))

// 风险原因和建议
const riskReasons = computed(() => props.stats?.risk_reasons || [])
const suggestions = computed(() => props.stats?.suggestions || [])

// 责任人分析
const responsibleAnalysis = computed(() => props.stats?.responsible_analysis || [])

// 运营摘要
const operationSummary = computed(() => props.stats?.operation_summary || '')

// 是否有风险数据
const hasRiskData = computed(() => {
  return props.stats && (
    riskLevel.value !== 'normal' ||
    issueTotal.value > 0 ||
    riskReasons.value.length > 0 ||
    suggestions.value.length > 0 ||
    responsibleAnalysis.value.length > 0
  )
})

function responsiblePct(row) {
  const total = safeNumber(row.total)
  return total > 0 ? Math.round((safeNumber(row.closed) / total) * 100) : 100
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.risk-analysis {
  .card-header-flex {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .risk-overview {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: $spacing-3;

    @include respond-to(mobile) {
      grid-template-columns: 1fr;
    }

    .risk-stat {
      padding: $spacing-3;
      background: $color-bg-secondary;
      border-radius: $radius;
      border-left: 3px solid $color-primary;

      .risk-stat-label {
        font-size: $font-size-xs;
        color: $color-text-secondary;
      }

      .risk-stat-value {
        font-size: $font-size-lg;
        font-weight: 700;
        margin-top: 2px;
      }

      .risk-stat-sub {
        font-size: $font-size-xs;
        color: $color-text-secondary;
        margin-top: 2px;
      }

      .risk-progress {
        margin-top: $spacing-1;
      }
    }
  }

  .risk-detail {
    margin-top: $spacing-3;

    .risk-section {
      margin-bottom: $spacing-3;

      &:last-child {
        margin-bottom: 0;
      }

      .section-title {
        font-size: $font-size-sm;
        font-weight: 600;
        margin-bottom: $spacing-2;

        &.warning {
          color: $color-warning;
        }
      }

      .section-list {
        margin: 0;
        padding-left: $spacing-4;

        li {
          font-size: $font-size-sm;
          color: $color-text-secondary;
          padding: 2px 0;
        }
      }

      .severity-tags {
        display: flex;
        gap: $spacing-2;
        flex-wrap: wrap;
      }

      .operation-text {
        font-size: $font-size-sm;
        color: $color-text-secondary;
        line-height: 1.6;
        margin: 0;
      }
    }
  }
}
</style>
