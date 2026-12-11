# CHANGELOG V2.7.0

> 版本号：V2.7.0 ｜ 状态：台账移动端重构 + 支付凭证图片

## 一、UI 重构（移动优先 · 深色金融风）

台账页面从桌面表格布局重构为**手机优先的卡片流**（主要在手机上使用）：

- **布局**：手机满宽单列卡片流；桌面窄栏（640px）居中——记账工具窄栏比宽表格好用
- **配色**：深色系（背景 #0f172a / 卡片 #1e293b / 蓝 #3b82f6 / 绿 #10b981 / 红 #ef4444），手机夜间不刺眼
- **汇总区**：2×2 网格卡（总预算·可改 / 总需 / 已支付·绿高亮 / 预算剩余·超支红）
- **条目卡片**：序号徽标 + 项目名 + 预估标签；付款进度条（绿，超支变红）；已付/总需/剩余三段数字
- **操作**：付款/改/删 直接在卡片头，44px 触控目标、8px 间距、明确按压反馈；展开箭头查看逐笔明细
- **弹窗**：92% 宽自适应手机；`.po-dialog` 类精确限定暗色样式，主系统弹窗零影响
- **图标**：全部改 SVG 线稿（移除 emoji 图标，符合规范）
- 登录页同步深色化，与新风格统一

## 二、支付凭证图片（复用主系统图片能力）

每笔支付可附多张凭证图（收据/转账截图）：

- **数据库**：新表 `decor_payout_images`（record_id 级联删除），迁移脚本 `migrate_v270_payout_images.py`
- **存储**：复用 `DECOR_DATA_ROOT` 目录约定，独立 `payout/{record_id}/` 子目录，不与主系统项目图片混杂
- **接口**（均走台账独立 Cookie 鉴权）：
  - `POST /api/payout/records/{rid}/images` 上传（jpg/png/webp/gif/bmp/heic，≤20MB）
  - `GET /api/payout/images/{iid}/file` 凭证访问（`<img>` 自动带 Cookie）
  - `DELETE /api/payout/images/{iid}` 删除（记录+物理文件）
- **查询**：`list_records` 批量带出 images（单查询避免 N+1）
- **前端**：明细行缩略图（64px，点击放大预览）+「传凭证」按钮（手机直接拍照/相册）

## 修改文件

- 后端新增：`migrate_v270_payout_images.py`；修改：`payout_service.py`（图片+存储）、`payouts.py`（3 图片路由）、`config.py`（v2.7.0）
- 前端重写：`PayoutView.vue`（移动卡片流）；修改：`PayoutLogin.vue`（深色）、`package.json`（2.7.0）

## 已验证

- 后端全文件语法编译通过；前端 Vite build 零错误
- 手机视口（375px）登录页实测：深色卡片居中无溢出、层级清晰
- 图片接口逻辑与主系统 `image_service` 同模式（校验/UUID/存储），鉴权走台账 Cookie

## NAS 更新

```bash
cd /volume1/docker/decor-manager
docker-compose pull && docker-compose up -d
docker exec decor-assistant python migrate_v270_payout_images.py hi_zigong
```

手机浏览器打开 `http://NAS的IP:4000/payout`（建议「添加到主屏幕」当 App 用）。

> AI生成
