<template>
  <el-dialog
    v-model="visible"
    :title="isEdit ? '✏️ 编辑事件' : '➕ 新建事件'"
    width="550px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
      <el-form-item label="事件标题" prop="title">
        <el-input v-model="form.title" placeholder="如：水电打压测试" maxlength="200" />
      </el-form-item>
      <el-form-item label="事件类型" prop="event_type">
        <el-select v-model="form.event_type" style="width: 100%">
          <el-option
            v-for="t in EVENT_TYPES"
            :key="t.key"
            :label="`${t.icon} ${t.label}`"
            :value="t.key"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="事件时间">
        <el-date-picker
          v-model="form.event_time"
          type="datetime-local"
          placeholder="选择事件时间"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="描述">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="3"
          placeholder="事件详细说明"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="saving" @click="doSave">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { eventApi } from '@/api/event'
import { EVENT_TYPES } from '@/utils/constants'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  editId: { type: String, default: '' },
  projectId: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const visible = ref(props.modelValue)
const saving = ref(false)
const formRef = ref(null)

const isEdit = ref(false)
const form = ref({
  title: '',
  event_type: '施工记录',
  event_time: '',
  description: '',
})

const rules = {
  title: [{ required: true, message: '请输入事件标题', trigger: 'blur' }],
  event_type: [{ required: true, message: '请选择事件类型', trigger: 'change' }],
}

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    if (props.editId) {
      isEdit.value = true
      loadEvent()
    } else {
      isEdit.value = false
      const today = new Date().toISOString().substring(0, 16)
      form.value = { title: '', event_type: '施工记录', event_time: today, description: '' }
    }
  }
})

watch(visible, (val) => emit('update:modelValue', val))

async function loadEvent() {
  try {
    const ev = await eventApi.get(props.editId)
    if (ev) {
      const timeStr = ev.event_time ? ev.event_time.substring(0, 16) : ''
      form.value = {
        title: ev.title || '',
        event_type: ev.event_type || '施工记录',
        event_time: timeStr,
        description: ev.description || '',
      }
    }
  } catch {
    ElMessage.error('加载事件失败')
  }
}

async function doSave() {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    const payload = {
      title: form.value.title,
      event_type: form.value.event_type,
      event_time: form.value.event_time || undefined,
      description: form.value.description || undefined,
    }
    try {
      if (isEdit.value) {
        await eventApi.update(props.editId, payload)
        ElMessage.success('事件已更新')
      } else {
        await eventApi.create(props.projectId, payload)
        ElMessage.success('事件创建成功')
      }
      visible.value = false
      emit('saved')
    } catch {
      // request.js 已处理错误提示
    } finally {
      saving.value = false
    }
  })
}

function onClose() {
  emit('update:modelValue', false)
}
</script>

<style lang="scss" scoped>
@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
