<template>
  <div class="knowledge-detail-page">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-wrapper">
      <el-skeleton :rows="8" animated />
    </div>

    <!-- 加载失败 -->
    <EmptyState
      v-else-if="error"
      mode="error"
      icon="⚠️"
      title="加载失败"
      :description="error"
      action-text="返回搜索"
      @action="router.push('/knowledge')"
    />

    <!-- 正常渲染 -->
    <template v-else-if="detail">
      <!-- 面包屑 -->
      <el-breadcrumb separator="/" class="page-breadcrumb">
        <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: '/knowledge' }">知识搜索</el-breadcrumb-item>
        <el-breadcrumb-item>{{ detail.title }}</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 知识卡片 -->
      <el-card shadow="never" class="detail-card">
        <template #header>
          <div class="card-header-row">
            <span class="card-title">{{ detail.title }}</span>
            <div class="header-tags">
              <el-tag :type="riskTagType(detail.risk)" effect="dark" size="small">{{ detail.risk }}</el-tag>
              <el-tag type="info" effect="plain" size="small">{{ detail.id }}</el-tag>
            </div>
          </div>
        </template>

        <!-- 基础信息 -->
        <div class="info-grid">
          <div class="info-item">
            <div class="info-label">阶段分类</div>
            <div class="info-value">{{ detail.stage || '-' }}</div>
          </div>
          <div class="info-item">
            <div class="info-label">知识类别</div>
            <div class="info-value">{{ detail.category || '-' }}</div>
          </div>
          <div class="info-item">
            <div class="info-label">来源等级</div>
            <div class="info-value">{{ detail.source_level || '-' }}</div>
          </div>
        </div>

        <!-- 关键词 -->
        <div v-if="detail.keywords && detail.keywords.length" class="tag-section">
          <span class="tag-label">关键词</span>
          <div class="tag-list">
            <el-tag v-for="kw in detail.keywords" :key="kw" size="small" effect="plain">{{ kw }}</el-tag>
          </div>
        </div>

        <!-- 常见问题标签 -->
        <div v-if="detail.question_tags && detail.question_tags.length" class="tag-section">
          <span class="tag-label">常见问题</span>
          <div class="tag-list">
            <el-tag v-for="t in detail.question_tags" :key="t" size="small" type="warning" effect="plain">{{ t }}</el-tag>
          </div>
        </div>

        <!-- 材料标签 -->
        <div v-if="detail.material_tags && detail.material_tags.length" class="tag-section">
          <span class="tag-label">材料标签</span>
          <div class="tag-list">
            <el-tag v-for="t in detail.material_tags" :key="t" size="small" type="success" effect="plain">{{ t }}</el-tag>
          </div>
        </div>

        <!-- 施工标签 -->
        <div v-if="detail.construction_tags && detail.construction_tags.length" class="tag-section">
          <span class="tag-label">施工标签</span>
          <div class="tag-list">
            <el-tag v-for="t in detail.construction_tags" :key="t" size="small" type="primary" effect="plain">{{ t }}</el-tag>
          </div>
        </div>
      </el-card>

      <!-- 返回按钮 -->
      <div class="back-row">
        <el-button @click="router.back()">返回</el-button>
        <el-button type="primary" @click="router.push('/knowledge')">搜索更多知识</el-button>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { knowledgeApi } from '@/api/knowledge'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const error = ref('')
const detail = ref(null)

const knId = computed(() => route.params.id || '')

function riskTagType(risk) {
  if (risk && risk.includes('高')) return 'danger'
  if (risk && risk.includes('中')) return 'warning'
  return 'info'
}

async function loadData() {
  if (!knId.value) {
    error.value = '缺少知识ID'
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    detail.value = await knowledgeApi.detail(knId.value)
    if (!detail.value) {
      error.value = '知识节点不存在'
    }
  } catch (err) {
    error.value = err.message || '加载失败'
  } finally {
    loading.value = false
  }
}

watch(() => route.params.id, () => {
  if (route.params.id) loadData()
})

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.knowledge-detail-page {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.loading-wrapper { padding: $spacing-6; }
.page-breadcrumb { margin-bottom: $spacing-2; }

.card-header-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: $spacing-3;

  .card-title {
    font-size: $font-size-xl;
    font-weight: 700;
    flex: 1;
    line-height: 1.4;
  }

  .header-tags {
    display: flex;
    gap: $spacing-1;
    flex-shrink: 0;
  }
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: $spacing-3;
  margin-bottom: $spacing-4;

  @include respond-to(mobile) {
    grid-template-columns: 1fr;
  }
}

.info-item {
  .info-label {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-bottom: 2px;
  }
  .info-value {
    font-size: $font-size;
    font-weight: 500;
  }
}

.tag-section {
  margin-bottom: $spacing-3;

  .tag-label {
    display: block;
    font-size: $font-size-xs;
    color: $color-text-secondary;
    margin-bottom: $spacing-1;
  }

  .tag-list {
    display: flex;
    flex-wrap: wrap;
    gap: $spacing-1;
  }
}

.back-row {
  display: flex;
  gap: $spacing-2;
  justify-content: center;
}
</style>
