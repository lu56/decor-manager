// ===== 状态映射（继承 V1.0 api.js 状态映射函数） =====

/** 项目状态文本 */
export const PROJECT_STATUS = {
  preparing: { text: '筹备中', type: 'primary' },
  in_progress: { text: '进行中', type: 'warning' },
  completed: { text: '已完成', type: 'success' },
  paused: { text: '已暂停', type: 'info' },
}

/** 任务状态文本 */
export const TASK_STATUS = {
  not_started: { text: '待开始', type: 'info' },
  in_progress: { text: '进行中', type: 'warning' },
  paused: { text: '已暂停', type: 'info' },
  pending_inspection: { text: '待验收', type: 'primary' },
  in_rework: { text: '整改中', type: 'danger' },
  completed: { text: '已完成', type: 'success' },
  skipped: { text: '已跳过', type: 'info' },
}

/** 问题状态文本（修正：与后端实际状态一致） */
export const ISSUE_STATUS = {
  pending: { text: '待处理', type: 'danger' },
  in_rework: { text: '整改中', type: 'warning' },
  pending_review: { text: '待复核', type: 'primary' },
  closed: { text: '已关闭', type: 'success' },
}

/** 问题严重度 */
export const ISSUE_SEVERITY = {
  urgent: { text: '紧急', type: 'danger' },
  severe: { text: '严重', type: 'danger' },
  normal: { text: '普通', type: 'warning' },
  minor: { text: '轻微', type: 'info' },
}

/** 问题类型 */
export const ISSUE_TYPES = {
  inspection: '验收问题',
  construction: '施工问题',
  contract: '合同问题',
  material: '材料问题',
  legacy: '遗留问题',
}

/** 任务状态筛选选项 */
export const TASK_STATUS_FILTERS = [
  { value: '', label: '全部' },
  { value: 'not_started', label: '未开始' },
  { value: 'in_progress', label: '进行中' },
  { value: 'paused', label: '暂停' },
  { value: 'pending_inspection', label: '待验收' },
  { value: 'in_rework', label: '整改中' },
  { value: 'completed', label: '已完成' },
]

/** 问题状态筛选选项 */
export const ISSUE_STATUS_FILTERS = [
  { value: '', label: '全部' },
  { value: 'pending', label: '待处理' },
  { value: 'in_rework', label: '整改中' },
  { value: 'pending_review', label: '待复核' },
  { value: 'closed', label: '已关闭' },
]

/** 装修类型 */
export const RENO_TYPES = {
  full: '全包',
  half: '半包',
  labor_only: '清包',
  self: '自装',
}

// ===== D11.5 档案模块常量（中文 key 与后端存储值一致，T0 审计验证） =====

/** 费用分类（6类，后端 expense_items.category 中文值） */
export const EXPENSE_CATEGORIES = [
  { key: '材料费', icon: '🧱', type: 'primary' },
  { key: '人工费', icon: '👷', type: 'info' },
  { key: '设计费', icon: '📐', type: 'primary' },
  { key: '家具费', icon: '🪑', type: 'warning' },
  { key: '家电费', icon: '🔌', type: 'success' },
  { key: '其他费用', icon: '📌', type: 'info' },
]

/** 费用状态（4类，后端 expense_items.status 中文值） */
export const EXPENSE_STATUSES = [
  { key: '预算中', icon: '📋', type: 'info' },
  { key: '已确认', icon: '📝', type: 'primary' },
  { key: '已完成', icon: '✅', type: 'success' },
  { key: '已取消', icon: '❌', type: 'info' },
]

/** 支付方式（后端 expense_payments.payment_method 中文值） */
export const PAYMENT_METHODS = ['现金', '微信', '支付宝', '银行卡', '其他']

/** 付款阶段（后端 expense_payments.payment_phase 中文值） */
export const PAYMENT_PHASES = ['定金', '进度款', '尾款', '全款', '历史付款']

/** 事件类型（6类，后端 events.event_type 中文值） */
export const EVENT_TYPES = [
  { key: '施工记录', label: '施工记录', icon: '🔨', type: 'primary' },
  { key: '材料购买', label: '材料购买', icon: '🛒', type: 'warning' },
  { key: '材料收货', label: '材料收货', icon: '📦', type: 'info' },
  { key: '验收记录', label: '验收记录', icon: '✅', type: 'success' },
  { key: '问题记录', label: '问题记录', icon: '⚠️', type: 'danger' },
  { key: '费用记录', label: '费用记录', icon: '💰', type: 'info' },
]

/** 事件来源映射（后端 events.source 英文值 → 中文显示） */
export const EVENT_SOURCE_MAP = {
  manual: { text: '手动', type: 'info' },
  auto_checklist: { text: '自动验收', type: 'primary' },
  auto_issue: { text: '自动问题', type: 'warning' },
}

/** 图片分类（7阶段，后端 image_assets.category 中文值） */
export const GALLERY_CATEGORIES = [
  { key: '准备', label: '准备阶段', icon: '📋' },
  { key: '拆改', label: '拆改阶段', icon: '🔨' },
  { key: '水电', label: '水电阶段', icon: '⚡' },
  { key: '泥木', label: '泥木阶段', icon: '🧱' },
  { key: '油工', label: '油工阶段', icon: '🎨' },
  { key: '安装', label: '安装阶段', icon: '🔧' },
  { key: '验收', label: '验收阶段', icon: '✅' },
]

/** 材料分类（8类，后端 material_records.category 中文值） */
export const MATERIAL_CATEGORIES = [
  { key: '瓷砖', icon: '🧱', type: 'primary' },
  { key: '地板', icon: '🟫', type: 'info' },
  { key: '水管', icon: '🔧', type: 'primary' },
  { key: '电线', icon: '⚡', type: 'warning' },
  { key: '五金', icon: '🔩', type: 'info' },
  { key: '灯具', icon: '💡', type: 'success' },
  { key: '家具', icon: '🪑', type: 'primary' },
  { key: '家电', icon: '🔌', type: 'info' },
]

/** 材料状态（4类，后端 material_records.status 中文值） */
export const MATERIAL_STATUSES = [
  { key: '待购买', icon: '📋', type: 'info' },
  { key: '已购买', icon: '✅', type: 'warning' },
  { key: '已收货', icon: '📦', type: 'primary' },
  { key: '已安装', icon: '🔨', type: 'success' },
]

/** 采购状态 */
export const PROCUREMENT_STATUS = {
  planned: { text: '计划中', type: 'info' },
  ordered: { text: '已下单', type: 'warning' },
  delivered: { text: '已到货', type: 'primary' },
  returned: { text: '已退货', type: 'danger' },
}

/** 阶段状态文本 */
export const STAGE_STATUS = {
  pending: { text: '待开始', type: 'info' },
  in_progress: { text: '进行中', type: 'warning' },
  completed: { text: '已完成', type: 'success' },
}

// ===== 工具函数 =====

/** 获取状态信息 */
export function getStatusInfo(statusMap, status) {
  return statusMap[status] || { text: status || '', type: 'info' }
}

/** 装修类型文本 */
export function renoTypeText(type) {
  return RENO_TYPES[type] || type || ''
}
