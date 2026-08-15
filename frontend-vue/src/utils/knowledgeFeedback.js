/**
 * knowledgeFeedback.js — D13.7.3 知识查看反馈机制（纯前端 localStorage）
 *
 * 功能：
 * - markViewed(knId): 标记某条知识已查看（点击进入详情页时调用）
 * - isViewed(knId): 判断某条知识是否已查看
 * - dismissKn(knId): 用户主动忽略某条知识提醒
 * - isDismissed(knId): 判断某条知识是否已忽略
 * - filterUnviewed(alerts): 过滤掉已查看/已忽略的知识，返回剩余列表
 * - clearAll(): 清空所有反馈记录（用于测试/重置）
 *
 * 存储格式：
 * localStorage key = 'decor_kn_feedback'
 * value = { viewed: { knId: timestamp }, dismissed: { knId: timestamp } }
 */

const STORAGE_KEY = 'decor_kn_feedback'

function _load() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return { viewed: {}, dismissed: {} }
    const data = JSON.parse(raw)
    return {
      viewed: data.viewed || {},
      dismissed: data.dismissed || {},
    }
  } catch {
    return { viewed: {}, dismissed: {} }
  }
}

function _save(data) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data))
  } catch {
    // localStorage 满或不可用时静默处理
  }
}

export function markViewed(knId) {
  if (!knId) return
  const data = _load()
  data.viewed[knId] = Date.now()
  _save(data)
}

export function isViewed(knId) {
  if (!knId) return false
  const data = _load()
  return knId in data.viewed
}

export function dismissKn(knId) {
  if (!knId) return
  const data = _load()
  data.dismissed[knId] = Date.now()
  _save(data)
}

export function isDismissed(knId) {
  if (!knId) return false
  const data = _load()
  return knId in data.dismissed
}

/**
 * 过滤掉已查看或已忽略的知识提醒
 * @param {Array} alerts - 知识提醒数组，每项需含 id 字段
 * @returns {Array} 过滤后的数组
 */
export function filterUnviewed(alerts) {
  if (!alerts || !Array.isArray(alerts)) return []
  const data = _load()
  return alerts.filter(a => {
    const id = a.id
    if (!id) return true
    return !(id in data.viewed) && !(id in data.dismissed)
  })
}

/**
 * 清空所有反馈记录
 */
export function clearAll() {
  _save({ viewed: {}, dismissed: {} })
}
