<template>
  <el-dialog
    v-model="visible"
    title="💰 付款流水管理"
    width="720px"
    :close-on-click-modal="false"
    @close="onClose"
  >
    <!-- 费用项目摘要 -->
    <div class="expense-summary">
      <div class="summary-item">
        <span class="summary-label">费用名称</span>
        <span class="summary-value">{{ expenseName || '-' }}</span>
      </div>
      <div class="summary-item">
        <span class="summary-label">预算金额</span>
        <span class="summary-value" style="color: #f59e0b">{{ formatMoney(budgetAmount) }}</span>
      </div>
      <div class="summary-item">
        <span class="summary-label">已付款</span>
        <span class="summary-value" style="color: #10b981">{{ formatMoney(paidAmount) }}</span>
      </div>
      <div class="summary-item">
        <span class="summary-label">已退款</span>
        <span class="summary-value" style="color: #ef4444">{{ formatMoney(refundAmount) }}</span>
      </div>
      <div class="summary-item">
        <span class="summary-label">实际支出</span>
        <span class="summary-value" style="color: #2f6fed; font-weight: 700">{{ formatMoney(actualAmount) }}</span>
      </div>
    </div>

    <!-- 操作栏 -->
    <div class="payment-toolbar">
      <el-button type="primary" size="small" @click="showAdd">➕ 新增付款</el-button>
      <el-button size="small" @click="showAddRefund">↩️ 新增退款</el-button>
    </div>

    <!-- 付款流水列表 -->
    <el-table v-loading="loading" :data="payments" stripe size="small" class="payment-table">
      <el-table-column label="日期" width="120" prop="payment_date" />
      <el-table-column label="阶段" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_refund ? 'danger' : 'primary'" size="small" effect="plain">
            {{ row.is_refund ? '退款' : row.payment_phase }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="金额" width="120">
        <template #default="{ row }">
          <span :style="{ color: row.is_refund ? '#ef4444' : '#10b981', fontWeight: 600 }">
            {{ row.is_refund ? '-' : '+' }}{{ formatMoney(row.amount) }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="支付方式" width="90">
        <template #default="{ row }">{{ row.payment_method || '-' }}</template>
      </el-table-column>
      <el-table-column label="备注" min-width="120">
        <template #default="{ row }">{{ row.remark || '-' }}</template>
      </el-table-column>
      <el-table-column label="记录人" width="90">
        <template #default="{ row }">{{ row.operator_display || row.operator || '-' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="showEdit(row)">✏️</el-button>
          <el-button size="small" type="danger" @click="doDelete(row)">🗑️</el-button>
        </template>
      </el-table-column>
    </el-table>

    <EmptyState
      v-if="!loading && payments.length === 0"
      mode="empty"
      icon="💸"
      title="暂无付款记录"
      description="点击上方按钮添加付款或退款流水"
    />

    <!-- 新增/编辑付款内嵌表单 -->
    <el-dialog
      v-model="formVisible"
      :title="formIsRefund ? '↩️ 新增退款' : (formEditId ? '✏️ 编辑付款' : '➕ 新增付款')"
      width="480px"
      append-to-body
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="金额（元）" prop="amount">
          <el-input-number
            v-model="form.amount"
            :step="0.01"
            :min="0.01"
            :max="99999999"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="付款阶段" prop="payment_phase" v-if="!formIsRefund">
          <el-select v-model="form.payment_phase" style="width: 100%">
            <el-option v-for="p in PAYMENT_PHASES" :key="p" :label="p" :value="p" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期" prop="payment_date">
          <el-date-picker
            v-model="form.payment_date"
            type="date"
            placeholder="选择日期"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="支付方式" v-if="!formIsRefund">
          <el-select v-model="form.payment_method" clearable placeholder="未选择" style="width: 100%">
            <el-option v-for="m in PAYMENT_METHODS" :key="m" :label="m" :value="m" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="补充说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="doSave">保存</el-button>
      </template>
    </el-dialog>

    <template #footer>
      <el-button @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { expenseApi } from '@/api/expense'
import { PAYMENT_PHASES, PAYMENT_METHODS } from '@/utils/constants'
import { formatMoney, safeNumber } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  expenseId: { type: String, default: '' },
  expenseName: { type: String, default: '' },
  budgetAmount: { type: Number, default: 0 },
  paidAmount: { type: Number, default: 0 },
  refundAmount: { type: Number, default: 0 },
})

const emit = defineEmits(['update:modelValue', 'saved'])

const visible = ref(props.modelValue)
const loading = ref(false)
const saving = ref(false)
const payments = ref([])

// 内嵌表单
const formVisible = ref(false)
const formRef = ref(null)
const formEditId = ref('')
const formIsRefund = ref(false)
const form = ref({
  amount: null,
  payment_phase: '定金',
  payment_date: '',
  payment_method: '',
  remark: '',
})

const rules = {
  amount: [{ required: true, message: '请输入金额', trigger: 'blur' }],
  payment_phase: [{ required: true, message: '请选择阶段', trigger: 'change' }],
  payment_date: [{ required: true, message: '请选择日期', trigger: 'change' }],
}

const actualAmount = computed(() => safeNumber(props.paidAmount) - safeNumber(props.refundAmount))

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.expenseId) {
    loadPayments()
  }
})

watch(visible, (val) => emit('update:modelValue', val))

async function loadPayments() {
  loading.value = true
  try {
    const data = await expenseApi.getPayments(props.expenseId)
    payments.value = data?.list || data?.payments || data?.items || []
  } catch {
    payments.value = []
  } finally {
    loading.value = false
  }
}

function showAdd() {
  formEditId.value = ''
  formIsRefund.value = false
  form.value = {
    amount: null,
    payment_phase: '定金',
    payment_date: new Date().toISOString().substring(0, 10),
    payment_method: '',
    remark: '',
  }
  formVisible.value = true
}

function showAddRefund() {
  formEditId.value = ''
  formIsRefund.value = true
  form.value = {
    amount: null,
    payment_phase: '历史付款',
    payment_date: new Date().toISOString().substring(0, 10),
    payment_method: '',
    remark: '',
  }
  formVisible.value = true
}

function showEdit(row) {
  formEditId.value = row.id
  formIsRefund.value = !!row.is_refund
  form.value = {
    amount: Number(row.amount) || null,
    payment_phase: row.payment_phase || '定金',
    payment_date: row.payment_date || '',
    payment_method: row.payment_method || '',
    remark: row.remark || '',
  }
  formVisible.value = true
}

async function doSave() {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    const payload = {
      amount: form.value.amount,
      payment_phase: form.value.payment_phase,
      payment_date: form.value.payment_date,
      payment_method: form.value.payment_method || undefined,
      is_refund: formIsRefund.value,
      remark: form.value.remark || undefined,
    }
    try {
      if (formEditId.value) {
        await expenseApi.updatePayment(props.expenseId, formEditId.value, payload)
        ElMessage.success(formIsRefund.value ? '退款已更新' : '付款已更新')
      } else {
        await expenseApi.createPayment(props.expenseId, payload)
        ElMessage.success(formIsRefund.value ? '退款已添加' : '付款已添加')
      }
      formVisible.value = false
      await loadPayments()
      emit('saved')
    } catch {
      // request.js 已处理
    } finally {
      saving.value = false
    }
  })
}

async function doDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确定删除此${row.is_refund ? '退款' : '付款'}记录吗？`,
      '确认删除',
      { type: 'warning', confirmButtonText: '确定', cancelButtonText: '取消' },
    )
    await expenseApi.deletePayment(props.expenseId, row.id)
    ElMessage.success('已删除')
    await loadPayments()
    emit('saved')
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

.expense-summary {
  display: flex;
  gap: $spacing-3;
  flex-wrap: wrap;
  padding: $spacing-2 $spacing-3;
  background: $color-bg-secondary;
  border-radius: $radius-sm;
  margin-bottom: $spacing-3;

  .summary-item {
    flex: 1;
    min-width: 100px;

    .summary-label {
      display: block;
      font-size: $font-size-xs;
      color: $color-text-secondary;
      margin-bottom: 2px;
    }
    .summary-value {
      font-size: $font-size;
      font-weight: 600;
    }
  }

  @include respond-to(mobile) {
    .summary-item { flex: 1 1 45%; }
  }
}

.payment-toolbar {
  display: flex;
  gap: $spacing-2;
  margin-bottom: $spacing-2;
}

.payment-table {
  margin-bottom: $spacing-2;
}
</style>
