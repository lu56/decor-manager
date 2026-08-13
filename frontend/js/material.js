/**
 * material.js - 材料档案管理 (D8.3)
 * 对应页面：pages/material.html
 * 职责：材料列表/统计/筛选、材料CRUD弹窗、关联事件选择
 */

let _projectId = null;
let _allMaterials = [];
let _filterCategory = null;
let _filterStatus = null;
let _keyword = '';
let _editMaterialId = null;
let _projectEvents = [];

const MATERIAL_CATEGORIES = [
    { key: '瓷砖', icon: '🧱', color: 'badge-primary' },
    { key: '地板', icon: '🟫', color: 'badge-secondary' },
    { key: '水管', icon: '🔧', color: 'badge-info' },
    { key: '电线', icon: '⚡', color: 'badge-warning' },
    { key: '五金', icon: '🔩', color: 'badge-default' },
    { key: '灯具', icon: '💡', color: 'badge-success' },
    { key: '家具', icon: '🪑', color: 'badge-primary' },
    { key: '家电', icon: '🔌', color: 'badge-secondary' },
];

const MATERIAL_STATUSES = [
    { key: '待购买', color: 'badge-default', icon: '📋' },
    { key: '已购买', color: 'badge-warning', icon: '✅' },
    { key: '已收货', color: 'badge-info', icon: '📦' },
    { key: '已安装', color: 'badge-success', icon: '🔨' },
];

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    _projectId = getQueryParam('id');
    if (!_projectId) {
        await renderProjectSelector();
    } else {
        await renderMaterialPage();
    }
});

// ============ 项目选择（无 id 参数时） ============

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
        app.innerHTML = '<div class="empty-state"><div class="empty-icon">🧱</div><p>暂无项目</p><a href="/pages/project.html" class="btn btn-primary">新建项目</a></div>';
        return;
    }

    app.innerHTML = `
        <div class="card">
            <div class="card-header"><h2>选择项目查看材料档案</h2></div>
            <table>
                <thead><tr><th>项目名称</th><th>装修类型</th><th>状态</th><th>创建时间</th><th>操作</th></tr></thead>
                <tbody>
                    ${projects.map(p => `
                        <tr>
                            <td>${escapeHtml(p.name)}</td>
                            <td>${renoTypeText(p.renovation_type)}</td>
                            <td>${statusBadge(p.status)}</td>
                            <td>${formatDate(p.created_at)}</td>
                            <td><a href="/pages/material.html?id=${p.id}" class="btn btn-outline btn-sm">查看材料</a></td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

// ============ 材料档案主页面 ============

async function renderMaterialPage() {
    const app = document.getElementById('app');
    showLoading();

    const project = await API.getProject(_projectId);
    if (!project) {
        hideLoading();
        app.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><p>项目不存在</p><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }

    await loadMaterials();
    hideLoading();
    await renderPage(project);
}

async function loadMaterials() {
    const params = {};
    if (_filterCategory) params.category = _filterCategory;
    if (_filterStatus) params.status = _filterStatus;
    if (_keyword) params.keyword = _keyword;
    const data = await API.getMaterials(_projectId, params);
    _allMaterials = data ? (data.list || []) : [];
}

async function loadStats() {
    return await API.getMaterialStats(_projectId);
}

async function loadProjectEvents() {
    const data = await API.getEvents(_projectId, {});
    _projectEvents = data ? (data.list || []) : [];
}

function renderPage(project) {
    const app = document.getElementById('app');

    renderBreadcrumb([
        { label: '首页', href: '/pages/index.html' },
        { label: escapeHtml(project.name), href: `/pages/project_detail.html?id=${_projectId}` },
        { label: '材料档案' },
    ]);

    app.innerHTML = `
        <div id="statsContainer"></div>
        <div class="card">
            <div class="card-header">
                <h2>🧱 ${escapeHtml(project.name)} — 材料档案</h2>
                <button class="btn btn-primary" onclick="openCreateModal()">➕ 新增材料</button>
            </div>
            <div class="card-body">
                <div style="display:flex;gap:var(--spacing-3);flex-wrap:wrap;align-items:center;margin-bottom:var(--spacing-3)">
                    <input type="text" id="keywordInput" placeholder="搜索名称/品牌/型号" value="${escapeHtml(_keyword)}"
                        style="flex:1;min-width:200px" onkeydown="if(event.key==='Enter')applyKeyword()">
                    <button class="btn btn-outline btn-sm" onclick="applyKeyword()">🔍 搜索</button>
                </div>
                <div class="filter-chips" id="categoryChips" style="margin-bottom:var(--spacing-2)">
                    ${renderCategoryChips()}
                </div>
                <div class="filter-chips" id="statusChips" style="margin-bottom:var(--spacing-2)">
                    ${renderStatusChips()}
                </div>
                <p style="margin-top:var(--spacing-3);font-size:var(--font-size-sm);color:var(--color-text-secondary)">
                    共 ${_allMaterials.length} 项材料
                </p>
            </div>
        </div>
        <div id="tableContainer">
            ${renderMaterialTable()}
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
    container.innerHTML = `
        <div class="stat-grid">
            <div class="stat-card">
                <div class="stat-label">材料总数</div>
                <div class="stat-value">${stats.total}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">总金额</div>
                <div class="stat-value" style="color:var(--color-warning)">¥${(stats.total_amount || 0).toLocaleString()}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">待购买</div>
                <div class="stat-value" style="color:var(--color-text-secondary)">${byStatus['待购买'] || 0}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">已安装</div>
                <div class="stat-value" style="color:var(--color-success)">${byStatus['已安装'] || 0}</div>
            </div>
        </div>
    `;
}

// ============ 筛选 chips ============

function renderCategoryChips() {
    let chips = `<div class="filter-chip ${_filterCategory === null ? 'active' : ''}" onclick="setFilterCategory(null)">全部分类</div>`;
    for (const c of MATERIAL_CATEGORIES) {
        chips += `<div class="filter-chip ${_filterCategory === c.key ? 'active' : ''}" onclick="setFilterCategory('${c.key}')">${c.icon} ${c.key}</div>`;
    }
    return chips;
}

function renderStatusChips() {
    let chips = `<div class="filter-chip ${_filterStatus === null ? 'active' : ''}" onclick="setFilterStatus(null)">全部状态</div>`;
    for (const s of MATERIAL_STATUSES) {
        chips += `<div class="filter-chip ${_filterStatus === s.key ? 'active' : ''}" onclick="setFilterStatus('${s.key}')">${s.icon} ${s.key}</div>`;
    }
    return chips;
}

async function setFilterCategory(cat) {
    _filterCategory = cat;
    showLoading();
    await loadMaterials();
    hideLoading();
    refreshTable();
}

async function setFilterStatus(st) {
    _filterStatus = st;
    showLoading();
    await loadMaterials();
    hideLoading();
    refreshTable();
}

function applyKeyword() {
    const input = document.getElementById('keywordInput');
    _keyword = input ? input.value.trim() : '';
    showLoading();
    loadMaterials().then(() => {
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
    if (tableEl) tableEl.innerHTML = renderMaterialTable();
    const countEls = document.querySelectorAll('.card-body p');
    if (countEls.length > 0) countEls[0].textContent = `共 ${_allMaterials.length} 项材料`;
}

// ============ 材料列表表格 ============

function renderMaterialTable() {
    if (_allMaterials.length === 0) {
        return `
            <div class="empty-state">
                <div class="empty-icon">🧱</div>
                <p>暂无材料记录，点击「新增材料」添加</p>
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
                            <th>品牌/型号</th>
                            <th>规格</th>
                            <th>数量</th>
                            <th>金额</th>
                            <th>状态</th>
                            <th>购买日期</th>
                            <th>操作</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${_allMaterials.map(m => renderMaterialRow(m)).join('')}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function renderMaterialRow(m) {
    const catInfo = MATERIAL_CATEGORIES.find(c => c.key === m.category) || { icon: '📌', color: 'badge-default' };
    const statusInfo = MATERIAL_STATUSES.find(s => s.key === m.status) || { color: 'badge-default', icon: '📋' };
    const amt = m.total_price != null ? `¥${Number(m.total_price).toLocaleString()}` : '-';
    const qty = m.quantity != null ? `${m.quantity}${m.unit ? escapeHtml(m.unit) : ''}` : '-';
    const dateStr = m.purchase_date ? formatDate(m.purchase_date) : '-';
    const brandModel = [m.brand, m.model].filter(Boolean).map(escapeHtml).join(' / ') || '-';

    return `
        <tr>
            <td><strong>${escapeHtml(m.name)}</strong>${m.event_id ? ` <a href="/pages/event.html?id=${_projectId}&highlight=${m.event_id}" style="color:var(--color-primary);text-decoration:underline;font-size:var(--font-size-sm)" title="查看关联事件">🔗事件</a>` : ''}</td>
            <td><span class="badge ${catInfo.color}">${catInfo.icon} ${escapeHtml(m.category)}</span></td>
            <td style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">${brandModel}</td>
            <td style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">${escapeHtml(m.specification) || '-'}</td>
            <td>${qty}</td>
            <td style="font-weight:600">${amt}</td>
            <td><span class="badge ${statusInfo.color}">${statusInfo.icon} ${escapeHtml(m.status)}</span></td>
            <td>${dateStr}</td>
            <td>
                <button class="btn btn-outline btn-sm" onclick="openEditModal('${m.id}')" title="编辑">✏️</button>
                <button class="btn btn-info btn-sm" onclick="showMaterialKnowledge('${m.id}')" title="相关知识">📖</button>
                <button class="btn btn-danger btn-sm" onclick="doDelete('${m.id}')" title="删除">🗑️</button>
            </td>
        </tr>
    `;
}

// ============ 新增/编辑弹窗 ============

async function openCreateModal() {
    _editMaterialId = null;
    // 加载事件列表供选择
    await loadProjectEvents();
    const container = document.getElementById('modalContainer');
    const today = new Date().toISOString().substring(0, 10);

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
            <div class="modal" style="max-width:650px">
                <div class="modal-header">
                    <h3>➕ 新增材料</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                    ${renderMaterialForm({ status: '待购买', purchase_date: today })}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="closeModal()">取消</button>
                    <button class="btn btn-primary" id="saveBtn" onclick="doSave()">保存</button>
                </div>
            </div>
        </div>
    `;
}

async function openEditModal(materialId) {
    _editMaterialId = materialId;
    await loadProjectEvents();

    const m = await API.getMaterial(materialId);
    if (!m) return;

    const container = document.getElementById('modalContainer');
    const dateStr = m.purchase_date ? m.purchase_date.substring(0, 10) : '';

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
            <div class="modal" style="max-width:650px">
                <div class="modal-header">
                    <h3>✏️ 编辑材料</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                    ${renderMaterialForm(m, dateStr)}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="closeModal()">取消</button>
                    <button class="btn btn-primary" id="saveBtn" onclick="doSave()">保存</button>
                </div>
            </div>
        </div>
    `;
}

function renderMaterialForm(m, dateStr) {
    return `
        <div class="info-grid">
            <div class="form-group">
                <label>材料名称 <span class="required">*</span></label>
                <input type="text" id="formName" value="${escapeHtml(m.name || '')}" placeholder="如：马可波罗瓷砖" maxlength="200">
            </div>
            <div class="form-group">
                <label>分类 <span class="required">*</span></label>
                <select id="formCategory">
                    ${MATERIAL_CATEGORIES.map(c => `<option value="${c.key}" ${m.category === c.key ? 'selected' : ''}>${c.icon} ${c.key}</option>`).join('')}
                </select>
            </div>
            <div class="form-group">
                <label>品牌</label>
                <input type="text" id="formBrand" value="${escapeHtml(m.brand || '')}" placeholder="如：马可波罗">
            </div>
            <div class="form-group">
                <label>型号</label>
                <input type="text" id="formModel" value="${escapeHtml(m.model || '')}" placeholder="如：PG8013">
            </div>
            <div class="form-group">
                <label>规格</label>
                <input type="text" id="formSpec" value="${escapeHtml(m.specification || '')}" placeholder="如：800x800mm">
            </div>
            <div class="form-group">
                <label>供应商/渠道</label>
                <input type="text" id="formSupplier" value="${escapeHtml(m.supplier || '')}" placeholder="如：京东自营">
            </div>
            <div class="form-group">
                <label>单价（元）</label>
                <input type="number" id="formUnitPrice" value="${m.unit_price != null ? m.unit_price : ''}" step="0.01" placeholder="0.00" oninput="autoCalcTotal()">
            </div>
            <div class="form-group">
                <label>数量</label>
                <input type="number" id="formQuantity" value="${m.quantity != null ? m.quantity : ''}" step="0.01" placeholder="0" oninput="autoCalcTotal()">
            </div>
            <div class="form-group">
                <label>单位</label>
                <input type="text" id="formUnit" value="${escapeHtml(m.unit || '')}" placeholder="如：片/米/套/桶/个">
            </div>
            <div class="form-group">
                <label>总价（元）</label>
                <input type="number" id="formTotalPrice" value="${m.total_price != null ? m.total_price : ''}" step="0.01" placeholder="留空自动计算">
            </div>
            <div class="form-group">
                <label>状态</label>
                <select id="formStatus">
                    ${MATERIAL_STATUSES.map(s => `<option value="${s.key}" ${m.status === s.key ? 'selected' : ''}>${s.icon} ${s.key}</option>`).join('')}
                </select>
            </div>
            <div class="form-group">
                <label>购买日期</label>
                <input type="date" id="formPurchaseDate" value="${dateStr || ''}">
            </div>
        </div>
        <div class="form-group">
            <label>关联事件（可选）</label>
            <select id="formEventId">
                <option value="">不关联事件</option>
                ${_projectEvents.map(ev => `<option value="${ev.id}" ${m.event_id === ev.id ? 'selected' : ''}>${escapeHtml(ev.event_type)} - ${escapeHtml(ev.title)}</option>`).join('')}
            </select>
        </div>
        <div class="form-group">
            <label>备注</label>
            <textarea id="formRemark" placeholder="补充说明">${escapeHtml(m.remark || '')}</textarea>
        </div>
    `;
}

function autoCalcTotal() {
    const up = parseFloat(document.getElementById('formUnitPrice').value);
    const qty = parseFloat(document.getElementById('formQuantity').value);
    const totalEl = document.getElementById('formTotalPrice');
    if (up && qty && !isNaN(up) && !isNaN(qty)) {
        totalEl.value = (up * qty).toFixed(2);
    }
}

function closeModal() {
    document.getElementById('modalContainer').innerHTML = '';
    _editMaterialId = null;
}

async function doSave() {
    const name = document.getElementById('formName').value.trim();
    if (!name) { showError('请输入材料名称'); return; }

    const category = document.getElementById('formCategory').value;
    const brand = document.getElementById('formBrand').value.trim() || undefined;
    const model = document.getElementById('formModel').value.trim() || undefined;
    const specification = document.getElementById('formSpec').value.trim() || undefined;
    const supplier = document.getElementById('formSupplier').value.trim() || undefined;
    const unitPrice = document.getElementById('formUnitPrice').value || undefined;
    const quantity = document.getElementById('formQuantity').value || undefined;
    const unit = document.getElementById('formUnit').value.trim() || undefined;
    const totalPrice = document.getElementById('formTotalPrice').value || undefined;
    const status = document.getElementById('formStatus').value;
    const purchaseDate = document.getElementById('formPurchaseDate').value || undefined;
    const eventId = document.getElementById('formEventId').value || undefined;
    const remark = document.getElementById('formRemark').value.trim() || undefined;

    const btn = document.getElementById('saveBtn');
    btn.disabled = true;
    btn.textContent = '保存中...';

    const payload = {
        name, category, status,
        brand, model, specification, supplier, unit, remark,
        event_id: eventId || undefined,
        purchase_date: purchaseDate,
    };
    if (unitPrice) payload.unit_price = parseFloat(unitPrice);
    if (quantity) payload.quantity = parseFloat(quantity);
    if (totalPrice) payload.total_price = parseFloat(totalPrice);

    let result;
    if (_editMaterialId) {
        result = await API.updateMaterial(_editMaterialId, payload);
    } else {
        result = await API.createMaterial(_projectId, payload);
    }

    if (result) {
        showSuccess(_editMaterialId ? '材料已更新' : '材料创建成功');
        closeModal();
        showLoading();
        await loadMaterials();
        hideLoading();
        refreshTable();
        loadAndRenderStats();
    }

    btn.disabled = false;
    btn.textContent = '保存';
}

// ============ 删除 ============

async function doDelete(materialId) {
    if (!confirm('确定删除此材料记录吗？')) return;

    const result = await API.deleteMaterial(materialId);
    if (result !== null) {
        showSuccess('材料已删除');
        showLoading();
        await loadMaterials();
        hideLoading();
        refreshTable();
        loadAndRenderStats();
    }
}

// ============ D8.10: 材料相关知识 ============

async function showMaterialKnowledge(materialId) {
    const container = document.getElementById('modalContainer');
    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
            <div class="modal" style="max-width:500px">
                <div class="modal-header">
                    <h3>📖 相关装修知识</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                    <p style="color:var(--color-text-secondary)">加载中...</p>
                </div>
            </div>
        </div>
    `;

    const material = await API.getMaterial(materialId).catch(() => null);

    if (!material) {
        container.innerHTML = `
            <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
                <div class="modal" style="max-width:500px">
                    <div class="modal-header"><h3>📖 相关装修知识</h3><button class="modal-close" onclick="closeModal()">×</button></div>
                    <div class="modal-body"><p style="color:var(--color-text-secondary)">加载失败</p></div>
                </div>
            </div>
        `;
        return;
    }

    const knList = material.related_knowledge || [];
    const knHtml = knList.length > 0 ? knList.map(n => `
        <div style="padding:8px 0;border-bottom:1px solid var(--color-border)">
            <div style="display:flex;align-items:flex-start;gap:6px">
                <span style="color:${n.risk === '高' ? 'var(--color-error)' : n.risk === '中' ? 'var(--color-warning)' : 'var(--color-success)'}">${n.risk === '高' ? '🔴' : n.risk === '中' ? '🟡' : '🟢'}</span>
                <div style="flex:1">
                    <div style="font-weight:600">${escapeHtml(n.title)}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">
                        ${escapeHtml(n.category || '')} ${n.source_level ? '· 可信度 ' + n.source_level : ''}
                    </div>
                </div>
            </div>
        </div>
    `).join('') : '<p style="color:var(--color-text-secondary);text-align:center">暂无相关知识</p>';

    // D8.12: 材料决策辅助（购买关注点 + 验收关注点）
    const decision = material.decision_support || {};
    const buyTips = decision.buy_tips || [];
    const acceptanceTips = decision.acceptance_tips || [];

    let decisionHtml = '';
    if (buyTips.length > 0 || acceptanceTips.length > 0) {
        const buyItems = buyTips.map(t => {
            const riskColor = t.risk === '高' ? 'var(--color-error)' : t.risk === '中' ? 'var(--color-warning)' : 'var(--color-success)';
            return `
                <div style="padding:6px 0;border-bottom:1px solid var(--color-border)">
                    <div style="font-weight:600;font-size:var(--font-size-sm)">🛒 ${escapeHtml(t.tip)}</div>
                    ${t.source_title ? `<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">来源：${escapeHtml(t.source_title)} <span style="color:${riskColor}">[${t.risk || ''}风险]</span></div>` : ''}
                </div>
            `;
        }).join('');

        const acceptanceItems = acceptanceTips.map(t => {
            const riskColor = t.risk === '高' ? 'var(--color-error)' : t.risk === '中' ? 'var(--color-warning)' : 'var(--color-success)';
            return `
                <div style="padding:6px 0;border-bottom:1px solid var(--color-border)">
                    <div style="font-weight:600;font-size:var(--font-size-sm)">🔍 ${escapeHtml(t.tip)}</div>
                    ${t.source_title ? `<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">来源：${escapeHtml(t.source_title)} <span style="color:${riskColor}">[${t.risk || ''}风险]</span></div>` : ''}
                </div>
            `;
        }).join('');

        decisionHtml = `
            <div style="margin-bottom:var(--spacing-3)">
                <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2);color:var(--color-primary)">
                    🎯 材料决策辅助
                </div>
                ${buyTips.length > 0 ? `
                    <div style="margin-bottom:var(--spacing-2);padding:var(--spacing-2);background:var(--color-primary)10;border-radius:6px">
                        <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-1);color:var(--color-primary)">购买关注点</div>
                        ${buyItems}
                    </div>
                ` : ''}
                ${acceptanceTips.length > 0 ? `
                    <div style="padding:var(--spacing-2);background:var(--color-warning)10;border-radius:6px">
                        <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-1);color:var(--color-warning)">验收关注点</div>
                        ${acceptanceItems}
                    </div>
                ` : ''}
            </div>
        `;
    }

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
            <div class="modal" style="max-width:550px">
                <div class="modal-header">
                    <h3>📖 ${escapeHtml(material.name)} — 相关知识</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                    ${decisionHtml}
                    ${decisionHtml ? '<div style="margin-top:var(--spacing-3)"><div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2)">📚 知识库关联</div>' : ''}
                    ${knHtml}
                    ${decisionHtml ? '</div>' : ''}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="closeModal()">关闭</button>
                </div>
            </div>
        </div>
    `;
}
