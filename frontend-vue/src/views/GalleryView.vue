<template>
  <div class="gallery-page">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-wrapper">
      <el-skeleton :rows="8" animated />
    </div>

    <!-- 错误状态 -->
    <EmptyState
      v-else-if="error"
      mode="error"
      icon="⚠️"
      title="加载失败"
      :description="error"
      action-text="刷新重试"
      @action="loadData"
    />

    <!-- 缺少参数 -->
    <EmptyState
      v-else-if="!projectId"
      mode="error"
      icon="⚠️"
      title="请先选择项目"
      description="请从首页选择一个装修项目"
      action-text="返回首页"
      @action="router.push('/home')"
    />

    <!-- 正常渲染 -->
    <template v-else>
      <!-- 面包屑 -->
      <el-breadcrumb separator="/" class="page-breadcrumb">
        <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: `/project/${projectId}` }">{{ projectName || '项目详情' }}</el-breadcrumb-item>
        <el-breadcrumb-item>图片浏览</el-breadcrumb-item>
      </el-breadcrumb>

      <!-- 工具栏 -->
      <el-card shadow="never" class="toolbar-card">
        <div class="toolbar-row">
          <span class="page-title">🖼️ 装修图片</span>
          <el-button type="primary" size="small" @click="showUpload">📤 上传图片</el-button>
        </div>
        <div class="filter-row">
          <el-radio-group v-model="filterCategory" size="small" @change="loadImages">
            <el-radio-button value="">全部</el-radio-button>
            <el-radio-button
              v-for="c in GALLERY_CATEGORIES"
              :key="c.key"
              :value="c.key"
            >{{ c.icon }} {{ c.label }}</el-radio-button>
          </el-radio-group>
        </div>
        <div class="count-text">共 {{ images.length }} 张图片</div>
      </el-card>

      <!-- 按阶段归档 -->
      <el-card v-if="archive.length > 0" shadow="never" class="archive-card">
        <template #header>
          <span class="card-title">📁 按阶段归档</span>
        </template>
        <div class="archive-list">
          <div
            v-for="a in archive"
            :key="a.stage_name"
            class="archive-item"
            :class="{ 'no-images': a.image_count === 0 }"
          >
            <div class="archive-label">{{ a.stage_name }}</div>
            <div class="archive-bar-track">
              <div
                class="archive-bar-fill"
                :style="{ width: getArchivePct(a.image_count) + '%' }"
              ></div>
            </div>
            <div class="archive-count">{{ a.image_count }}</div>
          </div>
        </div>
      </el-card>

      <!-- 图片网格 -->
      <div v-if="images.length > 0" class="gallery-grid">
        <div
          v-for="img in images"
          :key="img.id"
          class="gallery-card"
          @click="showDetail(img.id)"
        >
          <div class="gallery-thumb">
            <img
              :src="imageApi.fileUrl(img.id)"
              :alt="img.file_name"
              loading="lazy"
            />
          </div>
          <div class="gallery-meta">
            <span class="gallery-badge">{{ getCategoryLabel(img.category) }}{{ img.sub_category ? ' / ' + img.sub_category : '' }}</span>
            <span class="gallery-time">{{ img.taken_time ? formatDate(img.taken_time) : formatDate(img.created_at) }}</span>
          </div>
          <p class="gallery-desc">{{ img.description || img.file_name }}</p>
          <!-- D14.2: 关联任务/事件标签 -->
          <div v-if="img.task_name || img.event_title" class="gallery-links">
            <span v-if="img.task_name" class="link-tag link-task">🔨 {{ img.task_name }}</span>
            <span v-if="img.event_title" class="link-tag link-event">📋 {{ img.event_title }}</span>
          </div>
        </div>
      </div>

      <!-- 空数据 -->
      <EmptyState
        v-else
        mode="empty"
        icon="📷"
        title="暂未上传装修照片"
          description="上传施工过程照片，按阶段归档浏览，方便后期复盘"
        action-text="上传照片"
        @action="showUpload"
      />

      <!-- 弹窗 -->
      <ImageUploadDialog
        v-model="uploadVisible"
        :project-id="projectId"
        @uploaded="onUploaded"
      />
      <ImageDetailDialog
        v-model="detailVisible"
        :image-id="detailId"
        :project-id="projectId"
        @deleted="onDeleted"
      />
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { imageApi } from '@/api/image'
import { projectApi } from '@/api/project'
import { dashboardApi } from '@/api/dashboard'
import { useProjectStore } from '@/stores/project'
import { GALLERY_CATEGORIES } from '@/utils/constants'
import { formatDate } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'
import ImageUploadDialog from '@/components/ImageUploadDialog.vue'
import ImageDetailDialog from '@/components/ImageDetailDialog.vue'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

const projectId = computed(() => route.query.project_id || route.query.id || projectStore.currentProjectId || '')

const loading = ref(true)
const error = ref('')
const projectName = ref('')
const images = ref([])
const filterCategory = ref('')
const archive = ref([])

const uploadVisible = ref(false)
const detailVisible = ref(false)
const detailId = ref('')

// Archive max count for bar width
const maxArchiveCount = computed(() => {
  if (archive.value.length === 0) return 1
  return Math.max(...archive.value.map(a => a.image_count || 0), 1)
})

function getArchivePct(count) {
  return Math.round((count || 0) / maxArchiveCount.value * 100)
}

function getCategoryLabel(key) {
  const c = GALLERY_CATEGORIES.find(c => c.key === key)
  return c ? c.label : key
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const project = await projectApi.get(projectId.value)
    if (!project) {
      error.value = '项目不存在或加载失败'
      return
    }
    projectName.value = project.name || ''
    await Promise.all([loadImages(), loadArchive()])
  } catch {
    error.value = '加载失败，请检查网络'
  } finally {
    loading.value = false
  }
}

async function loadImages() {
  try {
    const params = {}
    if (filterCategory.value) params.category = filterCategory.value
    const data = await imageApi.list(projectId.value, params)
    images.value = data?.list || []
  } catch {
    images.value = []
  }
}

async function loadArchive() {
  try {
    const dash = await dashboardApi.getStats(projectId.value)
    if (dash?.image_archive && Array.isArray(dash.image_archive)) {
      const totalImages = dash.image_archive.reduce((sum, a) => sum + (a.image_count || 0), 0)
      archive.value = totalImages > 0 ? dash.image_archive : []
    } else {
      archive.value = []
    }
  } catch {
    archive.value = []
  }
}

function showUpload() {
  uploadVisible.value = true
}

function showDetail(id) {
  detailId.value = id
  detailVisible.value = true
}

function onUploaded() {
  loadImages()
  loadArchive()
}

function onDeleted() {
  loadImages()
  loadArchive()
}

onMounted(() => {
  if (projectId.value) {
    loadData()
  } else {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.gallery-page {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.loading-wrapper { padding: $spacing-6; }
.page-breadcrumb { margin-bottom: $spacing-2; }

.toolbar-card {
  .toolbar-row {
    display: flex;
    justify-content: space-between;
    align-items: center;

    .page-title { font-size: $font-size-lg; font-weight: 600; }
  }

  .filter-row {
    margin-top: $spacing-2;

    :deep(.el-radio-group) {
      flex-wrap: wrap;
    }
  }

  .count-text {
    margin-top: $spacing-2;
    font-size: $font-size-sm;
    color: $color-text-secondary;
  }
}

.archive-card {
  .card-title { font-weight: 600; }
}

.archive-list {
  display: flex;
  flex-direction: column;
  gap: $spacing-1;
}

.archive-item {
  display: flex;
  align-items: center;
  gap: $spacing-2;
  padding: 6px 0;

  &.no-images { opacity: 0.5; }

  .archive-label {
    width: 100px;
    font-size: $font-size-sm;
    font-weight: 600;
    flex-shrink: 0;
  }

  .archive-bar-track {
    flex: 1;
    height: 20px;
    background: $color-bg;
    border-radius: 4px;
    overflow: hidden;
  }

  .archive-bar-fill {
    height: 100%;
    background: $color-primary;
    border-radius: 4px;
    transition: width 0.3s;
  }

  .archive-count {
    width: 50px;
    text-align: right;
    font-size: $font-size-sm;
    font-weight: 600;
    flex-shrink: 0;
  }

  @include respond-to(mini) {
    .archive-label { width: 70px; }
    .archive-count { width: 35px; }
  }
}

.gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: $spacing-3;

  @include respond-to(mobile) {
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: $spacing-2;
  }
}

.gallery-card {
  background: $color-bg-secondary;
  border: 1px solid $color-border;
  border-radius: $radius-sm;
  overflow: hidden;
  cursor: pointer;
  transition: box-shadow 0.2s, transform 0.2s;

  &:hover {
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    transform: translateY(-2px);
  }
}

.gallery-thumb {
  width: 100%;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  background: $color-bg;

  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
}

.gallery-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: $spacing-1 $spacing-2;

  .gallery-badge {
    font-size: $font-size-xs;
    color: $color-text-secondary;
    background: $color-bg-secondary;
    padding: 2px 6px;
    border-radius: $radius-sm;
  }

  .gallery-time {
    font-size: $font-size-xs;
    color: $color-text-secondary;
  }
}

.gallery-desc {
  padding: 0 $spacing-2 $spacing-2;
  font-size: $font-size-sm;
  color: $color-text;
  margin: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.gallery-links {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: 0 $spacing-2 $spacing-2;

  .link-tag {
    font-size: $font-size-xs;
    padding: 2px 6px;
    border-radius: $radius-sm;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 100%;
  }

  .link-task {
    color: $color-primary;
    background: rgba(64, 158, 255, 0.08);
  }

  .link-event {
    color: $color-text-secondary;
    background: $color-bg;
  }
}
</style>
