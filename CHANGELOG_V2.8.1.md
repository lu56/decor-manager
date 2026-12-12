# CHANGELOG V2.8.1

> 版本号：V2.8.1 ｜ 状态：凭证图片 500 修复 + 记录人显示显示名

## 一、凭证图片"加载失败"修复（V2.7.0 遗留 bug）

- **根因**：`routers/payouts.py` 的图片访问路由（`GET /api/payout/images/{id}/file`）用 `os.path.isfile()` 校验文件，但该文件从未 `import os`，运行时抛 `NameError` → HTTP 500 → 前端图片显示"加载失败"。上传/删除走 service 层（有 import）一切正常，仅读取/预览挂，从 V2.7.0 起即存在
- **修复**：补一行 `import os`
- **同源排查**：全后端扫描确认无其他"使用 os 未导入"的文件

## 二、记录人/操作人显示显示名（存 username，显 display_name）

展示口径升级：**库里留痕字段 operator 仍存 username（不可变、口径一致），查询时 LEFT JOIN 用户表翻译出 operator_display，前端有则显显示名、无则回退账号**。

- 台账：支付记录查询 JOIN `decor_payout_users`；Excel 导出"记录人"列同步用显示名
- 主系统：费用列表、费用详情、付款流水三处查询 JOIN `users` 翻译
- 顺手修复：付款流水接口（`get_payments`）此前 SELECT 漏查 operator 列，主系统付款弹窗"记录人"一直显示 `-`，本次补上

## 修改文件

- `backend/routers/payouts.py`（+import os）
- `backend/services/payout_service.py`（list_records 加 operator_display；导出记录人列用显示名）
- `backend/services/expense_service.py`（三处 SQL 加 LEFT JOIN + operator_display；get_payments 补 operator）
- `frontend-vue/src/payout/views/PayoutView.vue`、`src/views/ExpenseView.vue`、`src/components/PaymentDialog.vue`（记录人列显示 operator_display 回退账号）
- 版本号三处升 v2.8.1（config.py / deploy compose / package.json）

## NAS 更新

```bash
cd /volume1/docker/decor-manager
docker-compose pull && docker-compose up -d
```

无数据库迁移。compose 里 APP_VERSION 顺手改 v2.8.1（仅影响顶栏徽标显示）。

## 验证

- 台账：支付明细记录人显示显示名；凭证缩略图正常加载、点击放大正常
- 主系统：费用列表"记录人"、付款弹窗"记录人"显示显示名
- 台账导出 Excel：Sheet2 记录人列为显示名

> AI生成
