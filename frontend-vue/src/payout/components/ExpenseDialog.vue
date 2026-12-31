<template>
  <el-dialog v-model="visible" :title="isEdit ? '编辑费用' : '记一笔费用'" width="92%"
             class="po-dialog" :close-on-click-modal="false" @closed="reset">
    <form @submit.prevent="submit">
      <div class="po-grid-2">
        <label class="po-field">
          <span class="po-label">费用名称 *</span>
          <input v-model.trim="form.name" class="po-input" maxlength="100" placeholder="例：张三设计合同 / 瓷砖采购" required>
        </label>
        <label class="po-field">
          <span class="po-label">商家 / 收款方</span>
          <input v-model.trim="form.vendor" class="po-input" maxlength="100" placeholder="选填">
        </label>
      </div>
      <div class="po-grid-2">
        <label class="po-field">
          <span class="po-label">装修阶段</span>
          <select v-model="form.stage_id" class="po-select" @change="form.category_id = ''">
            <option value="">不选</option>
            <option v-for="s in stages" :key="s.id" :value="s.id">{{ s.name }}</option>
          </select>
        </label>
        <label class="po-field">
          <span class="po-label">费用分类</span>
          <select v-model="form.category_id" class="po-select" :disabled="!form.stage_id">
            <option value="">{{ form.stage_id ? '不选' : '先选阶段' }}</option>
            <option v-for="c in curCategories" :key="c.id" :value="c.id">{{ c.name }}</option>
          </select>
        </label>
      </div>
      <div class="po-grid-2">
        <label class="po-field">
          <span class="po-label">合同 / 总需金额 *</span>
          <input v-model.number="form.contract_amount" type="number" min="0" step="0.01"
                 class="po-input" placeholder="0.00" required>
        </label>
        <label class="po-field">
          <span class="po-label">发生日期</span>
          <input v-model="form.expense_date" type="date" class="po-input">
        </label>
      </div>
      <label class="po-field">
        <span class="po-label">备注</span>
        <textarea v-model.trim="form.remark" class="po-textarea" maxlength="500" placeholder="选填" />
      </label>
      <p v-if="hint" class="po-hint">{{ hint }}</p>
    </form>
    <template #footer>
      <button class="po-btn po-btn-ghost" @click="visible = false">取消</button>
      <button class="po-btn po-btn-accent" :disabled="saving || !form.name || !(form.contract_amount >= 0)"
              @click="submit">{{ saving ? '保存中…' : '保存' }}</button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { payoutV2 } from '@/payout/api'
import { todayStr } from '@/payout/format'

const props = defineProps({ stages: { type: Array, default: () => [] } })
const emit = defineEmits(['saved'])

const visible = ref(false)
const saving = ref(false)
const isEdit = ref(false)
const editId = ref('')
const hint = ref('')

const form = ref(blank())

function blank() {
  return { name: '', vendor: '', stage_id: '', category_id: '', contract_amount: '', expense_date: todayStr(), remark: '' }
}

const curCategories = computed(() =>
  (props.stages.find(s => s.id === form.value.stage_id)?.categories) || [])

watch(() => form.value.stage_id, () => { hint.value = '' })

function open(item = null, preset = null) {
  isEdit.value = !!item
  editId.value = item?.id || ''
  if (item) {
    form.value = {
      name: item.name, vendor: item.vendor || '',
      stage_id: item.stage_id || '', category_id: item.category_id || '',
      contract_amount: item.contract_amount, expense_date: item.expense_date || todayStr(),
      remark: item.remark || '',
    }
  } else {
    form.value = { ...blank() }
    // V3.0.1：从环节详情新增时自动填充所属阶段
    if (preset?.stage_id) form.value.stage_id = preset.stage_id
  }
  visible.value = true
}

function reset() { form.value = blank(); hint.value = '' }

async function submit() {
  if (!form.value.name || !(form.value.contract_amount >= 0)) return
  saving.value = true
  hint.value = ''
  try {
    const payload = { ...form.value }
    if (isEdit.value) {
      await payoutV2.updateExpense(editId.value, payload)
      ElMessage.success('费用已更新')
    } else {
      await payoutV2.createExpense(payload)
      ElMessage.success('费用已创建，可继续记付款')
    }
    visible.value = false
    emit('saved')
  } catch (e) {
    hint.value = e?.message || ''
  } finally { saving.value = false }
}

defineExpose({ open })
</script>

<style scoped>
.po-hint { color: var(--po-red); font-size: 12.5px; margin: 4px 0 0; }
</style>
