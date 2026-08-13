/**
 * plan.js - 阶段任务页逻辑（D6.3 增强：状态筛选 + 搜索）
 * 对应页面：pages/plan.html
 * 职责：展示某阶段下所有任务列表，支持任务状态流转操作 + 筛选 + 搜索
 * URL参数：?stage_id=xxx&project_id=xxx
 */

let _stageId = null;
let _projectId = null;
let _stageInfo = null;
let _allTasks = [];
let _filterStatus = '';
let _searchKeyword = '';

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    _stageId = getQueryParam('stage_id');
    _projectId = getQueryParam('project_id');
    if (!_stageId || !_projectId) {
        document.getElementById('app').innerHTML =
            '<div class="empty-state"><div class="empty-icon">⚠️</div><p>缺少阶段ID或项目ID参数</p><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }
    await loadStageTasks();
});

async function loadStageTasks() {
    const app = document.getElementById('app');
    showLoading();

    try {
        const [project, stageResult] = await Promise.all([
            API.getProject(_projectId),
            API.getTasks(_stageId),
        ]);
        hideLoading();

        if (!project) {
            app.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><p>项目不存在或加载失败</p></div>';
            return;
        }

        const stages = await API.getStages(_projectId);
        _stageInfo = stages ? stages.list.find(s => s.id === _stageId) : null;
        const stageName = _stageInfo ? _stageInfo.name : '未知阶段';

        _allTasks = stageResult ? stageResult.list || [] : [];

        buildBreadcrumb(project, stageName);
        renderStageHeader(stageName);
        renderToolbar();
        renderTaskList();
    } catch (err) {
        hideLoading();
        app.innerHTML = `<div class="empty-state"><div class="empty-icon">⚠️</div><p>加载异常：${escapeHtml(err.message)}</p></div>`;
    }
}

// ============ 面包屑 ============

function buildBreadcrumb(project, stageName) {
    renderBreadcrumb([
        { label: '首页', href: '/pages/index.html' },
        { label: escapeHtml(project.name), href: `/pages/project_detail.html?id=${_projectId}` },
        { label: escapeHtml(stageName) },
    ]);
}

// ============ 阶段信息头 ============

function renderStageHeader(stageName) {
    const total = _allTasks.length;
    const completed = _allTasks.filter(t => t.status === 'completed').length;
    const pct = total > 0 ? Math.round(completed / total * 100) : 0;

    const card = document.getElementById('stageHeaderCard');
    card.innerHTML = `
        <div class="card-header"><h2>${escapeHtml(stageName)}</h2><span class="badge badge-primary">${completed}/${total} 已完成</span></div>
        <div class="card-body">
            <div style="display:flex;justify-content:space-between;margin-bottom:var(--spacing-1)">
                <span>任务进度</span><span>${pct}%</span>
            </div>
            <div class="progress-bar"><div class="progress-bar-fill ${pct === 100 ? 'success' : ''}" style="width:${pct}%"></div></div>
        </div>
    `;
}

// ============ 筛选 + 搜索工具栏 (D6.3) ============

const TASK_STATUS_FILTERS = [
    { value: '', label: '全部' },
    { value: 'not_started', label: '未开始' },
    { value: 'in_progress', label: '进行中' },
    { value: 'paused', label: '暂停' },
    { value: 'pending_inspection', label: '待验收' },
    { value: 'in_rework', label: '整改中' },
    { value: 'completed', label: '已完成' },
];

function renderToolbar() {
    const card = document.getElementById('taskToolbarCard');
    const chips = TASK_STATUS_FILTERS.map(f =>
        `<button class="filter-chip ${_filterStatus === f.value ? 'active' : ''}" onclick="setFilterStatus('${f.value}')">${f.label}</button>`
    ).join('');

    card.innerHTML = `
        <div class="card-body" style="padding:var(--spacing-3) var(--spacing-4)">
            <div class="toolbar-row">
                <div class="filter-chips">${chips}</div>
                <input type="text" class="search-box" id="taskSearchInput" placeholder="搜索任务名称或负责人..." value="${escapeHtml(_searchKeyword)}" oninput="setSearchKeyword(this.value)">
            </div>
        </div>
    `;
}

function setFilterStatus(status) {
    _filterStatus = status;
    renderToolbar();
    renderTaskList();
}

function setSearchKeyword(kw) {
    _searchKeyword = kw;
    renderTaskList();
}

// ============ 获取筛选后的任务 ============

function getFilteredTasks() {
    let list = _allTasks;

    if (_filterStatus) {
        list = list.filter(t => t.status === _filterStatus);
    }

    if (_searchKeyword) {
        const kw = _searchKeyword.toLowerCase();
        list = list.filter(t =>
            (t.name && t.name.toLowerCase().includes(kw)) ||
            (t.responsible_person && t.responsible_person.toLowerCase().includes(kw))
        );
    }

    return list;
}

// ============ 任务列表 ============

function renderTaskList() {
    const card = document.getElementById('taskListCard');
    const list = getFilteredTasks();

    if (list.length === 0) {
        card.innerHTML = `
            <div class="card-header"><h2>任务列表</h2></div>
            <div class="card-body"><div class="empty-state-enhanced"><div class="empty-icon">${_allTasks.length > 0 ? '🔍' : '📋'}</div><div class="empty-title">${_allTasks.length > 0 ? '没有匹配的任务' : '暂无任务'}</div><div class="empty-desc">${_allTasks.length > 0 ? '尝试调整筛选条件' : '任务将在设置装修阶段后自动生成'}</div></div></div>
        `;
        return;
    }

    const rows = list.map((t, i) => {
        const actions = renderTaskActions(t);
        const milestone = t.is_milestone ? '<span class="badge badge-warning" style="margin-left:4px">里程碑</span>' : '';
        const riskBadge = t.risk_level === 'high' ? '<span class="badge badge-danger btn-sm">高风险</span>' : '';
        const skipBadge = t.is_skip ? '<span class="badge badge-secondary">已跳过</span>' : '';
        // D8.11: 资源统计徽章
        const imgBadge = t.image_count > 0 ? `<span style="font-size:11px;color:var(--color-info)">📷 ${t.image_count}</span>` : '';
        const evtBadge = t.event_count > 0 ? `<span style="font-size:11px;color:var(--color-primary)">📋 ${t.event_count}</span>` : '';
        const expBadge = t.expense_amount > 0 ? `<span style="font-size:11px;color:var(--color-warning)">💰 ¥${Number(t.expense_amount).toLocaleString()}</span>` : '';
        const resourceBadges = [imgBadge, evtBadge, expBadge].filter(Boolean).join(' ');
        return `
            <tr>
                <td>${i + 1}</td>
                <td>
                    <strong>${escapeHtml(t.name)}</strong>${milestone}
                    <div style="font-size:12px;color:var(--color-text-secondary);margin-top:2px">
                        ${t.responsible_person ? '负责人: ' + escapeHtml(t.responsible_person) : ''}
                        ${t.planned_start ? ' | 计划: ' + formatDate(t.planned_start) : ''}
                    </div>
                    ${resourceBadges ? `<div style="margin-top:2px;display:flex;gap:8px">${resourceBadges}</div>` : ''}
                </td>
                <td>${statusBadge(t.status)} ${riskBadge} ${skipBadge}</td>
                <td class="action-cell">${actions}</td>
            </tr>
        `;
    }).join('');

    card.innerHTML = `
        <div class="card-header"><h2>任务列表</h2><span style="color:var(--color-text-secondary);font-size:var(--font-size-sm)">显示 ${list.length} / ${_allTasks.length} 个任务</span></div>
        <div class="card-body">
            <table>
                <thead>
                    <tr>
                        <th style="width:50px">序号</th>
                        <th>任务名称</th>
                        <th style="width:120px">状态</th>
                        <th style="width:260px">操作</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>
    `;
}

// ============ 任务操作按钮 ============

function renderTaskActions(task) {
    const s = task.status;
    const taskId = task.id;

    if (task.is_skip) return '<span style="color:var(--color-text-secondary)">-</span>';

    const btn = (label, cls, onclick) => `<button class="btn ${cls} btn-sm" onclick="${onclick}" style="margin:2px">${label}</button>`;

    switch (s) {
        case 'not_started':
            return btn('启动', 'btn-primary', `handleStart('${taskId}')`) +
                   btn('详情', 'btn-outline', `showTaskDetail('${taskId}')`) +
                   btn('📖', 'btn-info', `showTaskKnowledge('${taskId}')`);
        case 'in_progress':
            return btn('暂停', 'btn-secondary', `handlePause('${taskId}')`) +
                   btn('提交验收', 'btn-success', `handleSubmit('${taskId}')`) +
                   btn('详情', 'btn-outline', `showTaskDetail('${taskId}')`) +
                   btn('📖', 'btn-info', `showTaskKnowledge('${taskId}')`);
        case 'paused':
            return btn('恢复', 'btn-primary', `handleResume('${taskId}')`) +
                   btn('详情', 'btn-outline', `showTaskDetail('${taskId}')`) +
                   btn('📖', 'btn-info', `showTaskKnowledge('${taskId}')`);
        case 'pending_inspection':
            return btn('验收检查', 'btn-warning', `handleChecklist('${taskId}')`) +
                   btn('详情', 'btn-outline', `showTaskDetail('${taskId}')`) +
                   btn('📖', 'btn-info', `showTaskKnowledge('${taskId}')`);
        case 'in_rework':
            return btn('重新提交', 'btn-success', `handleResubmit('${taskId}')`) +
                   btn('详情', 'btn-outline', `showTaskDetail('${taskId}')`);
        case 'completed':
            return btn('详情', 'btn-outline', `showTaskDetail('${taskId}')`) +
                   '<span style="color:var(--color-success);margin-left:4px">已完成</span>';
        default:
            return '-';
    }
}

// ============ 操作处理函数 ============

async function handleStart(taskId) {
    showLoading();
    const result = await API.startTask(taskId, { responsible_person: '业主' });
    hideLoading();
    if (result) {
        showSuccess('任务已启动');
        await loadStageTasks();
    } else {
        showError('启动任务失败，请重试');
    }
}

async function handlePause(taskId) {
    const result = await showInputDialog('暂停任务', '请输入暂停原因', '例如：等待材料到场');
    if (!result) return;
    showLoading();
    const res = await API.pauseTask(taskId, { pause_reason: result.value });
    hideLoading();
    if (res) {
        showSuccess('任务已暂停');
        await loadStageTasks();
    }
}

async function handleResume(taskId) {
    showLoading();
    const result = await API.resumeTask(taskId, {});
    hideLoading();
    if (result) {
        showSuccess('任务已恢复');
        await loadStageTasks();
    } else {
        showError('恢复任务失败，请重试');
    }
}

async function handleSubmit(taskId) {
    const result = await showInputDialog('提交验收', '请输入执行摘要', '描述本次任务完成情况');
    if (!result) return;
    showLoading();
    const res = await API.submitTask(taskId, { execution_summary: result.value });
    hideLoading();
    if (res) {
        showSuccess('已提交验收');
        await loadStageTasks();
    }
}

async function handleResubmit(taskId) {
    const result = await showInputDialog('整改重新提交', '请输入整改执行摘要', '描述本次整改完成情况');
    if (!result) return;
    showLoading();
    const res = await API.resubmitTask(taskId, { execution_summary: result.value });
    hideLoading();
    if (res) {
        showSuccess('已重新提交验收');
        await loadStageTasks();
    }
}

function handleChecklist(taskId) {
    window.location.href = `/pages/checklist.html?task_id=${taskId}&project_id=${_projectId}&stage_id=${_stageId}`;
}

// ============ D8.11: 任务详情弹窗（含执行记录+验收提醒） ============

async function showTaskDetail(taskId) {
    let modal = document.getElementById('taskDetailModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'taskDetailModal';
        document.body.appendChild(modal);
    }

    modal.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) this.parentElement.innerHTML=''">
            <div class="modal" style="max-width:650px">
                <div class="modal-header">
                    <h3>📋 任务详情</h3>
                    <button class="modal-close" onclick="this.parentElement.parentElement.parentElement.innerHTML=''">×</button>
                </div>
                <div class="modal-body"><p style="color:var(--color-text-secondary)">加载中...</p></div>
            </div>
        </div>
    `;

    const task = await API.getTask(taskId).catch(() => null);
    if (!task) {
        modal.innerHTML = `
            <div class="modal-overlay" onclick="if(event.target===this) this.parentElement.innerHTML=''">
                <div class="modal" style="max-width:650px">
                    <div class="modal-header"><h3>📋 任务详情</h3><button class="modal-close" onclick="this.parentElement.parentElement.parentElement.innerHTML=''">×</button></div>
                    <div class="modal-body"><p style="color:var(--color-text-secondary)">加载失败</p></div>
                </div>
            </div>
        `;
        return;
    }

    // 基本信息段
    const statusHtml = statusBadge(task.status);
    const responsible = task.responsible_person ? escapeHtml(task.responsible_person) : '未指定';
    const plannedStart = task.planned_start ? formatDate(task.planned_start) : '-';
    const plannedEnd = task.planned_end ? formatDate(task.planned_end) : '-';
    const completedAt = task.completed_at ? formatDate(task.completed_at) : null;
    const acceptanceStatus = task.acceptance_status ? `<span class="badge badge-success">验收通过</span>` : (task.status === 'pending_inspection' ? '<span class="badge badge-warning">待验收</span>' : '');

    // 资源统计
    const imgCount = task.image_count || 0;
    const evtCount = task.event_count || 0;
    const expAmount = task.expense_amount || 0;
    const logCount = task.log_count || 0;

    // 执行记录（事件列表）
    const execRecords = task.execution_records || [];
    const recordsHtml = execRecords.length > 0 ? execRecords.map(r => {
        const evtTime = r.event_time ? formatDate(r.event_time) : '-';
        const imgs = r.img_count > 0 ? `📷 ${r.img_count}` : '';
        const exp = r.exp_amount > 0 ? `💰 ¥${Number(r.exp_amount).toLocaleString()}` : '';
        const badges = [imgs, exp].filter(Boolean).join(' ');
        return `
            <div style="display:flex;align-items:flex-start;gap:8px;padding:8px 0;border-bottom:1px solid var(--color-border)">
                <span style="color:var(--color-primary);font-size:14px;flex-shrink:0">📋</span>
                <div style="flex:1;min-width:0">
                    <div style="font-weight:600;font-size:var(--font-size-sm)">${escapeHtml(r.title || '未命名事件')}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">
                        ${evtTime} · ${escapeHtml(r.event_type || '')} ${badges ? ' · ' + badges : ''}
                    </div>
                </div>
            </div>
        `;
    }).join('') : '<p style="color:var(--color-text-secondary);text-align:center;padding:var(--spacing-3)">暂无执行记录</p>';

    // 验收提醒（pending_inspection 任务）
    let inspectionHtml = '';
    if (task.status === 'pending_inspection') {
        const knList = task.related_knowledge || [];
        const tipsHtml = knList.length > 0 ? knList.slice(0, 3).map(n => `
            <div style="padding:4px 0;font-size:var(--font-size-xs)">
                <span style="color:${n.risk === '高' ? 'var(--color-error)' : n.risk === '中' ? 'var(--color-warning)' : 'var(--color-success)'}">●</span>
                ${escapeHtml(n.title)}
            </div>
        `).join('') : '<p style="color:var(--color-text-secondary);font-size:var(--font-size-xs)">暂无验收知识提醒</p>';

        inspectionHtml = `
            <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-warning)10;border-left:3px solid var(--color-warning);border-radius:0 6px 6px 0">
                <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-1);color:var(--color-warning)">⚠️ 验收提醒</div>
                ${task.acceptance_criteria ? `<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-bottom:var(--spacing-2)"><strong>验收标准：</strong>${escapeHtml(task.acceptance_criteria)}</div>` : ''}
                ${tipsHtml}
                <div style="margin-top:var(--spacing-2)">
                    <a href="/pages/checklist.html?task_id=${taskId}&project_id=${_projectId}&stage_id=${_stageId}" class="btn btn-warning btn-sm">前往验收</a>
                </div>
            </div>
        `;
    }

    // 关联知识快捷入口
    const knCount = (task.related_knowledge || []).length;
    const knEntry = knCount > 0 ? `<button class="btn btn-info btn-sm" style="margin-left:4px" onclick="showTaskKnowledge('${taskId}')">📖 ${knCount}条相关知识</button>` : '';

    modal.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) this.parentElement.innerHTML=''">
            <div class="modal" style="max-width:650px">
                <div class="modal-header">
                    <h3>📋 ${escapeHtml(task.name)}</h3>
                    <button class="modal-close" onclick="this.parentElement.parentElement.parentElement.innerHTML=''">×</button>
                </div>
                <div class="modal-body">
                    <!-- D9.4: 分层1 — 核心状态（是否完成？） -->
                    <div class="task-detail-section">
                        <div class="task-status-highlight" style="background:var(--${task.status === 'completed' ? 'status-completed' : task.status === 'in_progress' ? 'status-processing' : task.status === 'pending_inspection' ? 'status-pending' : 'color-bg-secondary'});color:var(--${task.status === 'completed' ? 'status-completed' : task.status === 'in_progress' ? 'status-processing' : task.status === 'pending_inspection' ? 'status-pending' : 'color-text'})">
                            ${statusHtml} ${acceptanceStatus}
                        </div>
                        <div style="margin-top:var(--spacing-3);display:grid;grid-template-columns:1fr 1fr 1fr;gap:var(--spacing-3)">
                            <div><span style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">负责人</span><div style="font-weight:600">${responsible}</div></div>
                            <div><span style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">计划开始</span><div style="font-weight:500">${plannedStart}</div></div>
                            <div><span style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">计划完成</span><div style="font-weight:500">${plannedEnd}</div></div>
                        </div>
                        ${completedAt ? '<div style="margin-top:var(--spacing-2);font-size:var(--font-size-sm);color:var(--color-success);font-weight:600">✅ 完成时间：' + completedAt + '</div>' : ''}
                    </div>

                    <!-- D9.4: 分层2 — 资源统计 -->
                    <div class="task-detail-section">
                        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:var(--spacing-2);text-align:center">
                            <div class="stat-card" style="cursor:pointer;padding:var(--spacing-2)" onclick="window.location.href='/pages/gallery.html?id=${_projectId}&task_id=${taskId}'">
                                <div style="font-size:var(--font-size-lg)">📷</div>
                                <div style="font-weight:700;font-size:var(--font-size-sm)">${imgCount}</div>
                                <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">图片</div>
                            </div>
                            <div class="stat-card" style="padding:var(--spacing-2)">
                                <div style="font-size:var(--font-size-lg)">📋</div>
                                <div style="font-weight:700;font-size:var(--font-size-sm)">${evtCount}</div>
                                <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">事件</div>
                            </div>
                            <div class="stat-card" style="padding:var(--spacing-2)">
                                <div style="font-size:var(--font-size-lg)">💰</div>
                                <div style="font-weight:700;font-size:var(--font-size-sm)">¥${Number(expAmount).toLocaleString()}</div>
                                <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">费用</div>
                            </div>
                            <div class="stat-card" style="padding:var(--spacing-2)">
                                <div style="font-size:var(--font-size-lg)">📝</div>
                                <div style="font-weight:700;font-size:var(--font-size-sm)">${logCount}</div>
                                <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">日志</div>
                            </div>
                        </div>
                    </div>

                    <!-- D9.4: 分层3 — 执行记录 -->
                    <div class="task-detail-section">
                        <div class="task-detail-section-title">📝 执行记录</div>
                        ${recordsHtml}
                    </div>

    ${inspectionHtml}
    ${knEntry ? '<div style="margin-top:var(--spacing-3)">' + knEntry + '</div>' : ''}

                    <!-- D9.4: 分层4 — 完成检查 -->
                    <div class="task-detail-section">
                        ${renderCompletionChecklist(task)}
                        ${renderCompletionConfirm(task)}
                    </div>
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="this.parentElement.parentElement.parentElement.parentElement.innerHTML=''">关闭</button>
                </div>
            </div>
        </div>
    `;
}

// ============ D8.10: 任务相关知识 ============

async function showTaskKnowledge(taskId) {
    // 创建或复用模态容器
    let modal = document.getElementById('taskKnowledgeModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'taskKnowledgeModal';
        document.body.appendChild(modal);
    }

    modal.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) this.parentElement.innerHTML=''">
            <div class="modal" style="max-width:500px">
                <div class="modal-header">
                    <h3>📖 任务相关知识</h3>
                    <button class="modal-close" onclick="this.parentElement.parentElement.parentElement.innerHTML=''">×</button>
                </div>
                <div class="modal-body">
                    <p style="color:var(--color-text-secondary)">加载中...</p>
                </div>
            </div>
        </div>
    `;

    const task = await API.getTask(taskId).catch(() => null);
    if (!task) {
        modal.innerHTML = `
            <div class="modal-overlay" onclick="if(event.target===this) this.parentElement.innerHTML=''">
                <div class="modal" style="max-width:500px">
                    <div class="modal-header"><h3>📖 任务相关知识</h3><button class="modal-close" onclick="this.parentElement.parentElement.parentElement.innerHTML=''">×</button></div>
                    <div class="modal-body"><p style="color:var(--color-text-secondary)">加载失败</p></div>
                </div>
            </div>
        `;
        return;
    }

    const knList = task.related_knowledge || [];
    const knHtml = knList.length > 0 ? knList.map(n => `
        <div style="padding:8px 0;border-bottom:1px solid var(--color-border)">
            <div style="display:flex;align-items:flex-start;gap:6px">
                <span style="color:${n.risk === '高' ? 'var(--color-error)' : n.risk === '中' ? 'var(--color-warning)' : 'var(--color-success)'}">${n.risk === '高' ? '🔴' : n.risk === '中' ? '🟡' : '🟢'}</span>
                <div style="flex:1">
                    <div style="font-weight:600">${escapeHtml(n.title)}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">
                        ${escapeHtml(n.category || '')} ${n.source_level ? '· 可信度 ' + n.source_level : ''}
                        ${n.question_tags && n.question_tags.length > 0 ? ' · ' + n.question_tags.map(t => escapeHtml(t)).join('、') : ''}
                    </div>
                </div>
            </div>
        </div>
    `).join('') : '<p style="color:var(--color-text-secondary);text-align:center">暂无相关知识</p>';

    modal.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) this.parentElement.innerHTML=''">
            <div class="modal" style="max-width:500px">
                <div class="modal-header">
                    <h3>📖 ${escapeHtml(task.name)} — 相关知识</h3>
                    <button class="modal-close" onclick="this.parentElement.parentElement.parentElement.innerHTML=''">×</button>
                </div>
                <div class="modal-body">
                    ${task.acceptance_criteria ? `<div style="margin-bottom:var(--spacing-3);padding:var(--spacing-2);background:var(--color-bg-secondary);border-radius:6px;font-size:var(--font-size-sm)"><strong>验收标准：</strong>${escapeHtml(task.acceptance_criteria)}</div>` : ''}
                    ${knHtml}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="this.parentElement.parentElement.parentElement.parentElement.innerHTML=''">关闭</button>
                </div>
            </div>
        </div>
    `;
}

// ============ D8.12: 任务完成检查清单 ============

function renderCompletionChecklist(task) {
    const checklist = task.completion_checklist || [];
    if (checklist.length === 0) return '';

    const items = checklist.map((item, i) => {
        const riskColor = item.risk === '高' ? 'var(--color-error)' : item.risk === '中' ? 'var(--color-warning)' : 'var(--color-success)';
        return `
            <div style="display:flex;align-items:flex-start;gap:8px;padding:6px 0">
                <input type="checkbox" id="checklist_${i}" style="margin-top:3px;flex-shrink:0">
                <div style="flex:1;min-width:0">
                    <label for="checklist_${i}" style="font-size:var(--font-size-sm);cursor:pointer;font-weight:600">${escapeHtml(item.item)}</label>
                    ${item.source_title ? `<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">来源：${escapeHtml(item.source_title)} <span style="color:${riskColor}">[${item.risk || ''}风险]</span></div>` : ''}
                </div>
            </div>
        `;
    }).join('');

    return `
        <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-bg-secondary);border-radius:8px">
            <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2);color:var(--color-primary)">
                ✅ 完成检查清单
            </div>
            <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-bottom:var(--spacing-2)">
                完成任务前请逐项确认：
            </div>
            ${items}
        </div>
    `;
}

// ============ D9.2: 任务完成确认区域 ============

function renderCompletionConfirm(task) {
    // 仅展示，不修改数据库
    var isCompleted = task.status === 'completed';
    var hasImages = (task.image_count || 0) > 0;
    var hasEvents = (task.event_count || 0) > 0;
    var hasExpense = (task.expense_amount || 0) > 0;
    var needInspection = task.status === 'pending_inspection' || (task.acceptance_criteria && !task.acceptance_status && task.status === 'completed');

    function checkItem(label, ok, hint) {
        var icon = ok ? '✅' : '⬜';
        var color = ok ? 'var(--color-success)' : 'var(--color-text-secondary)';
        return '<div style="display:flex;align-items:center;gap:var(--spacing-2);padding:var(--spacing-1) 0">'
            + '<span style="font-size:16px">' + icon + '</span>'
            + '<span style="color:' + color + '">' + escapeHtml(label) + '</span>'
            + (hint ? '<span style="color:var(--color-text-secondary);font-size:var(--font-size-xs);margin-left:auto">' + escapeHtml(hint) + '</span>' : '')
            + '</div>';
    }

    return `
    <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-bg-secondary);border-radius:8px">
        <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2);color:var(--color-primary)">
            🔍 完成确认
        </div>
        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-bottom:var(--spacing-2)">
            以下为任务完成状态展示（仅供参考，不修改数据）：
        </div>
        ${checkItem('任务已完成', isCompleted, isCompleted ? '已完成' : '未完成')}
        ${checkItem('已上传照片', hasImages, hasImages ? (task.image_count + ' 张') : '无照片')}
        ${checkItem('已记录费用', hasExpense, hasExpense ? '¥' + Number(task.expense_amount).toLocaleString() : '无费用')}
        ${checkItem('需要验收', needInspection, needInspection ? '待验收' : (task.acceptance_status ? '已通过' : '无需验收'))}
    </div>
    `;
}
