<template>
  <el-dialog
    v-model="visible"
    title="图片详情"
    width="700px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <!-- 加载中 -->
    <div v-if="loading" class="dialog-loading">
      <el-skeleton :rows="6" animated />
    </div>

    <!-- 内容 -->
    <div v-else-if="image" class="detail-body">
      <!-- 大图 -->
      <div class="image-wrap">
        <img
          :src="imageUrl"
          :alt="image.file_name"
          class="detail-image"
        />
      </div>

      <!-- 信息网格 -->
      <div class="info-grid">
        <div class="info-item">
          <div class="info-label">文件名</div>
          <div class="info-value">{{ image.file_name }}</div>
        </div>
        <div class="info-item">
          <div class="info-label">分类</div>
          <div class="info-value">
            {{ categoryLabel }}
            <span v-if="image.sub_category"> / {{ image.sub_category }}</span>
          </div>
        </div>
        <div class="info-item">
          <div class="info-label">文件大小</div>
          <div class="info-value">{{ sizeText }}</div>
        </div>
        <div class="info-item">
          <div class="info-label">拍摄时间</div>
          <div class="info-value">{{ timeText }}</div>
        </div>
        <div class="info-item">
          <div class="info-label">上传时间</div>
          <div class="info-value">{{ formatDateTime(image.created_at) || '-' }}</div>
        </div>

        <!-- 关联任务 -->
        <div v-if="image.task_id && image.task_name" class="info-item">
          <div class="info-label">所属任务</div>
          <div class="info-value">
            <router-link
              :to="{ path: '/plan', query: { stage_id: image.stage_id || '', project_id: projectId } }"
              class="related-link"
            >🔨 {{ image.task_name }}</router-link>
          </div>
        </div>

        <!-- 关联阶段 -->
        <div v-if="image.stage_id && image.stage_name" class="info-item">
          <div class="info-label">所属阶段</div>
          <div class="info-value">
            <router-link
              :to="{ path: '/plan', query: { stage_id: image.stage_id, project_id: projectId } }"
              class="related-link"
            >🏗️ {{ image.stage_name }}</router-link>
          </div>
        </div>

        <!-- 关联事件 -->
        <div v-if="image.event_id" class="info-item">
          <div class="info-label">关联事件</div>
          <div class="info-value">
            <router-link
              :to="{ path: '/event', query: { id: projectId, highlight: image.event_id } }"
              class="related-link"
            >📋 {{ image.event_title || '查看关联事件' }}</router-link>
          </div>
        </div>
      </div>

      <!-- 描述 -->
      <div v-if="image.description" class="description-block">
        <strong>描述：</strong>{{ image.description }}
      </div>
    </div>

    <!-- 加载失败 -->
    <div v-else class="dialog-error">
      <p>加载失败</p>
    </div>

    <template #footer>
      <el-button type="danger" :disabled="loading || !image" @click="doDelete">🗑️ 删除</el-button>
      <el-button @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { imageApi } from '@/api/image'
import { GALLERY_CATEGORIES } from '@/utils/constants'
import { formatDate, formatDateTime } from '@/utils/format'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  imageId: { type: String, default: '' },
  projectId: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'deleted'])

const visible = ref(props.modelValue)
const loading = ref(false)
const image = ref(null)

const imageUrl = computed(() => image.value ? imageApi.fileUrl(image.value.id) : '')
const categoryLabel = computed(() => {
  if (!image.value) return ''
  const c = GALLERY_CATEGORIES.find(c => c.key === image.value.category)
  return c ? c.label : image.value.category
})
const sizeText = computed(() => {
  if (!image.value?.file_size) return '-'
  return `${(image.value.file_size / 1024).toFixed(1)} KB`
})
const timeText = computed(() => {
  if (!image.value) return '-'
  return formatDate(image.value.taken_time) || formatDate(image.value.created_at) || '-'
})

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.imageId) {
    loadImage()
  }
})

watch(visible, (val) => emit('update:modelValue', val))

async function loadImage() {
  loading.value = true
  image.value = null
  try {
    image.value = await imageApi.get(props.imageId)
  } catch {
    image.value = null
  } finally {
    loading.value = false
  }
}

async function doDelete() {
  try {
    await ElMessageBox.confirm(
      '确定删除这张图片吗？删除后不可恢复。',
      '确认删除',
      { type: 'warning', confirmButtonText: '确定', cancelButtonText: '取消' },
    )
    await imageApi.delete(image.value.id)
    ElMessage.success('图片已删除')
    visible.value = false
    emit('deleted')
  } catch {
    // 用户取消
  }
}

function onClose() {
  emit('update:modelValue', false)
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.dialog-loading { padding: $spacing-6 $spacing-4; }

.detail-body {
  display: flex;
  flex-direction: column;
  gap: $spacing-3;
}

.image-wrap {
  text-align: center;

  .detail-image {
    max-width: 100%;
    max-height: 400px;
    border-radius: $radius-sm;
  }
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: $spacing-2;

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
  }
}

.related-link {
  color: $color-primary;
  text-decoration: underline;
}

.description-block {
  padding: $spacing-2;
  background: $color-bg-secondary;
  border-radius: $radius-sm;
  font-size: $font-size-sm;
}

.dialog-error {
  text-align: center;
  color: $color-text-secondary;
  padding: $spacing-6;
}

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
