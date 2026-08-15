<template>
  <div class="about-page">
    <!-- 面包屑 -->
    <el-breadcrumb separator="/" class="page-breadcrumb">
      <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
      <el-breadcrumb-item>关于</el-breadcrumb-item>
    </el-breadcrumb>

    <!-- 标题区 -->
    <el-card shadow="never" class="hero-card">
      <div class="hero-content">
        <div class="hero-icon">🏠</div>
        <h1 class="hero-title">新房装修数字管家</h1>
        <p class="hero-slogan">让装修过程清晰可控、有据可查</p>
        <div class="version-row">
          <el-tag type="primary" size="large" effect="dark">V{{ appVersion }}</el-tag>
          <span class="version-date">Git: {{ gitHash }} · 发布日期：2026-08-16</span>
        </div>
      </div>
    </el-card>

    <!-- 功能模块 -->
    <el-card shadow="never">
      <template #header><span class="card-title">🧩 功能模块</span></template>
      <div class="module-grid">
        <div v-for="m in modules" :key="m.title" class="module-item">
          <div class="module-name">{{ m.icon }} {{ m.title }}</div>
          <div class="module-desc">{{ m.desc }}</div>
        </div>
      </div>
    </el-card>

    <!-- 开发历程 -->
    <el-card shadow="never">
      <template #header><span class="card-title">📅 开发历程</span></template>
      <p class="dev-intro">系统经历 D1 ~ D11 共 11 个开发阶段迭代：</p>
      <div class="badge-list">
        <el-tag
          v-for="d in devHistory"
          :key="d.code"
          :type="d.highlight ? 'primary' : 'info'"
          :effect="d.highlight ? 'dark' : 'light'"
          class="dev-badge"
        >
          {{ d.code }} {{ d.name }}
        </el-tag>
      </div>
    </el-card>

    <!-- 技术栈 -->
    <el-card shadow="never" class="tech-card">
      <div class="tech-content">
        <p class="tech-text">技术栈：Python + FastAPI + PostgreSQL + Vue 3 + Element Plus + Vite</p>
        <p class="tech-copy">中电信人工智能公司 · 2026</p>
      </div>
    </el-card>
  </div>
</template>

<script setup>
// 版本号和 Git 号（构建时注入）
const appVersion = __APP_VERSION__
const gitHash = __GIT_HASH__

const modules = [
  { icon: '📋', title: '装修计划', desc: '阶段管理 / 任务追踪 / 验收检查' },
  { icon: '📁', title: '装修档案', desc: '过程沉淀 / 经验总结' },
  { icon: '💰', title: '费用管理', desc: '支出记录 / 分类统计' },
  { icon: '🔍', title: '问题管理', desc: '问题记录 / 闭环追踪' },
  { icon: '📊', title: '装修总结', desc: '阶段报告 / 经验沉淀' },
  { icon: '📷', title: '图片档案', desc: '施工照片 / 按阶段归档' },
  { icon: '📦', title: '材料档案', desc: '材料记录 / 知识辅助' },
  { icon: '📝', title: '事件记录', desc: '施工日志 / 自动追踪' },
]

const devHistory = [
  { code: 'D1', name: '骨架搭建', highlight: false },
  { code: 'D2', name: '模板引擎', highlight: false },
  { code: 'D3', name: '项目管理', highlight: false },
  { code: 'D4', name: '阶段任务', highlight: false },
  { code: 'D5', name: '检查项', highlight: false },
  { code: 'D6', name: '问题闭环', highlight: false },
  { code: 'D7', name: '知识库', highlight: false },
  { code: 'D8', name: '装修过程', highlight: false },
  { code: 'D9', name: 'UI产品化', highlight: false },
  { code: 'D10', name: '发布验证', highlight: false },
  { code: 'D11', name: 'Vue3重构', highlight: true },
]
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.about-page {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.page-breadcrumb { margin-bottom: $spacing-2; }

.card-title {
  font-size: $font-size-lg;
  font-weight: 600;
}

// 标题区
.hero-card .hero-content {
  text-align: center;
  padding: $spacing-8 $spacing-4;

  .hero-icon {
    font-size: 64px;
    margin-bottom: $spacing-4;
  }

  .hero-title {
    font-size: $font-size-2xl;
    color: $color-text;
    margin: 0 0 $spacing-2;
  }

  .hero-slogan {
    color: $color-text-secondary;
    margin: 0 0 $spacing-4;
  }

  .version-row {
    display: inline-flex;
    align-items: center;
    gap: $spacing-2;
    background: $color-bg;
    padding: $spacing-2 $spacing-4;
    border-radius: $radius-sm;

    .version-date {
      font-size: $font-size-sm;
      color: $color-text-secondary;
    }
  }
}

// 功能模块
.module-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: $spacing-3;

  @include respond-to(mobile) {
    grid-template-columns: repeat(2, 1fr);
  }

  @include respond-to(mini) {
    grid-template-columns: 1fr;
  }
}

.module-item {
  padding: $spacing-2;

  .module-name {
    font-size: $font-size;
    font-weight: 600;
    margin-bottom: 2px;
  }

  .module-desc {
    font-size: $font-size-sm;
    color: $color-text-secondary;
    font-weight: 400;
  }
}

// 开发历程
.dev-intro {
  color: $color-text-secondary;
  margin-bottom: $spacing-3;
  font-size: $font-size-sm;
}

.badge-list {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-2;
}

.dev-badge {
  font-size: $font-size-xs;
}

// 技术栈
.tech-card {
  .tech-content {
    text-align: center;
    padding: $spacing-2;

    .tech-text {
      color: $color-text-secondary;
      font-size: $font-size-sm;
      margin: 0;
    }

    .tech-copy {
      color: $color-text-secondary;
      font-size: $font-size-xs;
      margin-top: $spacing-2;
    }
  }
}
</style>
