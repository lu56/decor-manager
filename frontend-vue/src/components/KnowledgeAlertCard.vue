<template>
  <el-card v-if="visibleAlerts.length > 0" class="section-card knowledge-alert-card" shadow="never">
    <template #header>
      <div class="card-header-flex">
        <span class="card-title">⚠️ 阶段避坑指南</span>
        <div class="header-actions">
          <el-button text size="small" @click="dismissAll">全部已读</el-button>
          <el-button text size="small" @click="goToSearch">搜索更多 ></el-button>
        </div>
      </div>
    </template>
    <div class="alert-stage">{{ stageName }}</div>
    <div class="alert-list">
      <div
        v-for="a in visibleAlerts"
        :key="a.id"
        class="alert-item"
        @click="goToDetail(a.id)"
      >
        <el-tag
          :type="riskTagType(a.risk)"
          effect="dark"
          size="small"
          class="alert-risk"
        >{{ a.risk }}</el-tag>
        <div class="alert-body">
          <div class="alert-title">{{ a.title }}</div>
          <div class="alert-meta">
            <span class="alert-category">{{ a.category }}</span>
            <span v-if="a.reason" class="alert-reason">{{ a.reason }}</span>
            <span v-else-if="a.question_tags && a.question_tags.length" class="alert-tags">
              {{ a.question_tags.join(' · ') }}
            </span>
          </div>
        </div>
        <el-icon class="alert-arrow"><ArrowRight /></el-icon>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { filterUnviewed, markViewed, dismissKn } from '@/utils/knowledgeFeedback'

const props = defineProps({
  stageName: { type: String, default: '' },
  alerts: { type: Array, default: () => [] },
})

const router = useRouter()
const feedbackTick = ref(0)  // 触发 computed 重算

// D13.7.3: 过滤掉用户已查看/已忽略的知识提醒
const visibleAlerts = computed(() => {
  feedbackTick.value  // 依赖 ref，使其可被触发
  return filterUnviewed(props.alerts || [])
})

function riskTagType(risk) {
  if (risk.includes('高')) return 'danger'
  if (risk.includes('中')) return 'warning'
  return 'info'
}

function goToDetail(knId) {
  markViewed(knId)
  feedbackTick.value++
  router.push(`/knowledge/${knId}`)
}

function goToSearch() {
  router.push('/knowledge')
}

function dismissAll() {
  visibleAlerts.value.forEach(a => dismissKn(a.id))
  feedbackTick.value++
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.knowledge-alert-card {
  border-left: 3px solid $color-danger;

  .card-header-flex {
    display: flex;
    align-items: center;
    justify-content: space-between;

    .header-actions {
      display: flex;
      gap: $spacing-1;
    }
  }

  .alert-stage {
    font-size: $font-size-sm;
    color: $color-text-secondary;
    margin-bottom: $spacing-3;
    padding-left: $spacing-2;
  }
}

.alert-list {
  display: flex;
  flex-direction: column;
  gap: $spacing-2;
}

.alert-item {
  display: flex;
  align-items: center;
  gap: $spacing-3;
  padding: $spacing-3;
  border-radius: $radius-sm;
  background: $color-bg-secondary;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    background: $color-primary-light;
  }

  .alert-risk {
    flex-shrink: 0;
    min-width: 32px;
    text-align: center;
  }

  .alert-body {
    flex: 1;
    min-width: 0;
  }

  .alert-title {
    font-size: $font-size;
    font-weight: 500;
    color: $color-text;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .alert-meta {
    display: flex;
    gap: $spacing-2;
    margin-top: 2px;
    font-size: $font-size-xs;
    color: $color-text-secondary;

    .alert-reason {
      color: $color-primary;
    }

    .alert-tags {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  .alert-arrow {
    flex-shrink: 0;
    color: $color-text-secondary;
    font-size: $font-size-sm;
  }
}

@include respond-to(mobile) {
  .alert-item {
    .alert-title {
      white-space: normal;
    }
  }
}
</style>
