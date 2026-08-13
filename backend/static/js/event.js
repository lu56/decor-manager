/**
 * event.js - 装修事件时间线 (D8.2)
 * 对应页面：pages/event.html
 * 职责：事件时间线展示、事件CRUD、事件详情弹窗（含关联图片/材料/费用统计+跳转）
 */

let _projectId = null;
let _allEvents = [];
let _filterType = null;
let _editEventId = null;
let _highlightEventId = null;

const EVENT_TYPES = [
    { key: '施工记录', label: '施工记录', icon: '🔨', color: 'badge-primary' },
    { key: '材料购买', label: '材料购买', icon: '🛒', color: 'badge-warning' },
    { key: '材料收货', label: '材料收货', icon: '📦', color: 'badge-info' },
    { key: '验收记录', label: '验收记录', icon: '✅', color: 'badge-success' },
    { key: '问题记录', label: '问题记录', icon: '⚠️', color: 'badge-danger' },
    { key: '费用记录', label: '费用记录', icon: '💰', color: 'badge-secondary' },
];

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    _projectId = getQueryParam('id');
    _highlightEventId = getQueryParam('highlight') || null;
    if (!_projectId) {
        await renderProjectSelector();
    } else {
        await renderEventPage();
    }
});

// ============ 项目选择（无 id 参数时） ============

async function renderProjectSelector() {
    const app = document.getElementById('app');
    showLoading();
    const data = await API.getProjects();
    hideLoading();

    if (!data) {
        app.innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">加载失败</div><div class="empty-desc">请检查网络后重试</div><button class="btn btn-outline" onclick="location.reload()">重新加载</button></div>';
        return;
    }

    const projects = data.list || [];
    if (projects.length === 0) {
        app.innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">📋</div><div class="empty-title">暂无项目</div><div class="empty-desc">请先创建一个装修项目</div><a href="/pages/project.html" class="btn btn-primary">创建项目</a></div>';
        return;
    }

    app.innerHTML = `
        <div class="card">
            <div class="card-header"><h2>选择项目查看事件档案</h2></div>
            <table>
                <thead><tr><th>项目名称</th><th>装修类型</th><th>状态</th><th>创建时间</th><th>操作</th></tr></thead>
                <tbody>
                    ${projects.map(p => `
                        <tr>
                            <td>${escapeHtml(p.name)}</td>
                            <td>${renoTypeText(p.renovation_type)}</td>
                            <td>${statusBadge(p.status)}</td>
                            <td>${formatDate(p.created_at)}</td>
                            <td><a href="/pages/event.html?id=${p.id}" class="btn btn-outline btn-sm">查看事件</a></td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

// ============ 事件时间线主页面 ============

async function renderEventPage() {
    const app = document.getElementById('app');
    showLoading();

    const project = await API.getProject(_projectId);
    if (!project) {
        hideLoading();
        app.innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">项目不存在</div><div class="empty-desc">该项目可能已被删除</div><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }

    await loadEvents();
    hideLoading();
    renderPage(project);

    // highlight 参数：自动滚动到目标事件
    if (_highlightEventId) {
        setTimeout(() => {
            const target = document.querySelector(`.event-card[onclick*="${_highlightEventId}"]`);
            if (target) {
                target.scrollIntoView({ behavior: 'smooth', block: 'center' });
                target.style.boxShadow = '0 0 0 3px var(--color-primary)';
                setTimeout(() => { target.style.boxShadow = ''; }, 3000);
            }
        }, 300);
    }
}

async function loadEvents() {
    const params = {};
    if (_filterType) params.event_type = _filterType;
    const data = await API.getEvents(_projectId, params);
    _allEvents = data ? (data.list || []) : [];
}

function renderPage(project) {
    const app = document.getElementById('app');

    renderBreadcrumb([
        { label: '首页', href: '/pages/index.html' },
        { label: escapeHtml(project.name), href: `/pages/project_detail.html?id=${_projectId}` },
        { label: '事件档案' },
    ]);

    app.innerHTML = `
        <div class="card">
            <div class="card-header">
                <h2>📋 ${escapeHtml(project.name)} — 装修事件档案</h2>
                <button class="btn btn-primary" onclick="openCreateModal()">➕ 新建事件</button>
            </div>
            <div class="filter-chips" id="typeChips">
                ${renderTypeChips()}
            </div>
            <p style="margin-top:var(--spacing-3);font-size:var(--font-size-sm);color:var(--color-text-secondary)">
                共 ${_allEvents.length} 个事件
            </p>
        </div>
        <div id="timelineContainer">
            ${renderTimeline()}
        </div>
        <div id="modalContainer"></div>
    `;
}

function renderTypeChips() {
    let chips = `<div class="filter-chip ${_filterType === null ? 'active' : ''}" onclick="setFilterType(null)">全部</div>`;
    for (const t of EVENT_TYPES) {
        chips += `<div class="filter-chip ${_filterType === t.key ? 'active' : ''}" onclick="setFilterType('${t.key}')">${t.icon} ${t.label}</div>`;
    }
    return chips;
}

function renderTimeline() {
    if (_allEvents.length === 0) {
        return `
            <div class="empty-state-enhanced">
                <div class="empty-icon">📋</div>
                <div class="empty-title">暂无事件记录</div>
                <div class="empty-desc">点击「新建事件」添加装修过程中的重要节点</div>
                <button class="btn btn-primary" onclick="openCreateModal()">+ 新建事件</button>
            </div>
        `;
    }

    return `
        <div class="event-timeline">
            ${_allEvents.map(ev => renderEventCard(ev)).join('')}
        </div>
    `;
}

function renderEventCard(ev) {
    const typeInfo = EVENT_TYPES.find(t => t.key === ev.event_type) || { icon: '📌', label: ev.event_type, color: 'badge-default' };
    const timeStr = ev.event_time ? formatDate(ev.event_time) : '-';
    const imgCount = ev.image_count || 0;
    const matCount = ev.material_count || 0;
    const expCount = ev.expense_count || 0;

    // source 映射
    const sourceMap = { manual: '手动创建', auto_checklist: '自动验收', auto_issue: '自动问题' };
    const sourceLabel = sourceMap[ev.source] || ev.source || '';

    return `
        <div class="event-card" onclick="openDetailModal('${ev.id}')">
            <div class="event-date">
                <span class="event-date-day">${timeStr.substring(8, 10) || '--'}</span>
                <span class="event-date-month">${timeStr.substring(0, 7) || '----'}</span>
            </div>
            <div class="event-body">
                <div class="event-header">
                    <span class="badge ${typeInfo.color}">${typeInfo.icon} ${escapeHtml(typeInfo.label)}</span>
                    <span class="event-title">${escapeHtml(ev.title)}</span>
                    ${ev.source && ev.source !== 'manual' ? `<span class="badge badge-default" style="font-size:var(--font-size-xs);margin-left:var(--spacing-1)">${sourceLabel}</span>` : ''}
                </div>
                ${ev.description ? `<p class="event-desc">${escapeHtml(ev.description)}</p>` : ''}
                <div class="event-meta">
                    ${imgCount > 0 ? `<span class="event-img-count">📷 ${imgCount} 张照片</span>` : ''}
                    ${matCount > 0 ? `<span class="event-img-count" style="margin-left:var(--spacing-2)">🧱 ${matCount} 项材料</span>` : ''}
                    ${expCount > 0 ? `<span class="event-img-count" style="margin-left:var(--spacing-2)">💰 ${expCount} 笔费用</span>` : ''}
                    <span class="event-time">${formatDateTime(ev.event_time)}</span>
                </div>
            </div>
        </div>
    `;
}

// ============ 筛选 ============

async function setFilterType(type) {
    _filterType = type;
    showLoading();
    await loadEvents();
    hideLoading();

    const chipsEl = document.getElementById('typeChips');
    if (chipsEl) chipsEl.innerHTML = renderTypeChips();
    const tlEl = document.getElementById('timelineContainer');
    if (tlEl) tlEl.innerHTML = renderTimeline();

    const countEls = document.querySelectorAll('.card p');
    if (countEls.length > 0) countEls[0].textContent = `共 ${_allEvents.length} 个事件`;
}

// ============ 新建/编辑弹窗 ============

function openCreateModal() {
    _editEventId = null;
    const container = document.getElementById('modalContainer');
    const today = new Date().toISOString().substring(0, 10);

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
            <div class="modal">
                <div class="modal-header">
                    <h3>➕ 新建事件</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                    ${renderEventForm({ event_type: '施工记录', event_time: today })}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="closeModal()">取消</button>
                    <button class="btn btn-primary" id="saveBtn" onclick="doSave()">保存</button>
                </div>
            </div>
        </div>
    `;
}

async function openEditModal(eventId) {
    _editEventId = eventId;
    const ev = await API.getEvent(eventId);
    if (!ev) return;

    const container = document.getElementById('modalContainer');
    const timeStr = ev.event_time ? ev.event_time.substring(0, 16) : '';

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
            <div class="modal">
                <div class="modal-header">
                    <h3>✏️ 编辑事件</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                    ${renderEventForm(ev, timeStr)}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="closeModal()">取消</button>
                    <button class="btn btn-primary" id="saveBtn" onclick="doSave()">保存</button>
                </div>
            </div>
        </div>
    `;
}

function renderEventForm(ev, timeStr) {
    return `
        <div class="form-group">
            <label>事件标题 <span class="required">*</span></label>
            <input type="text" id="formTitle" value="${escapeHtml(ev.title || '')}" placeholder="如：水电打压测试" maxlength="200">
        </div>
        <div class="form-group">
            <label>事件类型 <span class="required">*</span></label>
            <select id="formType">
                ${EVENT_TYPES.map(t => `<option value="${t.key}" ${ev.event_type === t.key ? 'selected' : ''}>${t.icon} ${t.label}</option>`).join('')}
            </select>
        </div>
        <div class="form-group">
            <label>事件时间</label>
            <input type="datetime-local" id="formTime" value="${timeStr || ''}">
        </div>
        <div class="form-group">
            <label>描述（可选）</label>
            <textarea id="formDesc" placeholder="事件详细说明">${escapeHtml(ev.description || '')}</textarea>
        </div>
    `;
}

function closeModal() {
    document.getElementById('modalContainer').innerHTML = '';
    _editEventId = null;
}

async function doSave() {
    const title = document.getElementById('formTitle').value.trim();
    if (!title) { showError('请输入事件标题'); return; }

    const eventType = document.getElementById('formType').value;
    const eventTime = document.getElementById('formTime').value || undefined;
    const description = document.getElementById('formDesc').value.trim() || undefined;

    const btn = document.getElementById('saveBtn');
    btn.disabled = true;
    btn.textContent = '保存中...';

    const payload = { title, event_type: eventType, event_time: eventTime, description };

    let result;
    if (_editEventId) {
        result = await API.updateEvent(_editEventId, payload);
    } else {
        result = await API.createEvent(_projectId, payload);
    }

    if (result) {
        showSuccess(_editEventId ? '事件已更新' : '事件创建成功');
        closeModal();
        showLoading();
        await loadEvents();
        hideLoading();
        document.getElementById('timelineContainer').innerHTML = renderTimeline();
        const countEls = document.querySelectorAll('.card p');
        if (countEls.length > 0) countEls[0].textContent = `共 ${_allEvents.length} 个事件`;
    }

    btn.disabled = false;
    btn.textContent = '保存';
}

// ============ 事件详情弹窗 ============

async function openDetailModal(eventId) {
    const container = document.getElementById('modalContainer');
    container.innerHTML = `
        <div class="modal-overlay">
            <div class="modal" style="max-width:700px">
                <div class="modal-header">
                    <h3>事件详情</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body" style="text-align:center">
                    <p style="color:var(--color-text-secondary)">加载中...</p>
                </div>
            </div>
        </div>
    `;

    const ev = await API.getEvent(eventId);
    if (!ev) { closeModal(); return; }

    const typeInfo = EVENT_TYPES.find(t => t.key === ev.event_type) || { icon: '📌', label: ev.event_type, color: 'badge-default' };
    const images = ev.images || [];
    const matCount = ev.material_count || 0;
    const expCount = ev.expense_count || 0;

    // source 映射
    const sourceMap = { manual: '手动创建', auto_checklist: '自动验收', auto_issue: '自动问题' };
    const sourceLabel = sourceMap[ev.source] || ev.source || '手动创建';
    const sourceBadge = ev.source === 'auto_checklist' ? 'badge-info' : ev.source === 'auto_issue' ? 'badge-warning' : 'badge-default';

    // 关联资源跳转链接（仅在对应页面中有效，跨页面用URL参数）
    const galleryLink = `/pages/gallery.html?id=${_projectId}`;
    const materialLink = `/pages/material.html?id=${_projectId}`;
    const expenseLink = `/pages/expense.html?id=${_projectId}`;

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeModal()">
            <div class="modal" style="max-width:700px">
                <div class="modal-header">
                    <h3>${typeInfo.icon} ${escapeHtml(ev.title)}</h3>
                    <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                    <div class="info-grid" style="margin-bottom:var(--spacing-4)">
                        <div class="info-item"><div class="info-label">事件类型</div><div class="info-value"><span class="badge ${typeInfo.color}">${escapeHtml(typeInfo.label)}</span></div></div>
                        <div class="info-item"><div class="info-label">事件时间</div><div class="info-value">${formatDateTime(ev.event_time)}</div></div>
                        <div class="info-item"><div class="info-label">来源</div><div class="info-value"><span class="badge ${sourceBadge}">${escapeHtml(sourceLabel)}</span></div></div>
                        <div class="info-item"><div class="info-label">创建时间</div><div class="info-value">${formatDateTime(ev.created_at)}</div></div>
                    </div>
                    <!-- 关联资源统计 -->
                    <div class="info-grid" style="margin-bottom:var(--spacing-4)">
                        <div class="info-item"><div class="info-label">关联照片</div><div class="info-value">${images.length > 0 ? `<a href="${galleryLink}" style="color:var(--color-primary);text-decoration:underline">📷 ${images.length} 张</a>` : '📷 0 张'}</div></div>
                        <div class="info-item"><div class="info-label">关联材料</div><div class="info-value">${matCount > 0 ? `<a href="${materialLink}" style="color:var(--color-primary);text-decoration:underline">🧱 ${matCount} 项</a>` : '🧱 0 项'}</div></div>
                        <div class="info-item"><div class="info-label">关联费用</div><div class="info-value">${expCount > 0 ? `<a href="${expenseLink}" style="color:var(--color-primary);text-decoration:underline">💰 ${expCount} 笔</a>` : '💰 0 笔'}</div></div>
                    </div>
                    ${ev.description ? `<p style="margin-bottom:var(--spacing-4)"><strong>描述：</strong>${escapeHtml(ev.description)}</p>` : ''}
                    ${images.length > 0 ? `
                        <div class="gallery-grid">
                            ${images.map(img => `
                                <div class="gallery-card" onclick="event.stopPropagation()">
                                    <div class="gallery-thumb">
                                        <img src="${API.imageUrl(img.id)}" alt="${escapeHtml(img.file_name)}" loading="lazy">
                                    </div>
                                    <div class="gallery-meta">
                                        <span class="badge badge-default">${escapeHtml(img.category)}</span>
                                    </div>
                                </div>
                            `).join('')}
                        </div>
                    ` : `
                        <div class="empty-state" style="padding:var(--spacing-4)">
                            <div class="empty-icon">📷</div>
                            <p>暂无关联照片，可在图片浏览页上传时关联此事件</p>
                        </div>
                    `}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-danger" onclick="doDelete('${ev.id}')">🗑️ 删除事件</button>
                    <button class="btn btn-outline" onclick="openEditModal('${ev.id}')">✏️ 编辑</button>
                    <button class="btn btn-outline" onclick="closeModal()">关闭</button>
                </div>
            </div>
        </div>
    `;
}

async function doDelete(eventId) {
    if (!confirm('确定删除此事件吗？关联的照片不会被删除，只会解除关联。')) return;

    const result = await API.deleteEvent(eventId);
    if (result !== null) {
        showSuccess('事件已删除');
        closeModal();
        showLoading();
        await loadEvents();
        hideLoading();
        document.getElementById('timelineContainer').innerHTML = renderTimeline();
        const countEls = document.querySelectorAll('.card p');
        if (countEls.length > 0) countEls[0].textContent = `共 ${_allEvents.length} 个事件`;
    }
}
