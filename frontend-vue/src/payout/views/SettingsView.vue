<template>
  <div class="po-page">
    <h2 class="po-settings-title">台账设置</h2>

    <!-- 预算 -->
    <div class="po-card po-budget">
      <h3 class="po-section-title" style="margin-top:4px">装修总预算</h3>
      <div class="po-budget-row">
        <input v-model.number="budget" type="number" min="0" step="1000" class="po-input po-budget-input">
        <span class="po-unit">元</span>
        <button class="po-btn" :disabled="savingBudget" @click="saveBudget">{{ savingBudget ? '保存中…' : '保存' }}</button>
      </div>
      <p class="po-budget-note">用于首页「预算使用率」的计算口径；金额精确到分。</p>
    </div>

    <!-- 阶段与分类管理 -->
    <div class="po-card">
      <div class="po-mg-head">
        <h3 class="po-section-title" style="margin:4px 0 0">装修阶段与费用分类</h3>
        <button class="po-btn po-btn-sm" @click="stageDlg = true">加阶段</button>
      </div>
      <div v-for="s in stages" :key="s.id" class="po-stage">
        <div class="po-stage-head">
          <span class="po-stage-name">
            {{ s.name }}
            <span v-if="!s.is_active" class="po-pill po-pill-off">已停用</span>
          </span>
          <span class="po-stage-btns">
            <button class="po-linkbtn" @click="stageDlg = true; stageForm = { name: s.name, sort_order: s.sort_order }; editingStage = s">改</button>
            <button class="po-linkbtn" @click="toggleStage(s)">{{ s.is_active ? '停用' : '启用' }}</button>
            <button class="po-linkbtn po-link-red" @click="delStage(s)">删</button>
            <button class="po-linkbtn" @click="openCatAdd(s)">加分类</button>
          </span>
        </div>
        <div class="po-cats">
          <span v-for="c in s.categories" :key="c.id" class="po-cat-chip"
                :class="{ off: !c.is_active }">
            {{ c.name }}
            <button class="po-chip-x" @click="delCat(c, s)" title="删除">×</button>
            <button class="po-chip-o" @click="toggleCat(c)" :title="c.is_active ? '停用' : '启用'">{{ c.is_active ? '◦' : '•' }}</button>
          </span>
          <span v-if="!s.categories.length" class="po-cat-none">暂无分类</span>
        </div>
      </div>
      <p class="po-empty" v-if="!stages.length">还没有阶段数据，请先执行数据库迁移（migrate_v300）</p>
      <p class="po-mg-note">排序值越小越靠前；「◦/•」按钮为停用/启用切换；删除有历史费用的阶段或分类时会被拒绝并提示，此时请改用停用。</p>
    </div>

    <!-- 数据管理 -->
    <div class="po-card">
      <h3 class="po-section-title" style="margin-top:4px">数据管理</h3>
      <div class="po-dm-actions">
        <button class="po-btn po-btn-ghost" @click="exportExcel">导出 Excel（三 Sheet：总表 / 付款明细 / 退款明细）</button>
        <button class="po-btn po-btn-ghost" @click="refreshCache">刷新页面数据</button>
      </div>
      <p class="po-dm-note">升级前的旧台账数据已只读归档在数据库中（decor_payout_items/records 表未删改）；新界面使用的是迁移后的记录。</p>
    </div>

    <!-- 新建/编辑阶段 -->
    <el-dialog v-model="stageDlg" :title="editingStage ? '修改阶段' : '新增装修阶段'" width="90%" class="po-dialog">
      <label class="po-field"><span class="po-label">阶段名称 *</span>
        <input v-model.trim="stageForm.name" class="po-input" maxlength="50" placeholder="例：窗帘及布艺"></label>
      <label class="po-field"><span class="po-label">排序值（越小越靠前，留空自动）</span>
        <input v-model.number="stageForm.sort_order" type="number" min="1" class="po-input"></label>
      <template #footer>
        <button class="po-btn po-btn-ghost" @click="stageDlg = false">取消</button>
        <button class="po-btn" @click="saveStage">保存</button>
      </template>
    </el-dialog>

    <!-- 新建/编辑分类 -->
    <el-dialog v-model="catDlg" :title="`在「${catTarget?.name || ''}」下新增分类`" width="90%" class="po-dialog">
      <label class="po-field"><span class="po-label">分类名称 *</span>
        <input v-model.trim="catForm.name" class="po-input" maxlength="50" placeholder="例：电动窗帘"></label>
      <label class="po-field"><span class="po-label">排序值（留空自动）</span>
        <input v-model.number="catForm.sort_order" type="number" min="1" class="po-input"></label>
      <template #footer>
        <button class="po-btn po-btn-ghost" @click="catDlg = false">取消</button>
        <button class="po-btn" @click="saveCat">保存</button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { payoutV2, usePayoutBudget } from '@/payout/api'

const stages = ref([])
const budget = ref(0)
const savingBudget = ref(false)
const stageDlg = ref(false)
const catDlg = ref(false)
const editingStage = ref(null)
const catTarget = ref(null)
const stageForm = ref({ name: '', sort_order: null })
const catForm = ref({ name: '', sort_order: null })

async function load() {
  stages.value = await payoutV2.stages(true)
  budget.value = Number(await usePayoutBudget.get()) || 0
}

async function saveBudget() {
  if (!(budget.value >= 0)) return
  savingBudget.value = true
  try {
    await usePayoutBudget.set(budget.value)
    ElMessage.success('总预算已保存')
  } catch { /* 已提示 */ } finally { savingBudget.value = false }
}

// ---- 阶段 ----
async function saveStage() {
  if (!stageForm.value.name) { ElMessage.warning('请填名称'); return }
  try {
    if (editingStage.value) {
      await payoutV2.updateStage(editingStage.value.id, stageForm.value)
      ElMessage.success('阶段已更新')
    } else {
      await payoutV2.createStage(stageForm.value)
      ElMessage.success('阶段已新增')
    }
    stageDlg.value = false
    editingStage.value = null
    load()
  } catch { /* 已提示 */ }
}
async function toggleStage(s) {
  await payoutV2.updateStage(s.id, { is_active: !s.is_active })
  load()
}
async function delStage(s) {
  try {
    await ElMessageBox.confirm(`删除阶段「${s.name}」（含其下 ${s.categories.length} 个分类）？`, '确认', { type: 'warning', customClass: 'po-msg-box' })
  } catch { return }
  try { await payoutV2.deleteStage(s.id); ElMessage.success('已删除'); load() } catch { /* 有费用被拒时后端已提示 */ }
}

// ---- 分类 ----
function openCatAdd(s) { catTarget.value = s; catForm.value = { name: '', sort_order: null }; catDlg.value = true }
async function saveCat() {
  if (!catForm.value.name) { ElMessage.warning('请填名称'); return }
  await payoutV2.createCategory({ stage_id: catTarget.value.id, ...catForm.value })
  ElMessage.success('分类已新增')
  catDlg.value = false
  load()
}
async function toggleCat(c) {
  await payoutV2.updateCategory(c.id, { is_active: !c.is_active })
  load()
}
async function delCat(c, s) {
  try {
    await ElMessageBox.confirm(`从「${s.name}」删除分类「${c.name}」？`, '确认', { type: 'warning', customClass: 'po-msg-box' })
  } catch { return }
  try { await payoutV2.deleteCategory(c.id); ElMessage.success('已删除'); load() } catch { /* 有费用被拒时后端已提示 */ }
}

function exportExcel() { location.href = payoutV2.exportUrl() }
async function refreshCache() { await load(); ElMessage.success('已刷新') }

onMounted(load)
</script>

<style scoped>
.po-settings-title { font-size: 18px; font-weight: 800; margin: 12px 0 0; }
.po-card + .po-card { margin-top: 12px; }
.po-budget-row { display: flex; align-items: center; gap: 10px; }
.po-budget-input { max-width: 220px; font-size: 17px; font-weight: 700; }
.po-unit { color: var(--po-text-sub); }
.po-budget-note, .po-dm-note { font-size: 12px; color: var(--po-text-sub); margin: 10px 0 0; }
.po-mg-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px; }
.po-stage { padding: 12px 0 10px; & + & { border-top: 1px dashed var(--po-border); } }
.po-stage-head { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.po-stage-name { font-weight: 700; font-size: 14.5px; display: flex; align-items: center; gap: 8px; }
.po-stage-btns { margin-left: auto; display: flex; gap: 2px; }
.po-linkbtn { border: none; background: none; color: var(--po-main); font-size: 12.5px; cursor: pointer; padding: 3px 8px; border-radius: 999px; &:hover { background: rgba(216,197,172,.3); } }
.po-link-red { color: var(--po-text-sub); &:hover { color: var(--po-red); } }
.po-cats { margin-top: 8px; display: flex; flex-wrap: wrap; gap: 8px; }
.po-cat-chip {
  display: inline-flex; align-items: center; gap: 4px;
  background: rgba(216, 197, 172, .28); border-radius: 999px; padding: 4px 6px 4px 12px; font-size: 12.5px;
  &.off { opacity: .45; text-decoration: line-through; } }
.po-chip-x, .po-chip-o { border: none; background: none; cursor: pointer; font-size: 13px; padding: 0 4px; color: var(--po-text-sub); line-height: 1; }
.po-chip-x:hover { color: var(--po-red); }
.po-chip-o { font-size: 16px; }
.po-cat-none { font-size: 12px; color: var(--po-text-sub); }
.po-mg-note { font-size: 11.5px; color: var(--po-text-sub); margin: 14px 0 0; }
.po-dm-actions { display: flex; gap: 10px; flex-wrap: wrap; }
</style>
