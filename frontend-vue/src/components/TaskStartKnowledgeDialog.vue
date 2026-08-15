<template>
  <el-dialog
    v-model="visible"
    title="⚠️ 开工前必读"
    width="540px"
    :close-on-click-modal="false"
    align-center
  >
    <div class="dialog-body">
      <div class="dialog-intro">
        即将开始「<strong>{{ taskName }}</strong>」，以下高风险知识请务必注意：
      </div>
      <div class="kn-list">
        <div
          v-for="kn in highRiskNodes"
          :key="kn.id"
          class="kn-item"
        >
          <div class="kn-header">
            <el-tag type="danger" effect="dark" size="small">高风险</el-tag>
            <span class="kn-title" @click="goToDetail(kn.id)">{{ kn.title }}</span>
          </div>
          <div v-if="kn.reason" class="kn-reason">{{ kn.reason }}</div>
          <div v-if="kn.question_tags && kn.question_tags.length" class="kn-tags">
            <el-tag v-for="t in kn.question_tags" :key="t" size="small" effect="plain" round>{{ t }}</el-tag>
          </div>
        </div>
      </div>
    </div>
    <template #footer>
      <el-button @click="visible = false">稍后看</el-button>
      <el-button type="primary" @click="handleConfirm">知道了，开始施工</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { filterUnviewed, markViewed } from '@/utils/knowledgeFeedback'

const router = useRouter()
const visible = ref(false)
const taskName = ref('')
const highRiskNodes = ref([])

function show(name, relatedKnowledge) {
  // D13.7.3: 过滤掉已查看/已忽略的高风险知识
  const filtered = filterUnviewed(relatedKnowledge || [])
  highRiskNodes.value = filtered.filter(
    kn => kn.risk && kn.risk.includes('高')
  )
  taskName.value = name
  if (highRiskNodes.value.length > 0) {
    visible.value = true
  }
}

function goToDetail(knId) {
  markViewed(knId)
  router.push(`/knowledge/${knId}`)
}

function handleConfirm() {
  visible.value = false
}

defineExpose({ show })
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.dialog-body {
  .dialog-intro {
    font-size: $font-size;
    color: $color-text;
    margin-bottom: $spacing-4;
  }
}

.kn-list {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.kn-item {
  padding: $spacing-3;
  border-radius: $radius-sm;
  background: $color-danger-light;
  border-left: 3px solid $color-danger;
}

.kn-reason {
  margin-top: $spacing-1;
  margin-left: 44px;
  font-size: $font-size-xs;
  color: $color-primary;
}

.kn-header {
  display: flex;
  align-items: center;
  gap: $spacing-2;

  .kn-title {
    font-size: $font-size;
    font-weight: 500;
    cursor: pointer;
    color: $color-text;

    &:hover {
      color: $color-primary;
    }
  }
}

.kn-tags {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-1;
  margin-top: $spacing-2;
  margin-left: 44px;
}
</style>
