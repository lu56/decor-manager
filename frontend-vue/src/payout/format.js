/**
 * payout/format.js — 台账展示格式化
 */

export function money(v, { dash0 = false } = {}) {
  const n = Number(v || 0)
  if (dash0 && n === 0) return '—'
  return n.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

export function yuan(v) {
  const n = Number(v || 0)
  if (Math.abs(n) >= 10000) return `${(n / 10000).toFixed(2)} 万`
  return money(n)
}

export function todayStr() {
  return new Date().toISOString().slice(0, 10)
}
