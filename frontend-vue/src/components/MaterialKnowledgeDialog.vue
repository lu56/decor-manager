<template>
  <el-dialog
    v-model="visible"
    :title="`📖 ${materialName} — 知识辅助`"
    width="600px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <!-- 加载中 -->
    <div v-if="loading" class="dialog-loading">
      <el-skeleton :rows="5" animated />
    </div>

    <!-- 内容 -->
    <div v-else class="knowledge-body">
      <!-- 选购建议 -->
      <div v-if="buyTips.length > 0" class="section">
        <div class="section-header buy-header">
          <span class="section-icon">🛒</span>
          <span class="section-title">选购建议</span>
        </div>
        <div class="section-content">
          <div v-for="(t, i) in buyTips" :key="'b' + i" class="tip-item">
            <span :class="riskDotClass(t.risk)">{{ riskEmoji(t.risk) }}</span>
            <div class="tip-body">
              <div class="tip-text">{{ t.tip }}</div>
              <div v-if="t.source_title" class="tip-source">来源：{{ t.source_title }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- 风险提示（从验收关注点中提取风险项） -->
      <div v-if="acceptanceTips.length > 0" class="section">
        <div class="section-header accept-header">
          <span class="section-icon">⚠️</span>
          <span class="section-title">验收关注点</span>
        </div>
        <div class="section-content">
          <div v-for="(t, i) in acceptanceTips" :key="'a' + i" class="tip-item">
            <span :class="riskDotClass(t.risk)">{{ riskEmoji(t.risk) }}</span>
            <div class="tip-body">
              <div class="tip-text">{{ t.tip }}</div>
              <div v-if="t.source_title" class="tip-source">来源：{{ t.source_title }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- 知识库关联 -->
      <div class="section">
        <div class="section-header knowledge-header">
          <span class="section-icon">📚</span>
          <span class="section-title">知识库关联 <span v-if="knowledge.length > 0" class="count-badge">{{ knowledge.length }}</span></span>
        </div>
        <div class="section-content">
          <div v-if="knowledge.length > 0">
            <div v-for="(n, i) in knowledge" :key="i" class="knowledge-item">
              <span :class="riskDotClass(n.risk)">{{ riskEmoji(n.risk) }}</span>
              <div class="knowledge-content">
                <div class="knowledge-title">{{ n.title }}</div>
                <div class="knowledge-meta">
                  {{ n.category || '' }}
                  <template v-if="n.source_level"> · 可信度 {{ n.source_level }}</template>
                </div>
              </div>
            </div>
          </div>
          <div v-else class="empty-hint">暂无相关知识</div>
        </div>
      </div>

      <!-- 无任何数据 -->
      <div v-if="!hasDecision && knowledge.length === 0" class="empty-hint">
       暂无该材料的知识辅助信息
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

.section {
  border: 1px solid $color-border;
  border-radius: $radius;
  overflow: hidden;
}

.section-header {
  display: flex;
  align-items: center;
  gap: $spacing-1;
  padding: $spacing-2 $spacing-3;
  font-weight: 600;
  font-size: $font-size-sm;

  .section-icon { font-size: $font-size; }

  &.buy-header {
    background: rgba($color-primary, 0.06);
    color: $color-primary;
  }

  &.accept-header {
    background: rgba($color-warning, 0.06);
    color: $color-warning;
  }

  &.knowledge-header {
    background: $color-bg-secondary;
    color: $color-text;
  }
}

.section-content {
  padding: $spacing-2 $spacing-3;
}

.tip-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 6px 0;
  border-bottom: 1px solid $color-border;

  &:last-child { border-bottom: none; }

  .tip-body { flex: 1; min-width: 0; }
  .tip-text { font-size: $font-size-sm; }
  .tip-source {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-top: 2px;
  }
}

.knowledge-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 8px 0;
  border-bottom: 1px solid $color-border;

  &:last-child { border-bottom: none; }

  .knowledge-content { flex: 1; min-width: 0; }
  .knowledge-title { font-weight: 600; font-size: $font-size-sm; }
  .knowledge-meta {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-top: 2px;
  }
}

.count-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 9px;
  background: $color-text-secondary;
  color: white;
  font-size: $font-size-xs;
  font-weight: 600;
}

.empty-hint {
  text-align: center;
  color: $color-text-secondary;
  padding: $spacing-3;
  font-size: $font-size-sm;
}

.risk-high { color: $color-danger; flex-shrink: 0; }
.risk-medium { color: $color-warning; flex-shrink: 0; }
.risk-low { color: $color-success; flex-shrink: 0; }

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
