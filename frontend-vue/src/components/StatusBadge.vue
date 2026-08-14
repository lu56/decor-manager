<template>
  <el-tag :type="tagType" size="small" effect="light">{{ tagText }}</el-tag>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: { type: String, default: '' },
  statusMap: { type: Object, required: true },
})

const tagType = computed(() => {
  const info = props.statusMap[props.status]
  return info?.type || 'info'
})

const tagText = computed(() => {
  const info = props.statusMap[props.status]
  return info?.text || props.status || ''
})
</script>
