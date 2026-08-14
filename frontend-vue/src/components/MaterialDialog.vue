<template>
  <el-dialog
    v-model="visible"
    :title="isEdit ? '✏️ 编辑材料' : '➕ 新增材料'"
    width="650px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
      <div class="form-grid">
        <el-form-item label="材料名称" prop="name">
          <el-input v-model="form.name" placeholder="如：马可波罗瓷砖" maxlength="200" />
        </el-form-item>
        <el-form-item label="分类" prop="category">
          <el-select v-model="form.category" style="width: 100%">
            <el-option
              v-for="c in MATERIAL_CATEGORIES"
              :key="c.key"
              :label="`${c.icon} ${c.key}`"
              :value="c.key"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="品牌">
          <el-input v-model="form.brand" placeholder="如：马可波罗" />
        </el-form-item>
        <el-form-item label="型号">
          <el-input v-model="form.model" placeholder="如：PG8013" />
        </el-form-item>
        <el-form-item label="规格">
          <el-input v-model="form.specification" placeholder="如：800x800mm" />
        </el-form-item>
        <el-form-item label="供应商">
          <el-input v-model="form.supplier" placeholder="如：京东自营" />
        </el-form-item>
        <el-form-item label="单价（元）">
          <el-input-number
            v-model="form.unit_price"
            :step="0.01"
            :min="0"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="数量">
          <el-input-number
            v-model="form.quantity"
            :step="0.01"
            :min="0"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="单位">
          <el-input v-model="form.unit" placeholder="如：片/米/套/桶/个" />
        </el-form-item>
        <el-form-item label="总价（元）">
          <el-input-number
            v-model="form.total_price"
            :step="0.01"
            :min="0"
            controls-position="right"
            placeholder="留空自动计算"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-select v-model="form.status" style="width: 100%">
            <el-option
              v-for="s in MATERIAL_STATUSES"
              :key="s.key"
              :label="`${s.icon} ${s.key}`"
              :value="s.key"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="购买日期">
          <el-date-picker
            v-model="form.purchase_date"
            type="date"
            placeholder="选择购买日期"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
      </div>

      <el-form-item label="关联事件">
        <el-select v-model="form.event_id" clearable placeholder="不关联事件" style="width: 100%">
          <el-option
            v-for="ev in projectEvents"
            :key="ev.id"
            :label="`${ev.event_type} - ${ev.title}`"
            :value="ev.id"
          />
        </el-select>
      </el-form-item>

      <el-form-item label="备注">
        <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="补充说明" />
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
import { materialApi } from '@/api/material'
import { eventApi } from '@/api/event'
import { MATERIAL_CATEGORIES, MATERIAL_STATUSES } from '@/utils/constants'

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
const projectEvents = ref([])

const form = ref({
  name: '', category: '瓷砖', brand: '', model: '', specification: '',
  supplier: '', unit_price: null, quantity: null, unit: '',
  total_price: null, status: '待购买', purchase_date: '',
  event_id: '', remark: '',
})

const rules = {
  name: [{ required: true, message: '请输入材料名称', trigger: 'blur' }],
  category: [{ required: true, message: '请选择分类', trigger: 'change' }],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }],
}

// watch 单价和数量，自动计算总价
watch(
  () => [form.value.unit_price, form.value.quantity],
  ([up, qty]) => {
    if (up != null && qty != null && !isNaN(up) && !isNaN(qty)) {
      form.value.total_price = Math.round(up * qty * 100) / 100
    }
  },
)

watch(() => props.modelValue, async (val) => {
  visible.value = val
  if (val) {
    await loadEvents()
    if (props.editId) {
      isEdit.value = true
      await loadMaterial()
    } else {
      isEdit.value = false
      const today = new Date().toISOString().substring(0, 10)
      form.value = {
        name: '', category: '瓷砖', brand: '', model: '', specification: '',
        supplier: '', unit_price: null, quantity: null, unit: '',
        total_price: null, status: '待购买', purchase_date: today,
        event_id: '', remark: '',
      }
    }
  }
})

watch(visible, (val) => emit('update:modelValue', val))

async function loadEvents() {
  try {
    const data = await eventApi.list(props.projectId, {})
    projectEvents.value = data?.list || []
  } catch {
    projectEvents.value = []
  }
}

async function loadMaterial() {
  try {
    const m = await materialApi.get(props.editId)
    if (m) {
      form.value = {
        name: m.name || '',
        category: m.category || '瓷砖',
        brand: m.brand || '',
        model: m.model || '',
        specification: m.specification || '',
        supplier: m.supplier || '',
        unit_price: m.unit_price != null ? Number(m.unit_price) : null,
        quantity: m.quantity != null ? Number(m.quantity) : null,
        unit: m.unit || '',
        total_price: m.total_price != null ? Number(m.total_price) : null,
        status: m.status || '待购买',
        purchase_date: m.purchase_date || '',
        event_id: m.event_id || '',
        remark: m.remark || '',
      }
    }
  } catch {
    ElMessage.error('加载材料失败')
  }
}

async function doSave() {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    const payload = {
      name: form.value.name,
      category: form.value.category,
      status: form.value.status,
      brand: form.value.brand || undefined,
      model: form.value.model || undefined,
      specification: form.value.specification || undefined,
      supplier: form.value.supplier || undefined,
      unit: form.value.unit || undefined,
      remark: form.value.remark || undefined,
      event_id: form.value.event_id || undefined,
      purchase_date: form.value.purchase_date || undefined,
    }
    if (form.value.unit_price != null) payload.unit_price = form.value.unit_price
    if (form.value.quantity != null) payload.quantity = form.value.quantity
    if (form.value.total_price != null) payload.total_price = form.value.total_price

    try {
      if (isEdit.value) {
        await materialApi.update(props.editId, payload)
        ElMessage.success('材料已更新')
      } else {
        await materialApi.create(props.projectId, payload)
        ElMessage.success('材料创建成功')
      }
      visible.value = false
      emit('saved')
    } catch {
      // request.js 已处理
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
@use '@/styles/variables' as *;

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0 $spacing-4;

  @media (max-width: 480px) {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
