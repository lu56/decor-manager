<template>
  <el-card class="project-header" shadow="never">
    <div class="header-top">
      <div class="header-info">
        <h1 class="project-name">{{ project.name }}</h1>
        <StatusBadge :status="project.status" :status-map="PROJECT_STATUS" />
        <span class="meta-item">{{ renoTypeText(project.renovation_type) }}</span>
        <span v-if="project.budget_total" class="meta-item">{{ formatMoney(safeNumber(project.budget_total)) }}</span>
        <span v-if="project.start_date" class="meta-item">{{ formatDate(project.start_date) }} ~ {{ formatDate(project.expected_end_date) }}</span>
      </div>
      <div class="header-actions">
        <el-button size="small" @click="$emit('navigate', { path: '/archive', query: { id: projectId } })">装修档案</el-button>
        <el-button size="small" @click="$emit('navigate', { path: '/gallery', query: { id: projectId } })">图片浏览</el-button>
        <el-button size="small" @click="$emit('navigate', { path: '/event', query: { id: projectId } })">事件记录</el-button>
        <el-button size="small" @click="$emit('navigate', { path: '/material', query: { id: projectId } })">材料档案</el-button>
        <el-button size="small" @click="$emit('navigate', { path: '/expense', query: { id: projectId } })">费用管理</el-button>
        <el-button size="small" @click="$emit('navigate', { path: '/issue', query: { id: projectId } })">问题跟踪</el-button>
        <el-button size="small" type="danger" plain @click="$emit('delete')">删除项目</el-button>
      </div>
    </div>

    <el-collapse-transition>
      <div v-show="houseExpanded" class="house-info">
        <div class="info-grid">
          <div class="info-item"><span class="info-label">小区</span><span class="info-value">{{ houseInfo.community || '-' }}</span></div>
          <div class="info-item"><span class="info-label">楼栋</span><span class="info-value">{{ houseInfo.building || '-' }}</span></div>
          <div class="info-item"><span class="info-label">房号</span><span class="info-value">{{ houseInfo.room_no || '-' }}</span></div>
          <div class="info-item"><span class="info-label">户型</span><span class="info-value">{{ houseInfo.layout || '-' }}</span></div>
          <div class="info-item"><span class="info-label">建筑面积</span><span class="info-value">{{ houseInfo.gross_area ? safeNumber(houseInfo.gross_area) + ' m²' : '-' }}</span></div>
          <div class="info-item"><span class="info-label">套内面积</span><span class="info-value">{{ houseInfo.net_area ? safeNumber(houseInfo.net_area) + ' m²' : '-' }}</span></div>
          <div class="info-item"><span class="info-label">楼层</span><span class="info-value">{{ houseInfo.floor || '-' }}</span></div>
          <div class="info-item"><span class="info-label">朝向</span><span class="info-value">{{ houseInfo.facing || '-' }}</span></div>
          <div class="info-item"><span class="info-label">交付状态</span><span class="info-value">{{ houseInfo.delivery_status || '-' }}</span></div>
        </div>
      </div>
    </el-collapse-transition>
    <el-link type="primary" underline="never" class="house-toggle" @click="houseExpanded = !houseExpanded">
      {{ houseExpanded ? '收起房屋信息' : '展开房屋信息' }}
    </el-link>
  </el-card>
</template>

<script setup>
import { ref, computed } from 'vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { PROJECT_STATUS, renoTypeText } from '@/utils/constants'
import { safeNumber, formatMoney, formatDate } from '@/utils/format'

const props = defineProps({
  project: { type: Object, required: true },
  projectId: { type: [String, Number], required: true },
})

defineEmits(['navigate', 'delete'])

const houseExpanded = ref(false)
const houseInfo = computed(() => props.project.house_info || {})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.project-header {
  .header-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: $spacing-4;
    flex-wrap: wrap;
  }

  .header-info {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: $spacing-2;

    .project-name {
      font-size: $font-size-xl;
      font-weight: 700;
      margin: 0;
    }

    .meta-item {
      font-size: $font-size-sm;
      color: $color-text-secondary;

      &::before {
        content: '·';
        margin-right: $spacing-1;
      }

      &:first-of-type::before {
        display: none;
      }
    }
  }

  .header-actions {
    display: flex;
    flex-wrap: wrap;
    gap: $spacing-1;
  }

  .house-info {
    margin-top: $spacing-3;
    padding-top: $spacing-3;
    border-top: 1px solid $color-border;

    .info-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: $spacing-3;

      @include respond-to(mobile) {
        grid-template-columns: repeat(2, 1fr);
      }
      @include respond-to(mini) {
        grid-template-columns: 1fr;
      }
    }

    .info-item {
      display: flex;
      flex-direction: column;
      gap: 2px;

      .info-label {
        font-size: $font-size-xs;
        color: $color-text-secondary;
      }

      .info-value {
        font-size: $font-size;
        font-weight: 500;
      }
    }
  }

  .house-toggle {
    margin-top: $spacing-2;
    font-size: $font-size-sm;
  }

  @include respond-to(mobile) {
    .header-top {
      flex-direction: column;

      .header-actions {
        width: 100%;

        .el-button {
          flex: 1 1 calc(50% - 2px);
        }
      }

      .project-name {
        font-size: $font-size-lg;
      }
    }
  }
}
</style>
