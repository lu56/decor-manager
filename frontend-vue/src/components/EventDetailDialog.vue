<template>
  <el-dialog
    v-model="visible"
    :title="`${typeIcon} ${event?.title || '事件详情'}`"
    width="700px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <!-- 加载中 -->
    <div v-if="loading" class="dialog-loading">
      <el-skeleton :rows="5" animated />
    </div>

    <!-- 加载失败 -->
    <div v-else-if="!event" class="dialog-error">
      <el-empty description="加载失败" />
    </div>

    <!-- 事件详情 -->
    <div v-else class="event-detail-body">
      <!-- 基础信息 -->
      <div class="info-grid">
        <div class="info-item">
          <div class="info-label">事件类型</div>
          <div class="info-value">
            <StatusBadge :status="event.event_type" :status-map="eventTypeMap" />
          </div>
        </div>
        <div class="info-item">
          <div class="info-label">事件时间</div>
          <div class="info-value">{{ formatDateTime(event.event_time) }}</div>
        </div>
        <div class="info-item">
          <div class="info-label">来源</div>
          <div class="info-value">
            <StatusBadge :status="event.source || 'manual'" :status-map="EVENT_SOURCE_MAP" />
          </div>
        </div>
        <div class="info-item">
          <div class="info-label">创建时间</div>
          <div class="info-value">{{ formatDateTime(event.created_at) }}</div>
        </div>
      </div>

      <!-- 关联资源统计 -->
      <div class="stat-grid">
        <div
          class="stat-item"
          :class="{ clickable: event.image_count > 0 }"
          @click="event.image_count > 0 && goResource('gallery')"
        >
          <div class="stat-icon">📷</div>
          <div class="stat-num">{{ safeNumber(event.image_count) }}</div>
          <div class="stat-label">关联照片</div>
        </div>
        <div
          class="stat-item"
          :class="{ clickable: event.material_count > 0 }"
          @click="event.material_count > 0 && goResource('material')"
        >
          <div class="stat-icon">🧱</div>
          <div class="stat-num">{{ safeNumber(event.material_count) }}</div>
          <div class="stat-label">关联材料</div>
        </div>
        <div
          class="stat-item"
          :class="{ clickable: event.expense_count > 0 }"
          @click="event.expense_count > 0 && goResource('expense')"
        >
          <div class="stat-icon">💰</div>
          <div class="stat-num">{{ safeNumber(event.expense_count) }}</div>
          <div class="stat-label">关联费用</div>
        </div>
      </div>

      <!-- 描述 -->
      <div v-if="event.description" class="desc-section">
        <div class="section-title">描述</div>
        <p class="desc-text">{{ event.description }}</p>
      </div>

      <!-- 关联照片网格 -->
      <div v-if="images.length > 0" class="images-section">
        <div class="section-title">📷 关联照片</div>
        <div class="image-grid">
          <div v-for="img in images" :key="img.id" class="image-card">
            <div class="image-thumb">
              <img :src="imageApi.fileUrl(img.id)" :alt="img.file_name" loading="lazy" />
            </div>
            <div class="image-meta">
              <span class="image-cat">{{ img.category }}</span>
            </div>
          </div>
        </div>
      </div>
      <div v-else class="empty-images">
        <div class="empty-icon">📷</div>
        <p>暂无关联照片，可在图片浏览页上传时关联此事件</p>
      </div>
    </div>

    <template #footer>
      <template v-if="event">
        <el-button type="danger" @click="doDelete">🗑️ 删除事件</el-button>
        <el-button @click="onEdit">✏️ 编辑</el-button>
      </template>
      <el-button @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { eventApi } from '@/api/event'
import { imageApi } from '@/api/image'
import { EVENT_TYPES, EVENT_SOURCE_MAP } from '@/utils/constants'
import { safeNumber, formatDateTime } from '@/utils/format'
import StatusBadge from '@/components/StatusBadge.vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  eventId: { type: String, default: '' },
  projectId: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'edit', 'deleted'])

const router = useRouter()
const visible = ref(props.modelValue)
const loading = ref(false)
const event = ref(null)

// 事件类型映射为 StatusBadge 需要的 { text, type } 格式
const eventTypeMap = computed(() => {
  const map = {}
  for (const t of EVENT_TYPES) {
    map[t.key] = { text: t.label, type: t.type }
  }
  return map
})

const typeIcon = computed(() => {
  const t = EVENT_TYPES.find(t => t.key === event.value?.event_type)
  return t?.icon || '📌'
})

const images = computed(() => {
  const imgs = event.value?.images
  return Array.isArray(imgs) ? imgs : []
})

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.eventId) {
    loadEvent()
  }
})

watch(visible, (val) => emit('update:modelValue', val))

async function loadEvent() {
  loading.value = true
  event.value = null
  try {
    event.value = await eventApi.get(props.eventId)
  } catch {
    event.value = null
  } finally {
    loading.value = false
  }
}

function goResource(page) {
  visible.value = false
  router.push({ path: `/${page}`, query: { id: props.projectId } })
}

function onEdit() {
  visible.value = false
  emit('edit', props.eventId)
}

async function doDelete() {
  try {
    await ElMessageBox.confirm(
      '确定删除此事件吗？关联的照片不会被删除，只会解除关联。',
      '确认删除',
      { type: 'warning', confirmButtonText: '确定', cancelButtonText: '取消' },
    )
    await eventApi.delete(props.eventId)
    ElMessage.success('事件已删除')
    visible.value = false
    emit('deleted')
  } catch {
    // 用户取消或删除失败
  }
}

function onClose() {
  emit('update:modelValue', false)
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.dialog-loading, .dialog-error {
  padding: $spacing-6 $spacing-4;
  text-align: center;
}

.event-detail-body {
  display: flex;
  flex-direction: column;
  gap: $spacing-4;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: $spacing-3;

  @include respond-to(mobile) {
    grid-template-columns: 1fr;
  }
}

.info-item {
  .info-label { font-size: $font-size-xs; color: $color-text-secondary; }
  .info-value { font-weight: 600; margin-top: 2px; }
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: $spacing-2;
  text-align: center;

  @include respond-to(mini) {
    grid-template-columns: repeat(3, 1fr);
  }
}

.stat-item {
  padding: $spacing-2;
  border-radius: $radius-sm;
  background: $color-bg-secondary;

  &.clickable { cursor: pointer; &:hover { background: $color-primary-light; } }

  .stat-icon { font-size: $font-size-lg; }
  .stat-num { font-weight: 700; font-size: $font-size-sm; }
  .stat-label { font-size: $font-size-xs; color: $color-text-secondary; }
}

.section-title {
  font-size: $font-size-sm;
  font-weight: 600;
  color: $color-text;
}

.desc-text {
  margin-top: $spacing-1;
  font-size: $font-size;
  color: $color-text-secondary;
}

.image-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: $spacing-2;
  margin-top: $spacing-2;
}

.image-card {
  border-radius: $radius-sm;
  overflow: hidden;
  border: 1px solid $color-border;

  .image-thumb {
    width: 100%;
    height: 100px;
    overflow: hidden;

    img { width: 100%; height: 100%; object-fit: cover; }
  }

  .image-meta {
    padding: $spacing-1;
    text-align: center;

    .image-cat { font-size: $font-size-xs; color: $color-text-secondary; }
  }
}

.empty-images {
  text-align: center;
  padding: $spacing-4;
  color: $color-text-secondary;

  .empty-icon { font-size: 32px; margin-bottom: $spacing-2; }
  p { font-size: $font-size-sm; }
}

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
