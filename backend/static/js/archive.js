/**
 * archive.js - 装修档案首页 (D8.1 + D8.5.3 融合 + D8.7 双色趋势图)
 * 对应页面：pages/archive.html
 * 职责：选择项目 → 展示档案统计（图片/事件/材料/费用）→ 入口跳转
 */

let _projectId = null;

const CATEGORIES = [
    { key: '准备', label: '准备阶段', icon: '📋' },
    { key: '拆改', label: '拆改阶段', icon: '🔨' },
    { key: '水电', label: '水电阶段', icon: '⚡' },
    { key: '泥木', label: '泥木阶段', icon: '🧱' },
    { key: '油工', label: '油工阶段', icon: '🎨' },
    { key: '安装', label: '安装阶段', icon: '🔧' },
    { key: '验收', label: '验收阶段', icon: '✅' },
];

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    _projectId = getQueryParam('id');
    if (!_projectId) {
        // 没有项目 ID，显示项目选择
        await renderProjectSelector();
    } else {
        await renderArchive();
    }
});

// ============ 项目选择（未带 id 参数时） ============

async function renderProjectSelector() {
    const app = document.getElementById('app');
    showLoading();

    const data = await API.getProjects();
    hideLoading();

    if (!data) {
        app.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><p>加载失败</p></div>';
        return;
    }

    const projects = data.list || [];
    if (projects.length === 0) {
        app.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">📁</div>
                <p>暂无项目，请先创建项目</p>
                <a href="/pages/project.html" class="btn btn-primary">新建项目</a>
            </div>
        `;
        return;
    }

    app.innerHTML = `
        <div class="card">
            <div class="card-header"><h2>选择项目查看装修档案</h2></div>
            <table>
                <thead>
                    <tr><th>项目名称</th><th>装修类型</th><th>状态</th><th>创建时间</th><th>操作</th></tr>
                </thead>
                <tbody>
                    ${projects.map(p => `
                        <tr>
                            <td>${escapeHtml(p.name)}</td>
                            <td>${renoTypeText(p.renovation_type)}</td>
                            <td>${statusBadge(p.status)}</td>
                            <td>${formatDate(p.created_at)}</td>
                            <td><a href="/pages/archive.html?id=${p.id}" class="btn btn-outline btn-sm">查看档案</a></td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

// ============ 档案首页 ============

async function renderArchive() {
    const app = document.getElementById('app');
    showLoading();

    // 并行获取项目信息和各档案统计
    const [project, imgStats, imgList, evStats, evList, matStats, expStats] = await Promise.all([
        API.getProject(_projectId),
        API.getImageStats(_projectId),
        API.getImages(_projectId, { page_size: 1 }),
        API.getEventStats(_projectId),
        API.getEvents(_projectId, {}),
        API.getMaterialStats(_projectId),
        API.getExpenseStats(_projectId),
    ]);

    hideLoading();

    if (!project) {
        app.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><p>项目不存在或加载失败</p><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }

    // === 图片统计 ===
    const stats = imgStats || {};
    const totalImages = stats.total || 0;
    const byCategory = stats.by_category || {};
    const latestImage = imgList && imgList.list && imgList.list.length > 0 ? imgList.list[0] : null;

    // === 事件统计 ===
    const totalEvents = evStats ? evStats.total || 0 : 0;
    const eventsList = evList ? evList.list || [] : [];
    const autoCount = eventsList.filter(e => e.source && e.source.startsWith('auto_')).length;
    const manualCount = eventsList.filter(e => e.source === 'manual').length;
    const latestEvent = eventsList.length > 0 ? eventsList[0] : null;
    const eventByMonth = evStats ? evStats.by_month || {} : {};

    // D8.7: 按 source 分组的月度统计（auto vs manual）
    const autoByMonth = {};
    const manualByMonth = {};
    eventsList.forEach(e => {
        const m = (e.created_at || e.event_time || '').slice(0, 7);
        if (!m) return;
        if (e.source && e.source.startsWith('auto_')) {
            autoByMonth[m] = (autoByMonth[m] || 0) + 1;
        } else {
            manualByMonth[m] = (manualByMonth[m] || 0) + 1;
        }
    });

    // === 材料统计 ===
    const totalMaterials = matStats ? matStats.total || 0 : 0;
    const materialCategories = matStats && matStats.by_category ? matStats.by_category.length : 0;

    // === 费用统计 ===
    const totalExpenses = expStats ? expStats.total || 0 : 0;
    const expenseAmount = expStats ? expStats.total_amount || 0 : 0;

    app.innerHTML = `
        ${renderBreadcrumb([
            { label: '首页', href: '/pages/index.html' },
            { label: escapeHtml(project.name), href: `/pages/project_detail.html?id=${_projectId}` },
            { label: '装修档案' },
        ])}

        <div class="card">
            <div class="card-header">
                <h2>📁 ${escapeHtml(project.name)} — 装修档案</h2>
                <a href="/pages/gallery.html?id=${_projectId}" class="btn btn-primary">🖼️ 进入图片浏览</a>
            </div>
        </div>

        <div class="card">
            <div class="card-header"><h2>📊 档案统计</h2></div>
            <div class="stat-grid">
                <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/gallery.html?id=${_projectId}'">
                    <div class="stat-label">图片总数</div>
                    <div class="stat-value">${totalImages}</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:4px">
                        ${latestImage ? '最近上传: ' + formatDate(latestImage.created_at) : '暂无图片'}
                    </div>
                </div>
                <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/event.html?id=${_projectId}'">
                    <div class="stat-label">事件总数</div>
                    <div class="stat-value">${totalEvents}</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:4px">
                        自动事件: ${autoCount}${latestEvent ? ' | 最近: ' + formatDate(latestEvent.created_at) : ''}
                    </div>
                </div>
                <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/material.html?id=${_projectId}'">
                    <div class="stat-label">材料记录</div>
                    <div class="stat-value">${totalMaterials}</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:4px">
                        ${materialCategories} 个分类
                    </div>
                </div>
                <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/expense.html?id=${_projectId}'">
                    <div class="stat-label">费用记录</div>
                    <div class="stat-value" style="color:var(--color-primary)">¥${Number(expenseAmount).toLocaleString()}</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:4px">
                        共 ${totalExpenses} 条记录
                    </div>
                </div>
            </div>
        </div>

        <div class="card">
            <div class="card-header"><h2>📈 事件趋势（自动 vs 手动）</h2></div>
            ${renderEventTrendDual(autoByMonth, manualByMonth)}
        </div>

        <div class="card">
            <div class="card-header"><h2>📂 分类分布</h2></div>
            ${totalImages === 0 ? `
                <div class="empty-state">
                    <div class="empty-icon">📷</div>
                    <p>暂无图片，去上传第一张装修照片吧</p>
                    <a href="/pages/gallery.html?id=${_projectId}" class="btn btn-primary">进入图片浏览</a>
                </div>
            ` : `
                <div class="category-list">
                    ${CATEGORIES.map(cat => {
                        const count = byCategory[cat.key] || 0;
                        return `
                            <div class="category-row ${count > 0 ? 'has-data' : ''}"
                                 onclick="window.location.href='/pages/gallery.html?id=${_projectId}'"
                                 style="cursor:pointer">
                                <span class="category-icon">${cat.icon}</span>
                                <span class="category-name">${cat.label}</span>
                                <span class="badge ${count > 0 ? 'badge-primary' : 'badge-secondary'}">${count}</span>
                                <span class="category-bar-wrap">
                                    <span class="category-bar" style="width:${totalImages > 0 ? (count / totalImages * 100) : 0}%"></span>
                                </span>
                            </div>
                        `;
                    }).join('')}
                </div>
            `}
        </div>
    `;
}

// ============ 事件趋势双色柱状图（auto vs manual，D8.7） ============

function renderEventTrendDual(autoByMonth, manualByMonth) {
    const allMonths = new Set([...Object.keys(autoByMonth), ...Object.keys(manualByMonth)]);
    const months = [...allMonths].sort();
    if (months.length === 0) {
        return `
            <div class="card-body">
                <div class="empty-state" style="padding:16px 0">
                    <p style="color:var(--color-text-secondary)">暂无事件数据</p>
                </div>
            </div>
        `;
    }

    const maxCount = Math.max(
        ...months.map(m => (autoByMonth[m] || 0) + (manualByMonth[m] || 0)),
        1
    );

    const bars = months.map(m => {
        const a = autoByMonth[m] || 0;
        const mnl = manualByMonth[m] || 0;
        const total = a + mnl;
        const aPct = Math.round(a / maxCount * 100);
        const mPct = Math.round(mnl / maxCount * 100);
        const label = m.slice(5);
        return `
            <div style="display:flex;flex-direction:column;align-items:center;flex:1;min-width:36px">
                <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">${total}</div>
                <div style="display:flex;flex-direction:column;gap:2px;width:24px;height:80px;justify-content:flex-end">
                    <div style="width:100%;height:${aPct * 0.8}%;background:var(--color-primary);border-radius:4px 4px 0 0;min-height:${a > 0 ? '4px' : '0'}" title="自动 ${a}"></div>
                    <div style="width:100%;height:${mPct * 0.8}%;background:var(--color-warning);border-radius:0 0 4px 4px;min-height:${mnl > 0 ? '4px' : '0'}" title="手动 ${mnl}"></div>
                </div>
                <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">${label}</div>
            </div>
        `;
    }).join('');

    return `
        <div class="card-body">
            <div style="display:flex;gap:16px;justify-content:center;margin-bottom:var(--spacing-2)">
                <span style="display:flex;align-items:center;gap:4px;font-size:var(--font-size-xs);color:var(--color-text-secondary)">
                    <span style="width:12px;height:12px;background:var(--color-primary);border-radius:2px;display:inline-block"></span> 自动事件
                </span>
                <span style="display:flex;align-items:center;gap:4px;font-size:var(--font-size-xs);color:var(--color-text-secondary)">
                    <span style="width:12px;height:12px;background:var(--color-warning);border-radius:2px;display:inline-block"></span> 手动事件
                </span>
            </div>
            <div style="display:flex;align-items:flex-end;justify-content:center;gap:8px;padding:8px 0">
                ${bars}
            </div>
        </div>
    `;
}
