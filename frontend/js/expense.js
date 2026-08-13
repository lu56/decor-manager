/**
 * expense.js - 费用档案管理 (D8.4)
 * 对应页面：pages/expense.html
 * 职责：费用列表/统计/筛选，费用CRUD弹窗，关联事件+材料选择
 */

let _projectId = null;
let _allExpenses = [];
let _filterCategory = null;
let _filterStatus = null;
let _keyword = '';
let _editExpenseId = null;
let _projectEvents = [];
let _projectMaterials = [];

const EXPENSE_CATEGORIES = [
    { key: '材料费', icon: '🧱', color: 'badge-primary' },
    { key: '人工费', icon: '👷', color: 'badge-secondary' },
    { key: '设计费', icon: '📐', color: 'badge-info' },
    { key: '家具费', icon: '🪑', color: 'badge-warning' },
    { key: '家电费', icon: '🔌', color: 'badge-success' },
    { key: '其他费用', icon: '📌', color: 'badge-default' },
];

const EXPENSE_STATUSES = [
    { key: '待支付', color: 'badge-default', icon: '📋' },
    { key: '已支付', color: 'badge-success', icon: '✅' },
];

const PAYMENT_METHODS = [
    '现金', '微信', '支付宝', '银行卡', '其他',
];

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    _projectId = getQueryParam('id');
    if (!_projectId) {
        await renderProjectSelector();
    } else {
        await renderExpensePage();
    }
});

// ============ 项目选择（无 id 参数时） ============

async function renderProjectSelector() {
    const app = document.getElementById('app');
    showLoading();
    const data = await API.getProjects();
    hideLoading();

    if (!data) {
        app.innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">加载失败</div><div class="empty-desc">请刷新重试</div></div>';
        return;
    }

    const projects = data.list || [];
    if (projects.length === 0) {
        app.innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">💰</div><div class="empty-title">还没有装修项目</div><div class="empty-desc">创建你的第一个装修计划</div><a href="/pages/project.html" class="btn btn-primary">创建项目</a></div>';
        return;
    }

    app.innerHTML = `
        <div class="card">
            <div class="card-header"><h2>选择项目查看费用档案</h2></div>
            <table>
                <thead><tr><th>项目名称</th><th>装修类型</th><th>状态</th><th>创建时间</th><th>操作</th></tr></thead>
                <tbody>
                    ${projects.map(p => `
                        <tr>
                            <td>${escapeHtml(p.name)}</td>
                            <td>${renoTypeText(p.renovation_type)}</td>
                            <td>${statusBadge(p.status)}</td>
                            <td>${formatDate(p.created_at)}</td>
                            <td><a href="/pages/expense.html?id=${p.id}" class="btn btn-outline btn-sm">查看费用</a></td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

// ============ 费用档案主页面 ============

async function renderExpensePage() {
    const app = document.getElementById('app');
    showLoading();

    const project = await API.getProject(_projectId);
    if (!project) {
        hideLoading();
        app.innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">项目不存在</div><div class="empty-desc">请确认项目信息后重试</div><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }

    await loadExpenses();
    hideLoading();
    await renderPage(project);
}

async function loadExpenses() {
    const params = {};
    if (_filterCategory) params.category = _filterCategory;
    if (_filterStatus) params.status = _filterStatus;
    if (_keyword) params.keyword = _keyword;
    const data = await API.getExpenses(_projectId, params);
    _allExpenses = data ? (data.list || []) : [];
}

async function loadStats() {
    return await API.getExpenseStats(_projectId);
}

async function loadProjectEvents() {
    const data = await API.getEvents(_projectId, {});
    _projectEvents = data ? (data.list || []) : [];
}

async function loadProjectMaterials() {
    const data = await API.getMaterials(_projectId, {});
    _projectMaterials = data ? (data.list || []) : [];
}

function renderPage(project) {
    const app = document.getElementById('app');

    renderBreadcrumb([
        { label: '首页', href: '/pages/index.html' },
        { label: escapeHtml(project.name), href: `/pages/project_detail.html?id=${_projectId}` },
        { label: '费用档案' },
    ]);

    app.innerHTML = `
        <div id="statsContainer"></div>
        <div class="card">
            <div class="card-header">
                <h2>💰 ${escapeHtml(project.name)} — 费用档案</h2>
                <button class="btn btn-primary" onclick="openCreateModal()">➕ 新增费用</button>
            </div>
            <div class="card-body">
                <div style="display:flex;gap:var(--spacing-3);flex-wrap:wrap;align-items:center;margin-bottom:var(--spacing-3)">
                    <input type="text" id="keywordInput" placeholder="搜索名称/付款对象" value="${escapeHtml(_keyword)}"
                        style="flex:1;min-width:200px" onkeydown="if(event.key==='Enter')applyKeyword()">
                    <button class="btn btn-outline btn-sm" onclick="applyKeyword()">🔍 搜索</button>
                </div>
                <div class="filter-chips" id="categoryChips" style="margin-bottom:var(--spacing-2)">
                    ${renderCategoryChips()}
                </div>
                <div class="filter-chips" id="statusChips" style="margin-bottom:var(--spacing-2)">
                    ${renderStatusChips()}
                </div>
                <p id="expenseCount" style="margin-top:var(--spacing-3);font-size:var(--font-size-sm);color:var(--color-text-secondary)">
                    共 ${_allExpenses.length} 项费用
                </p>
            </div>
        </div>
        <div id="tableContainer">
            ${renderExpenseTable()}
        </div>
        <div id="modalContainer"></div>
    `;

    // 异步加载统计
    loadAndRenderStats();
}

// ============ 统计卡片 ============

async function loadAndRenderStats() {
    const container = document.getElementById('statsContainer');
    if (!container) return;

    const stats = await loadStats();
    if (!stats) {
        container.innerHTML = '';
        return;
    }

    const byStatus = stats.by_status || {};
    const byCategory = stats.by_category || [];

    // D8.13: 费用分析卡片（CSS进度条 + 分类列表）
    const totalAmount = stats.total_amount || 0;
    const maxCatAmount = byCategory.length > 0
        ? Math.max(...byCategory.map(c => c.total_amount || 0)) : 0;
    const topCategory = byCategory.length > 0 ? byCategory[0] : null;

    let analysisHtml = '';
    if (byCategory.length > 0) {
        const catBars = byCategory.map(cat => {
            const catMeta = EXPENSE_CATEGORIES.find(c => c.key === cat.category) || { icon: '📌', color: 'badge-default' };
            const pct = maxCatAmount > 0 ? Math.round(cat.total_amount / maxCatAmount * 100) : 0;
            const amountPct = totalAmount > 0 ? Math.round(cat.total_amount / totalAmount * 100) : 0;
            return `
                <div style="margin-bottom:var(--spacing-2)">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
                        <span style="font-size:var(--font-size-sm);font-weight:600">${catMeta.icon} ${escapeHtml(cat.category)}</span>
                        <span style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">¥${(cat.total_amount || 0).toLocaleString()} (${amountPct}%) · ${cat.count}笔</span>
                    </div>
                    <div style="height:8px;background:var(--color-bg);border-radius:4px;overflow:hidden">
                        <div style="width:${pct}%;height:100%;background:var(--color-primary);border-radius:4px;transition:width .3s"></div>
                    </div>
                </div>
            `;
        }).join('');

        analysisHtml = `
            <div class="card" style="margin-top:var(--spacing-3)">
                <div class="card-header"><h2>📊 费用分析</h2></div>
                <div class="card-body">
                    ${topCategory ? `
                    <div style="display:flex;gap:var(--spacing-3);margin-bottom:var(--spacing-3);padding:var(--spacing-2);background:var(--color-bg);border-radius:var(--radius-md)">
                        <div style="flex:1">
                            <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">最大支出类别</div>
                            <div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-warning)">${escapeHtml(topCategory.category)}</div>
                        </div>
                        <div style="flex:1">
                            <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">金额</div>
                            <div style="font-size:var(--font-size-lg);font-weight:700">¥${(topCategory.total_amount || 0).toLocaleString()}</div>
                        </div>
                        <div style="flex:1">
                            <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">占比</div>
                            <div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-primary)">${totalAmount > 0 ? Math.round(topCategory.total_amount / totalAmount * 100) : 0}%</div>
                        </div>
                    </div>
                    ` : ''}
                    ${catBars}
                </div>
            </div>
        `;
    }

    container.innerHTML = `
        <div class="stat-grid">
            <div class="stat-card">
                <div class="stat-label">费用总数</div>
                <div class="stat-value">${stats.total}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">总金额</div>
                <div class="stat-value" style="color:var(--color-warning)">¥${(stats.total_amount || 0).toLocaleString()}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">已支付</div>
                <div class="stat-value" style="color:var(--color-success)">¥${(stats.paid_amount || 0).toLocaleString()}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">待支付</div>
                <div class="stat-value" style="color:var(--color-text-secondary)">¥${(stats.unpaid_amount || 0).toLocaleString()}</div>
            </div>
        </div>
        ${analysisHtml}
    `;
}

// ============ 筛选 chips ============

function renderCategoryChips() {
    let chips = `<div class="filter-chip ${_filterCategory === null ? 'active' : ''}" onclick="setFilterCategory(null)">全部分类</div>`;
    for (const c of EXPENSE_CATEGORIES) {
        chips += `<div class="filter-chip ${_filterCategory === c.key ? 'active' : ''}" onclick="setFilterCategory('${c.key}')">${c.icon} ${c.key}</div>`;
    }
    return chips;
}

function renderStatusChips() {
    let chips = `<div class="filter-chip ${_filterStatus === null ? 'active' : ''}" onclick="setFilterStatus(null)">全部状态</div>`;
    for (const s of EXPENSE_STATUSES) {
        chips += `<div class="filter-chip ${_filterStatus === s.key ? 'active' : ''}" onclick="setFilterStatus('${s.key}')">${s.icon} ${s.key}</div>`;
    }
    return chips;
}

async function setFilterCategory(cat) {
    _filterCategory = cat;
    showLoading();
    await loadExpenses();
    hideLoading();
    refreshTable();
}

async function setFilterStatus(st) {
    _filterStatus = st;
    showLoading();
    await loadExpenses();
    hideLoading();
    refreshTable();
}

function applyKeyword() {
    const input = document.getElementById('keywordInput');
    _keyword = input ? input.value.trim() : '';
    showLoading();
    loadExpenses().then(() => {
        hideLoading();
        refreshTable();
    });
}

function refreshTable() {
    const chipsEl = document.getElementById('categoryChips');
    if (chipsEl) chipsEl.innerHTML = renderCategoryChips();
    const statusEl = document.getElementById('statusChips');
    if (statusEl) statusEl.innerHTML = renderStatusChips();
    const tableEl = document.getElementById('tableContainer');
    if (tableEl) tableEl.innerHTML = renderExpenseTable();
    const countEl = document.getElementById('expenseCount');
    if (countEl) countEl.textContent = `共 ${_allExpenses.length} 项费用`;
}

// ============ 费用列表表格 ============

function renderExpenseTable() {
    if (_allExpenses.length === 0) {
        return `
            <div class="empty-state-enhanced">
                <div class="empty-icon">💰</div>
                <div class="empty-title">暂无费用记录</div>
                <div class="empty-desc">记录每笔装修支出，掌握资金去向</div>
                <button class="btn btn-primary" onclick="openCreateModal()">+ 录入费用</button>
            </div>
        `;
    }

    return `
        <div class="card">
            <div class="card-body" style="overflow-x:auto">
                <table>
                    <thead>
                        <tr>
                            <th>名称</th>
                            <th>分类</th>
                            <th>金额</th>
                            <th>状态</th>
                            <th>付款日期</th>
                            <th>付款对象</th>
                            <th>支付方式</th>
                            <th>操作</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${_allExpenses.map(e => renderExpenseRow(e)).join('')}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function renderExpenseRow(e) {
    const catInfo = EXPENSE_CATEGORIES.find(c => c.key === e.category) || { icon: '📌', color: 'badge-default' };
    const statusInfo = EXPENSE_STATUSES.find(s => s.key === e.status) || { color: 'badge-default', icon: '📋' };
    const amt = e.amount != null ? `¥${Number(e.amount).toLocaleString()}` : '-';
    const dateStr = e.payment_date ? formatDate(e.payment_date) : '-';
    const linked = (e.event_id ? `<a href="/pages/event.html?id=${_projectId}&highlight=${e.event_id}" style="color:var(--color-primary);text-decoration:underline;font-size:var(--font-size-sm)" title="查看关联事件">🔗事件</a>` : '') + (e.material_id ? ` <a href="/pages/material.html?id=${_projectId}" style="color:var(--color-primary);text-decoration:underline;font-size:var(--font-size-sm)" title="查看关联材料">🧱材料</a>` : '');

    return `
        <tr>
            <td><strong>${escapeHtml(e.name)}</strong>${linked ? ' ' + linked : ''}</td>
            <td><span class="badge ${catInfo.color}">${catInfo.icon} ${escapeHtml(e.category)}</span></td>
            <td style="font-weight:600">${amt}</td>
            <td><span class="badge ${statusInfo.color}">${statusInfo.icon} ${escapeHtml(e.status)}</span></td>
            <td>${dateStr}</td>
            <td style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">${escapeHtml(e.payee) || '-'}</td>
            <td>${escapeHtml(e.payment_method) || '-'}</td>
            <td>
                <button class="btn btn-outline btn-sm" onclick="openEditModal('${e.id}')">✏️</button>
                <button class="btn btn-danger btn-sm" onclick="doDelete('${e.id}')">🗑️</button>
            </td>
        </tr>
    `;
}

// ============ 新增/编辑弹窗 ============

async function openCreateModal() {
    _editExpenseId = null;
    // 加载事件和材料列表供选择
    await loadProjectEvents();
    await loadProjectMaterials();
    const container = document.getElementById('modalContainer');
    const today = new Date().toISOString().substring(0, 10);

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
            <div class="modal" style="max-width:650px">
                <div class="modal-header">
                    <h3>➕ 新增费用</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                    ${renderExpenseForm({ status: '待支付', payment_date: today })}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="closeModal()">取消</button>
                    <button class="btn btn-primary" id="saveBtn" onclick="doSave()">保存</button>
                </div>
            </div>
        </div>
    `;
}

async function openEditModal(expenseId) {
    _editExpenseId = expenseId;
    await loadProjectEvents();
    await loadProjectMaterials();

    const e = await API.getExpense(expenseId);
    if (!e) return;

    const container = document.getElementById('modalContainer');
    const dateStr = e.payment_date ? e.payment_date.substring(0, 10) : '';

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
            <div class="modal" style="max-width:650px">
                <div class="modal-header">
                    <h3>✏️ 编辑费用</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                    ${renderExpenseForm(e, dateStr)}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="closeModal()">取消</button>
                    <button class="btn btn-primary" id="saveBtn" onclick="doSave()">保存</button>
                </div>
            </div>
        </div>
    `;
}

function renderExpenseForm(e, dateStr) {
    return `
        <div class="info-grid">
            <div class="form-group">
                <label>费用名称 <span class="required">*</span></label>
                <input type="text" id="formName" value="${escapeHtml(e.name || '')}" placeholder="如：瓷砖采购费" maxlength="200">
            </div>
            <div class="form-group">
                <label>分类 <span class="required">*</span></label>
                <select id="formCategory">
                    ${EXPENSE_CATEGORIES.map(c => `<option value="${c.key}" ${e.category === c.key ? 'selected' : ''}>${c.icon} ${c.key}</option>`).join('')}
                </select>
            </div>
            <div class="form-group">
                <label>金额（元） <span class="required">*</span></label>
                <input type="number" id="formAmount" value="${e.amount != null ? e.amount : ''}" step="0.01" min="0" placeholder="0.00">
            </div>
            <div class="form-group">
                <label>状态</label>
                <select id="formStatus">
                    ${EXPENSE_STATUSES.map(s => `<option value="${s.key}" ${e.status === s.key ? 'selected' : ''}>${s.icon} ${s.key}</option>`).join('')}
                </select>
            </div>
            <div class="form-group">
                <label>付款日期</label>
                <input type="date" id="formPaymentDate" value="${dateStr || ''}">
            </div>
            <div class="form-group">
                <label>付款对象/供应商</label>
                <input type="text" id="formPayee" value="${escapeHtml(e.payee || '')}" placeholder="如：马可波罗瓷砖店">
            </div>
            <div class="form-group">
                <label>支付方式</label>
                <select id="formPaymentMethod">
                    <option value="">未选择</option>
                    ${PAYMENT_METHODS.map(m => `<option value="${m}" ${e.payment_method === m ? 'selected' : ''}>${m}</option>`).join('')}
                </select>
            </div>
        </div>
        <div class="form-group">
            <label>关联事件（可选）</label>
            <select id="formEventId">
                <option value="">不关联事件</option>
                ${_projectEvents.map(ev => `<option value="${ev.id}" ${e.event_id === ev.id ? 'selected' : ''}>${escapeHtml(ev.event_type)} - ${escapeHtml(ev.title)}</option>`).join('')}
            </select>
        </div>
        <div class="form-group">
            <label>关联材料（可选）</label>
            <select id="formMaterialId">
                <option value="">不关联材料</option>
                ${_projectMaterials.map(m => `<option value="${m.id}" ${e.material_id === m.id ? 'selected' : ''}>${escapeHtml(m.category)} - ${escapeHtml(m.name)}</option>`).join('')}
            </select>
        </div>
        <div class="form-group">
            <label>备注</label>
            <textarea id="formRemark" placeholder="补充说明">${escapeHtml(e.remark || '')}</textarea>
        </div>
    `;
}

function closeModal() {
    document.getElementById('modalContainer').innerHTML = '';
    _editExpenseId = null;
}

async function doSave() {
    const name = document.getElementById('formName').value.trim();
    if (!name) { showError('请输入费用名称'); return; }

    const category = document.getElementById('formCategory').value;
    const amountStr = document.getElementById('formAmount').value;
    if (!amountStr) { showError('请输入金额'); return; }
    const amount = parseFloat(amountStr);
    if (isNaN(amount) || amount < 0) { showError('金额必须 >= 0'); return; }
    if (amount > 99999999) { showError('金额不能超过 99,999,999 元'); return; }

    const status = document.getElementById('formStatus').value;
    const paymentDate = document.getElementById('formPaymentDate').value || undefined;
    const payee = document.getElementById('formPayee').value.trim() || undefined;
    const paymentMethod = document.getElementById('formPaymentMethod').value || undefined;
    const eventId = document.getElementById('formEventId').value || undefined;
    const materialId = document.getElementById('formMaterialId').value || undefined;
    const remark = document.getElementById('formRemark').value.trim() || undefined;

    const btn = document.getElementById('saveBtn');
    btn.disabled = true;
    btn.textContent = '保存中...';

    const payload = {
        name, category, amount, status,
        payee, remark,
        event_id: eventId || undefined,
        material_id: materialId || undefined,
        payment_date: paymentDate,
    };
    if (paymentMethod) payload.payment_method = paymentMethod;

    let result;
    if (_editExpenseId) {
        result = await API.updateExpense(_editExpenseId, payload);
    } else {
        result = await API.createExpense(_projectId, payload);
    }

    if (result) {
        showSuccess(_editExpenseId ? '费用已更新' : '费用创建成功');
        closeModal();
        showLoading();
        await loadExpenses();
        hideLoading();
        refreshTable();
        loadAndRenderStats();
    }

    btn.disabled = false;
    btn.textContent = '保存';
}

// ============ 删除 ============

async function doDelete(expenseId) {
    if (!confirm('确定删除此费用记录吗？删除后无法恢复。')) return;

    const result = await API.deleteExpense(expenseId);
    if (result !== null) {
        showSuccess('费用已删除');
        showLoading();
        await loadExpenses();
        hideLoading();
        refreshTable();
        loadAndRenderStats();
    }
}
