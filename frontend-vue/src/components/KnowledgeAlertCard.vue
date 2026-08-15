<template>
  <el-card v-if="alerts && alerts.length > 0" class="section-card knowledge-alert-card" shadow="never">
    <template #header>
      <div class="card-header-flex">
        <span class="card-title">⚠️ 阶段避坑指南</span>
        <el-button text size="small" @click="goToSearch">搜索更多 ></el-button>
      </div>
    </template>
    <div class="alert-stage">{{ stageName }}</div>
    <div class="alert-list">
      <div
        v-for="a in alerts"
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
            <span v-if="a.question_tags && a.question_tags.length" class="alert-tags">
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
import { useRouter } from 'vue-router'

const props = defineProps({
  stageName: { type: String, default: '' },
  alerts: { type: Array, default: () => [] },
})

const router = useRouter()

function riskTagType(risk) {
  if (risk.includes('高')) return 'danger'
  if (risk.includes('中')) return 'warning'
  return 'info'
}

function goToDetail(knId) {
  router.push(`/knowledge/${knId}`)
}

function goToSearch() {
  router.push('/knowledge')
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.knowledge-alert-card {
  border-left: 3px solid $color-danger;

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
