/** 安全数值：防止 NaN/undefined/null（继承 D10.0 safeNumber） */
export function safeNumber(val, defaultVal = 0) {
  if (val === undefined || val === null || val === '') return defaultVal
  const n = Number(val)
  return isNaN(n) ? defaultVal : n
}

/** 统一金额格式化：¥千分位+2位小数（继承 D10.0 formatMoney） */
export function formatMoney(amount) {
  const n = Number(amount)
  if (isNaN(n)) return '¥0.00'
  return '¥' + n.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

/** 日期格式化 YYYY-MM-DD（继承 V1.0 formatDate） */
export function formatDate(dt) {
  if (!dt) return ''
  const d = new Date(dt)
  if (isNaN(d)) return dt
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0')
}

/** 日期时间格式化 YYYY-MM-DD HH:mm（继承 V1.0 formatDateTime） */
export function formatDateTime(dt) {
  if (!dt) return ''
  const d = new Date(dt)
  if (isNaN(d)) return dt
  return formatDate(dt) + ' ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0')
}

/** HTML 转义（继承 V1.0 escapeHtml） */
export function escapeHtml(str) {
  if (str === undefined || str === null) return ''
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

/** 构建查询字符串（继承 V1.0 buildQuery） */
export function buildQuery(params) {
  if (!params || Object.keys(params).length === 0) return ''
  const usp = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') usp.append(k, v)
  }
  const q = usp.toString()
  return q ? '?' + q : ''
}
