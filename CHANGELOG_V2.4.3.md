---
AIGC:
  ContentProducer: '001191110102MAD55U9H0F10002'
  ContentPropagator: '001191110102MAD55U9H0F10002'
  Label: '1'
  ProduceID: 'dc9f9690-eb6a-42b5-87b9-78508d344ee3'
  PropagateID: 'dc9f9690-eb6a-42b5-87b9-78508d344ee3'
  ReservedCode1: 'e0c8dbd1-cd60-4421-bc2a-1a021f3f50fd'
  ReservedCode2: 'e0c8dbd1-cd60-4421-bc2a-1a021f3f50fd'
---

# CHANGELOG V2.4.3

> 版本号：V2.4.3 ｜ 状态：稳定使用

## 新增功能

- **首页资金状态卡**：在当前阶段下方展示已支付、待支付、预算执行率，含进度条与超预算风险提示（数据来自项目总预算 + 费用实付缓存）
- **事件费用摘要**：事件时间线中展示关联费用实付金额，无明细时自动回退显示「关联费用合计」
- **装修总结按阶段/按月统计**：在报告页新增「按阶段统计」「按月份统计」区块，含排名、金额与相对最大值进度条

## 修改文件

- `backend/services/project_service.py` — 首页资金状态、按阶段/按月费用统计
- `backend/services/event_service.py` — 事件/时间线增加 expense_total 子查询
- `frontend-vue/src/views/HomeView.vue` — 资金状态卡片
- `frontend-vue/src/views/EventView.vue` — 事件费用摘要 + 回退逻辑
- `frontend-vue/src/views/archive/ReportView.vue` — 按阶段/按月统计区块

## 技术变更

- 金额口径统一：实际支出 = `paid_amount - refund_amount`（缓存字段）
- 复用现有数据结构，零数据库表变更
- 首页资金状态经 `get_expense_stats` 复用，异常兜底不阻断首页
- 新增接口字段均向后兼容，旧客户端不受影响

## 已验证内容

- 三个核心功能 API 全部通过（资金状态 8 字段、事件 expense_total、总结 by_stage/by_month）
- 前端 Vite build 零错误（1766 模块）
- 收尾代码检查：前后端数据契约一致、边界处理完善、无破坏性变更

> AI生成