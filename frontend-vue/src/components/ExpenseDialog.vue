<template>
  <el-dialog
    v-model="visible"
    :title="isEdit ? '✏️ 编辑费用' : '➕ 新增费用'"
    width="650px"
    :close-on-click-modal="true"
    @close="onClose"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
      <div class="form-grid">
        <el-form-item label="费用名称" prop="name">
          <el-input v-model="form.name" placeholder="如：瓷砖采购费" maxlength="200" />
        </el-form-item>
        <el-form-item label="分类" prop="category">
          <el-select v-model="form.category" style="width: 100%">
            <el-option
              v-for="c in EXPENSE_CATEGORIES"
              :key="c.key"
              :label="`${c.icon} ${c.key}`"
              :value="c.key"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="预算金额（元）" prop="budget_amount">
          <el-input-number
            v-model="form.budget_amount"
            :step="0.01"
            :min="0"
            :max="99999999"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-select v-model="form.status" style="width: 100%">
            <el-option
              v-for="s in EXPENSE_STATUSES"
              :key="s.key"
              :label="`${s.icon} ${s.key}`"
              :value="s.key"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="付款对象">
          <el-input v-model="form.payee" placeholder="如：马可波罗瓷砖店" />
        </el-form-item>
      </div>

      <!-- 编辑模式：已付/实际支出只读展示 -->
      <div v-if="isEdit" class="paid-info">
        <div class="paid-info-item">
          <span class="paid-label">已付款</span>
          <span class="paid-value" style="color: #10b981">{{ formatMoney(form.paid_amount) }}</span>
        </div>
        <div class="paid-info-item">
          <span class="paid-label">已退款</span>
          <span class="paid-value" style="color: #ef4444">{{ formatMoney(form.refund_amount) }}</span>
        </div>
        <div class="paid-info-item">
          <span class="paid-label">实际支出</span>
          <span class="paid-value" style="color: #2f6fed; font-weight: 700">{{ formatMoney(form.actual_amount) }}</span>
        </div>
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

      <el-form-item label="关联材料">
        <el-select v-model="form.material_id" clearable placeholder="不关联材料" style="width: 100%">
          <el-option
            v-for="m in projectMaterials"
            :key="m.id"
            :label="`${m.category} - ${m.name}`"
            :value="m.id"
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
import { expenseApi } from '@/api/expense'
import { eventApi } from '@/api/event'
import { materialApi } from '@/api/material'
import { EXPENSE_CATEGORIES, EXPENSE_STATUSES } from '@/utils/constants'
import { formatMoney, safeNumber } from '@/utils/format'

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
const projectMaterials = ref([])

const form = ref({
  name: '',
  category: '材料费',
  budget_amount: null,
  status: '预算中',
  payee: '',
  paid_amount: 0,
  refund_amount: 0,
  actual_amount: 0,
  event_id: '',
  material_id: '',
  remark: '',
})

const rules = {
  name: [{ required: true, message: '请输入费用名称', trigger: 'blur' }],
  category: [{ required: true, message: '请选择分类', trigger: 'change' }],
  budget_amount: [{ required: true, message: '请输入预算金额', trigger: 'blur' }],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }],
}

watch(() => props.modelValue, async (val) => {
  visible.value = val
  if (val) {
    // 加载关联事件和材料
    await loadRelations()
    if (props.editId) {
      isEdit.value = true
      await loadExpense()
    } else {
      isEdit.value = false
      form.value = {
        name: '', category: '材料费', budget_amount: null, status: '预算中',
        payee: '', paid_amount: 0, refund_amount: 0, actual_amount: 0,
        event_id: '', material_id: '', remark: '',
      }
    }
  }
})

watch(visible, (val) => emit('update:modelValue', val))

async function loadRelations() {
  try {
    const [evtData, matData] = await Promise.all([
      eventApi.list(props.projectId, {}),
      materialApi.list(props.projectId, {}),
    ])
    projectEvents.value = evtData?.list || []
    projectMaterials.value = matData?.list || []
  } catch {
    projectEvents.value = []
    projectMaterials.value = []
  }
}

async function loadExpense() {
  try {
    const e = await expenseApi.get(props.editId)
    if (e) {
      form.value = {
        name: e.name || '',
        category: e.category || '材料费',
        budget_amount: e.budget_amount != null ? Number(e.budget_amount) : (e.amount != null ? Number(e.amount) : null),
        status: e.status || '预算中',
        payee: e.payee || '',
        paid_amount: safeNumber(e.paid_amount),
        refund_amount: safeNumber(e.refund_amount),
        actual_amount: safeNumber(e.actual_amount),
        event_id: e.event_id || '',
        material_id: e.material_id || '',
        remark: e.remark || '',
      }
    }
  } catch {
    ElMessage.error('加载费用失败')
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
      budget_amount: form.value.budget_amount,
      status: form.value.status,
      payee: form.value.payee || undefined,
      event_id: form.value.event_id || undefined,
      material_id: form.value.material_id || undefined,
      remark: form.value.remark || undefined,
    }
    try {
      if (isEdit.value) {
        await expenseApi.update(props.editId, payload)
        ElMessage.success('费用已更新')
      } else {
        await expenseApi.create(props.projectId, payload)
        ElMessage.success('费用创建成功')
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

.paid-info {
  display: flex;
  gap: $spacing-3;
  padding: $spacing-2 $spacing-3;
  background: $color-bg-secondary;
  border-radius: $radius-sm;
  margin-bottom: $spacing-3;

  .paid-info-item {
    flex: 1;

    .paid-label {
      display: block;
      font-size: $font-size-xs;
      color: $color-text-secondary;
      margin-bottom: 2px;
    }
    .paid-value {
      font-size: $font-size;
      font-weight: 600;
    }
  }

  @include respond-to(mobile) {
    flex-direction: column;
    gap: $spacing-1;
  }
}

@media (max-width: 480px) {
  :deep(.el-dialog) { width: 92% !important; }
}
</style>
