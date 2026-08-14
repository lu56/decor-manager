<template>
  <el-dialog
    v-model="visible"
    :title="`📖 ${materialName} — 相关知识`"
    width="550px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <!-- 加载中 -->
    <div v-if="loading" class="dialog-loading">
      <el-skeleton :rows="4" animated />
    </div>

    <!-- 内容 -->
    <div v-else class="knowledge-body">
      <!-- 决策辅助 -->
      <div v-if="hasDecision" class="decision-section">
        <div class="section-title">🎯 材料决策辅助</div>
        <div v-if="buyTips.length > 0" class="tip-block buy-block">
          <div class="tip-block-title">🛒 购买关注点</div>
          <div v-for="(t, i) in buyTips" :key="'b' + i" class="tip-item">
            <div class="tip-text">🛒 {{ t.tip }}</div>
            <div v-if="t.source_title" class="tip-source">
              来源：{{ t.source_title }}
              <span :class="riskTextClass(t.risk)">[{{ t.risk || '' }}风险]</span>
            </div>
          </div>
        </div>
        <div v-if="acceptanceTips.length > 0" class="tip-block accept-block">
          <div class="tip-block-title">🔍 验收关注点</div>
          <div v-for="(t, i) in acceptanceTips" :key="'a' + i" class="tip-item">
            <div class="tip-text">🔍 {{ t.tip }}</div>
            <div v-if="t.source_title" class="tip-source">
              来源：{{ t.source_title }}
              <span :class="riskTextClass(t.risk)">[{{ t.risk || '' }}风险]</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 知识库关联 -->
      <div class="knowledge-list">
        <div class="section-title" :class="{ 'has-decision': hasDecision }">📚 知识库关联</div>
        <div v-if="knowledge.length > 0">
          <div v-for="(n, i) in knowledge" :key="i" class="knowledge-item">
            <span :class="riskDotClass(n.risk)">{{ riskEmoji(n.risk) }}</span>
            <div class="knowledge-content">
              <div class="knowledge-title">{{ n.title }}</div>
              <div class="knowledge-meta">
                {{ n.category || '' }} {{ n.source_level ? '· 可信度 ' + n.source_level : '' }}
              </div>
            </div>
          </div>
        </div>
        <div v-else class="empty-knowledge">
          <p>暂无相关知识</p>
        </div>
      </div>
    </div>

    <template #footer>
      <el-button @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import { materialApi } from '@/api/material'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  materialId: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

const visible = ref(props.modelValue)
const loading = ref(false)
const material = ref(null)

const materialName = computed(() => material.value?.name || '材料')

const knowledge = computed(() => {
  const kn = material.value?.related_knowledge
  return Array.isArray(kn) ? kn : []
})

const decision = computed(() => material.value?.decision_support || {})

const buyTips = computed(() => {
  const tips = decision.value?.buy_tips
  return Array.isArray(tips) ? tips : []
})

const acceptanceTips = computed(() => {
  const tips = decision.value?.acceptance_tips
  return Array.isArray(tips) ? tips : []
})

const hasDecision = computed(() => buyTips.value.length > 0 || acceptanceTips.value.length > 0)

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.materialId) {
    loadMaterial()
  }
})

watch(visible, (val) => emit('update:modelValue', val))

async function loadMaterial() {
  loading.value = true
  material.value = null
  try {
    material.value = await materialApi.get(props.materialId)
  } catch {
    material.value = null
  } finally {
    loading.value = false
  }
}

function riskEmoji(risk) {
  if (risk === '高') return '🔴'
  if (risk === '中') return '🟡'
  return '🟢'
}

function riskDotClass(risk) {
  if (risk === '高') return 'risk-high'
  if (risk === '中') return 'risk-medium'
  return 'risk-low'
}

function riskTextClass(risk) {
  if (risk === '高') return 'risk-text-high'
  if (risk === '中') return 'risk-text-medium'
  return 'risk-text-low'
}

function onClose() {
  emit('update:modelValue', false)
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.dialog-loading { padding: $spacing-6 $spacing-4; text-align: center; }

.knowledge-body {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.section-title {
  font-size: $font-size-sm;
  font-weight: 600;
  color: $color-primary;

  &.has-decision { color: $color-text; }
}

.decision-section {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.tip-block {
  padding: $spacing-2;
  border-radius: $radius-sm;

  &.buy-block { background: rgba($color-primary, 0.06); }
  &.accept-block { background: rgba($color-warning, 0.06); }

  .tip-block-title {
    font-size: $font-size-sm;
    font-weight: 600;
    margin-bottom: $spacing-1;

    &.buy-block { color: $color-primary; }
  }
}

.tip-item {
  padding: 6px 0;
  border-bottom: 1px solid $color-border;

  &:last-child { border-bottom: none; }

  .tip-text { font-weight: 600; font-size: $font-size-sm; }
  .tip-source {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-top: 2px;
  }
}

.knowledge-list {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.knowledge-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 8px 0;
  border-bottom: 1px solid $color-border;

  &:last-child { border-bottom: none; }

  .knowledge-content { flex: 1; }
  .knowledge-title { font-weight: 600; font-size: $font-size-sm; }
  .knowledge-meta { font-size: $font-size-xs; color: $color-text-secondary; margin-top: 2px; }
}

.empty-knowledge {
  text-align: center;
  color: $color-text-secondary;
  padding: $spacing-3;
  font-size: $font-size-sm;
}

.risk-high { color: $color-danger; }
.risk-medium { color: $color-warning; }
.risk-low { color: $color-success; }
.risk-text-high { color: $color-danger; }
.risk-text-medium { color: $color-warning; }
.risk-text-low { color: $color-success; }

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
