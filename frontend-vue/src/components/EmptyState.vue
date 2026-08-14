<template>
  <div class="empty-state-wrapper" :class="mode">
    <!-- onboarding 模式：首次使用引导（继承 D10.0 renderEmptyState） -->
    <template v-if="mode === 'onboarding'">
      <div class="empty-icon">{{ icon || '🏠' }}</div>
      <h2 class="empty-title">{{ title || '欢迎使用装修数字管家' }}</h2>
      <p class="empty-desc">{{ description || '从头到尾管理你的装修全流程' }}</p>
      <div class="empty-steps">
        <div class="step"><span class="step-num">1</span><span>创建项目</span></div>
        <div class="step"><span class="step-num">2</span><span>设置阶段</span></div>
        <div class="step"><span class="step-num">3</span><span>记录过程</span></div>
      </div>
      <el-button v-if="actionText" type="primary" size="large" @click="$emit('action')">
        {{ actionText }}
      </el-button>
    </template>

    <!-- empty 模式：暂无数据（继承 D10.0 empty-state-enhanced） -->
    <template v-else-if="mode === 'empty'">
      <div class="empty-icon">{{ icon || '📭' }}</div>
      <h3 class="empty-title">{{ title || '暂无数据' }}</h3>
      <p class="empty-desc">{{ description }}</p>
      <el-button v-if="actionText" type="primary" @click="$emit('action')">
        {{ actionIcon }} {{ actionText }}
      </el-button>
    </template>

    <!-- error 模式：加载异常（继承 D10.0 renderErrorState） -->
    <template v-else-if="mode === 'error'">
      <div class="empty-icon">{{ icon || '⚠️' }}</div>
      <h3 class="empty-title">{{ title || '加载失败' }}</h3>
      <p class="empty-desc">{{ description || '请检查网络后重试' }}</p>
      <el-button v-if="actionText" type="primary" @click="$emit('action')">
        {{ actionIcon }} {{ actionText }}
      </el-button>
    </template>
  </div>
</template>

<script setup>
defineProps({
  mode: {
    type: String,
    default: 'empty',
    validator: (v) => ['onboarding', 'empty', 'error'].includes(v),
  },
  icon: { type: String, default: '' },
  title: { type: String, default: '' },
  description: { type: String, default: '' },
  actionText: { type: String, default: '' },
  actionIcon: { type: String, default: '' },
})
defineEmits(['action'])
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.empty-state-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: $spacing-8 $spacing-4;
  text-align: center;

  .empty-icon {
    font-size: 64px;
    margin-bottom: $spacing-4;
  }

  .empty-title {
    font-size: $font-size-xl;
    font-weight: 600;
    margin-bottom: $spacing-2;
    color: $color-text;
  }

  .empty-desc {
    font-size: $font-size;
    color: $color-text-secondary;
    margin-bottom: $spacing-4;
    max-width: 400px;
  }

  // onboarding 模式放大
  &.onboarding {
    .empty-icon { font-size: 80px; }
    .empty-title { font-size: $font-size-2xl; }

    .empty-steps {
      display: flex;
      gap: $spacing-6;
      margin: $spacing-4 0 $spacing-6;
      flex-wrap: wrap;
      justify-content: center;

      .step {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: $spacing-1;
        font-size: $font-size-sm;
        color: $color-text-secondary;

        .step-num {
          width: 36px;
          height: 36px;
          border-radius: 50%;
          background: $color-primary;
          color: #fff;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 700;
          font-size: $font-size-lg;
        }
      }

      @include respond-to(mini) {
        flex-direction: column;
        gap: $spacing-3;
      }
    }
  }

  // error 模式
  &.error .empty-icon { font-size: 56px; }
}
</style>
