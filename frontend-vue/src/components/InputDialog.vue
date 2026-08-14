<template>
  <el-dialog
    v-model="visible"
    :title="title"
    width="480px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <el-form>
      <el-form-item :label="label">
        <el-input
          v-model="value1"
          type="textarea"
          :placeholder="placeholder"
          :rows="3"
        />
      </el-form-item>
      <el-form-item v-if="label2" :label="label2">
        <el-input v-model="value2" :placeholder="placeholder2 || ''" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="handleCancel">取消</el-button>
      <el-button type="primary" :disabled="!value1.trim()" @click="handleConfirm">
        确认
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  title: { type: String, default: '请输入' },
  label: { type: String, default: '输入内容' },
  placeholder: { type: String, default: '' },
  label2: { type: String, default: '' },
  placeholder2: { type: String, default: '' },
  modelValue: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'confirm', 'cancel'])

const visible = ref(props.modelValue)
const value1 = ref('')
const value2 = ref('')

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    value1.value = ''
    value2.value = ''
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

function handleCancel() {
  visible.value = false
  emit('cancel')
}

function handleConfirm() {
  const val1 = value1.value.trim()
  if (!val1) return
  const result = props.label2
    ? { value: val1, value2: value2.value.trim() }
    : { value: val1 }
  visible.value = false
  emit('confirm', result)
}

function onClose() {
  emit('cancel')
}
</script>

<style lang="scss" scoped>
@media (max-width: 480px) {
  :deep(.el-dialog) {
    width: 92% !important;
  }
}
</style>
