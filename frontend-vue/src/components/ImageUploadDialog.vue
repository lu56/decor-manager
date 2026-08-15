<template>
  <el-dialog
    v-model="visible"
    title="📤 上传图片"
    width="600px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
      <el-form-item label="选择图片" prop="file">
        <input
          ref="fileInputRef"
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif,image/bmp,image/heic"
          class="file-input"
          @change="onFileChange"
        />
        <p class="file-hint">支持 JPG/PNG/WebP/GIF/BMP/HEIC，最大 20MB</p>
        <p v-if="form.file" class="file-name">📎 {{ form.file.name }} ({{ fileSizeText }})</p>
      </el-form-item>

      <el-form-item label="分类" prop="category">
        <el-select v-model="form.category" style="width: 100%">
          <el-option
            v-for="c in GALLERY_CATEGORIES"
            :key="c.key"
            :label="`${c.icon} ${c.label}`"
            :value="c.key"
          />
        </el-select>
      </el-form-item>

      <el-form-item label="子分类">
        <el-input v-model="form.sub_category" placeholder="如：开槽、布线、水管" />
      </el-form-item>

      <el-form-item label="关联阶段">
        <el-select
          v-model="form.stage_id"
          clearable
          placeholder="选择装修阶段"
          style="width: 100%"
          @change="onStageChange"
        >
          <el-option
            v-for="s in projectStages"
            :key="s.id"
            :label="s.name"
            :value="s.id"
          />
        </el-select>
      </el-form-item>

      <el-form-item v-if="form.stage_id" label="关联任务">
        <el-select
          v-model="form.task_id"
          clearable
          placeholder="选择任务（可选）"
          style="width: 100%"
        >
          <el-option
            v-for="t in stageTasks"
            :key="t.id"
            :label="t.name"
            :value="t.id"
          />
        </el-select>
      </el-form-item>

      <el-form-item label="关联事件">
        <div class="event-row">
          <el-select
            v-model="form.event_id"
            clearable
            placeholder="不关联事件"
            style="flex: 1"
          >
            <el-option
              v-for="ev in projectEvents"
              :key="ev.id"
              :label="`${ev.event_time ? formatDate(ev.event_time) : ''} | ${ev.title}`"
              :value="ev.id"
            />
          </el-select>
          <el-button size="small" @click="toggleNewEventForm">➕ 新建</el-button>
        </div>

        <!-- 新建事件子表单 -->
        <div v-if="showNewEventForm" class="new-event-form">
          <div class="new-event-row">
            <el-input v-model="newEventTitle" placeholder="事件标题" style="flex: 1" />
            <el-select v-model="newEventType" style="flex: 1">
              <el-option
                v-for="t in EVENT_TYPES"
                :key="t.key"
                :label="`${t.icon} ${t.label}`"
                :value="t.key"
              />
            </el-select>
          </div>
          <el-button type="primary" size="small" @click="createEventForUpload">创建事件</el-button>
        </div>
      </el-form-item>

      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="图片说明" />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="uploading" @click="doUpload">上传</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import { eventApi } from '@/api/event'
import { imageApi } from '@/api/image'
import { projectApi } from '@/api/project'
import { taskApi } from '@/api/task'
import { GALLERY_CATEGORIES, EVENT_TYPES } from '@/utils/constants'
import { formatDate } from '@/utils/format'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  projectId: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'uploaded'])

const visible = ref(props.modelValue)
const uploading = ref(false)
const formRef = ref(null)
const fileInputRef = ref(null)
const projectEvents = ref([])
const showNewEventForm = ref(false)
const newEventTitle = ref('')
const newEventType = ref('施工记录')

const auth = useAuthStore()

const projectStages = ref([])
const stageTasks = ref([])

const form = ref({
  file: null,
  category: '准备',
  sub_category: '',
  stage_id: '',
  task_id: '',
  event_id: '',
  description: '',
})

const rules = {
  category: [{ required: true, message: '请选择分类', trigger: 'change' }],
}

const fileSizeText = computed(() => {
  if (!form.value.file) return ''
  const kb = form.value.file.size / 1024
  if (kb > 1024) return (kb / 1024).toFixed(1) + ' MB'
  return kb.toFixed(1) + ' KB'
})

watch(() => props.modelValue, async (val) => {
  visible.value = val
  if (val) {
    await loadEvents()
    await loadStages()
    // Reset form
    form.value = {
      file: null,
      category: '准备',
      sub_category: '',
      stage_id: '',
      task_id: '',
      event_id: '',
      description: '',
    }
    stageTasks.value = []
    showNewEventForm.value = false
    newEventTitle.value = ''
    newEventType.value = '施工记录'
    if (fileInputRef.value) fileInputRef.value.value = ''
  }
})

watch(visible, (val) => emit('update:modelValue', val))

async function loadEvents() {
  try {
    const data = await eventApi.list(props.projectId, { page: 1, page_size: 100 })
    projectEvents.value = data?.list || []
  } catch {
    projectEvents.value = []
  }
}

async function loadStages() {
  try {
    const data = await projectApi.getStages(props.projectId)
    projectStages.value = data?.list || []
  } catch {
    projectStages.value = []
  }
}

async function onStageChange() {
  form.value.task_id = ''
  stageTasks.value = []
  if (!form.value.stage_id) return
  try {
    const data = await taskApi.getTasks(form.value.stage_id)
    stageTasks.value = data?.list || []
  } catch {
    stageTasks.value = []
  }
}

function onFileChange(e) {
  const file = e.target.files[0]
  if (!file) {
    form.value.file = null
    return
  }

  // File size check (20MB)
  const MAX_SIZE = 20 * 1024 * 1024
  if (file.size > MAX_SIZE) {
    ElMessage.error(`文件大小不能超过 20MB，当前 ${(file.size / 1024 / 1024).toFixed(1)}MB`)
    form.value.file = null
    if (fileInputRef.value) fileInputRef.value.value = ''
    return
  }

  // File type check
  const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'image/bmp', 'image/heic']
  if (!ALLOWED_TYPES.includes(file.type)) {
    ElMessage.error('仅支持 JPG/PNG/WebP/GIF/BMP/HEIC 格式')
    form.value.file = null
    if (fileInputRef.value) fileInputRef.value.value = ''
    return
  }

  form.value.file = file
}

function toggleNewEventForm() {
  showNewEventForm.value = !showNewEventForm.value
}

async function createEventForUpload() {
  if (!newEventTitle.value.trim()) {
    ElMessage.error('请输入事件标题')
    return
  }
  try {
    const result = await eventApi.create(props.projectId, {
      title: newEventTitle.value.trim(),
      event_type: newEventType.value,
    })
    ElMessage.success('事件创建成功')
    // Add to list and select
    projectEvents.value.unshift(result)
    form.value.event_id = result.id
    newEventTitle.value = ''
    showNewEventForm.value = false
  } catch {
    // request.js handled
  }
}

async function doUpload() {
  if (!form.value.file) {
    ElMessage.error('请选择图片文件')
    return
  }

  uploading.value = true

  const formData = new FormData()
  formData.append('file', form.value.file)
  formData.append('category', form.value.category)
  if (form.value.sub_category) formData.append('sub_category', form.value.sub_category)
  if (form.value.description) formData.append('description', form.value.description)
  if (form.value.stage_id) formData.append('stage_id', form.value.stage_id)
  if (form.value.task_id) formData.append('task_id', form.value.task_id)
  if (form.value.event_id) formData.append('event_id', form.value.event_id)

  try {
    await axios.post(imageApi.uploadUrl(props.projectId), formData, {
      headers: {
        'X-API-Key': auth.apiKey,
      },
    }).then((resp) => {
      const { code, msg } = resp.data
      if (code !== 0) {
        ElMessage.error(msg || '上传失败')
        return
      }
      ElMessage.success('图片上传成功')
      visible.value = false
      emit('uploaded')
    })
  } catch {
    ElMessage.error('上传失败：网络错误')
  } finally {
    uploading.value = false
  }
}

function onClose() {
  emit('update:modelValue', false)
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.file-input {
  width: 100%;
  padding: 4px 0;
  border: none;
}

.file-hint {
  font-size: $font-size-sm;
  color: $color-text-secondary;
  margin-top: $spacing-1;
  margin-bottom: 0;
}

.file-name {
  font-size: $font-size-sm;
  color: $color-primary;
  margin-top: $spacing-1;
  margin-bottom: 0;
}

.event-row {
  display: flex;
  gap: $spacing-2;
  align-items: center;
  width: 100%;
}

.new-event-form {
  margin-top: $spacing-2;
  width: 100%;

  .new-event-row {
    display: flex;
    gap: $spacing-2;
    margin-bottom: $spacing-2;
  }
}

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
  .new-event-row { flex-direction: column; }
}
</style>
