/**
 * issue.js - 问题闭环页逻辑（D6.5 增强：详情弹窗 + 状态时间线）
 * 对应页面：pages/issue.html
 * 职责：Issue列表 + 筛选 + 状态流转操作 + 新建问题 + 详情弹窗 + 时间线
 * URL参数：?id=xxx 或 ?project_id=xxx
 * Issue状态流转：pending → in_rework → pending_review → closed
 */

let _projectId = null;

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    _projectId = getQueryParam('project_id') || getQueryParam('id');
    if (!_projectId) {
        document.getElementById('app').innerHTML =
            '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">缺少项目参数</div><div class="empty-desc">请从首页或项目详情进入</div><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }
    buildBreadcrumb();
    await loadIssues();
});

function buildBreadcrumb() {
    renderBreadcrumb([
        { label: '首页', href: '/pages/index.html' },
        { label: '问题管理', href: `/pages/issue.html?id=${_projectId}` },
    ]);
}

async function loadIssues(filters = {}) {
    showLoading();
    try {
        const data = await API.getIssues(_projectId, filters);
        hideLoading();
        if (data) {
            renderFilterBar(filters);
            renderIssueList(data.list || [], data.total || 0);
        } else {
            hideLoading();
            renderFilterBar(filters);
            renderIssueList([], 0);
        }
    } catch (err) {
        hideLoading();
        document.getElementById('app').innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">加载失败</div><div class="empty-desc">请检查网络后重试</div><button class="btn btn-outline" onclick="loadIssues()">重新加载</button></div>';
    }
}

// ============ 筛选栏 ============

function renderFilterBar(filters) {
    const bar = document.getElementById('filterBar');
    const currentStatus = filters.status || '';

    const statusOptions = [
        { value: '', label: '全部' },
        { value: 'pending', label: '待处理' },
        { value: 'in_rework', label: '整改中' },
        { value: 'pending_review', label: '待复核' },
        { value: 'closed', label: '已关闭' },
    ];

    const btns = statusOptions.map(opt =>
        `<button class="btn ${currentStatus === opt.value ? 'btn-primary' : 'btn-outline'} btn-sm" onclick="filterByStatus('${opt.value}')">${opt.label}</button>`
    ).join('');

    bar.innerHTML = `
        <div style="display:flex;align-items:center;gap:var(--spacing-2);flex-wrap:wrap">
            <span style="font-size:14px;color:var(--color-text-secondary)">状态：</span>
            ${btns}
            <span style="margin-left:auto">
                <button class="btn btn-success btn-sm" onclick="showCreateForm()">+ 新建问题</button>
            </span>
        </div>
    `;
}

function filterByStatus(status) {
    loadIssues(status ? { status } : {});
}

// ============ Issue 列表 ============

const SEVERITY_MAP = { urgent: '紧急', severe: '严重', normal: '普通', minor: '轻微' };
const SEVERITY_STYLE = { urgent: 'badge-danger', severe: 'badge-danger', normal: 'badge-warning', minor: 'badge-default' };
const TYPE_MAP = { inspection: '验收', construction: '施工', contract: '合同', material: '材料', legacy: '遗留' };

function renderIssueList(issues, total) {
    const card = document.getElementById('issueListCard');

    if (issues.length === 0) {
        card.innerHTML = `
            <div class="card-header"><h2>问题列表</h2><span style="color:var(--color-text-secondary);font-size:var(--font-size-sm)">共 0 条</span></div>
            <div class="card-body"><div class="empty-state-enhanced"><div class="empty-icon">🔍</div><div class="empty-title">暂无问题记录</div><div class="empty-desc">装修过程中发现问题可在此记录和追踪</div><button class="btn btn-primary" onclick="showCreateForm()">+ 新建问题</button></div></div>
        `;
        return;
    }

    const rows = issues.map((iss, i) => {
        const actions = renderIssueActions(iss);
        return `
            <tr>
                <td>${i + 1}</td>
                <td>
                    <strong>${escapeHtml(iss.title)}</strong>
                    <div style="font-size:12px;color:var(--color-text-secondary);margin-top:2px">${escapeHtml(iss.description || '').substring(0, 60)}${iss.description && iss.description.length > 60 ? '...' : ''}</div>
                </td>
                <td><span class="badge ${SEVERITY_STYLE[iss.severity] || 'badge-default'}">${SEVERITY_MAP[iss.severity] || iss.severity}</span></td>
                <td>${TYPE_MAP[iss.issue_type] || iss.issue_type}</td>
                <td>${statusBadge(iss.status)}</td>
                <td style="font-size:12px">${formatDateTime(iss.created_at)}</td>
                <td class="action-cell">
                    <button class="btn btn-outline btn-sm" onclick="showIssueDetail('${iss.id}')" style="margin:2px">详情</button>
                    <button class="btn btn-outline btn-sm" onclick="showIssueKnowledge('${iss.id}')" style="margin:2px" title="相关知识">📖</button>
                    ${actions}
                </td>
            </tr>
        `;
    }).join('');

    card.innerHTML = `
        <div class="card-header"><h2>问题列表</h2><span style="color:var(--color-text-secondary);font-size:var(--font-size-sm)">共 ${total} 条</span></div>
        <div class="card-body">
            <table>
                <thead>
                    <tr>
                        <th style="width:50px">序号</th>
                        <th>标题</th>
                        <th style="width:70px">严重度</th>
                        <th style="width:70px">类型</th>
                        <th style="width:80px">状态</th>
                        <th style="width:130px">创建时间</th>
                        <th style="width:280px">操作</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>
    `;
}

// ============ Issue 操作按钮 ============

function renderIssueActions(iss) {
    const s = iss.status;
    const id = iss.id;
    const btn = (label, cls, onclick) => `<button class="btn ${cls} btn-sm" onclick="${onclick}" style="margin:2px">${label}</button>`;

    switch (s) {
        case 'pending':
            return btn('指派整改', 'btn-primary', `handleAssign('${id}')`);
        case 'in_rework':
            return btn('提交复核', 'btn-warning', `handleSubmitReview('${id}')`);
        case 'pending_review':
            return btn('通过', 'btn-success', `handleApprove('${id}')`) +
                   btn('驳回', 'btn-danger', `handleReject('${id}')`);
        case 'closed':
            return '<span style="color:var(--color-success)">已关闭</span>';
        default:
            return '-';
    }
}

// ============ Issue 详情弹窗 (D6.5) ============

async function showIssueDetail(issueId) {
    const modal = document.getElementById('issueDetailModal');
    modal.style.display = 'flex';
    modal.className = 'modal-overlay';
    modal.innerHTML = `
        <div class="modal">
            <div class="modal-header">
                <h3>问题详情</h3>
                <button class="modal-close" onclick="closeIssueDetail()">&times;</button>
            </div>
            <div class="modal-body" id="issueDetailBody">
                <p style="color:var(--color-text-secondary);text-align:center">加载中...</p>
            </div>
        </div>
    `;

    const detail = await API.getIssue(issueId);
    if (!detail) {
        document.getElementById('issueDetailBody').innerHTML =
            '<div class="empty-state"><p>加载失败</p></div>';
        return;
    }

    _renderIssueDetailBody(detail);
}

function _renderIssueDetailBody(issue) {
    const body = document.getElementById('issueDetailBody');

    // 状态时间线 (D6.5)
    const STATUS_FLOW = [
        { key: 'created', label: '创建', status: 'always' },
        { key: 'pending', label: '待处理', status: 'pending' },
        { key: 'in_rework', label: '整改中', status: 'in_rework' },
        { key: 'pending_review', label: '待复核', status: 'pending_review' },
        { key: 'closed', label: '已关闭', status: 'closed' },
    ];

    const currentIdx = STATUS_FLOW.findIndex(s => s.status === issue.status);
    const timelineItems = STATUS_FLOW.map((s, i) => {
        const isDone = s.status === 'always' || (currentIdx >= 0 && i <= currentIdx);
        const isCurrent = i === currentIdx;
        const cls = isDone ? 'done' : (isCurrent ? '' : 'pending');
        const time = _getStatusTime(issue, s.key);
        return `
            <div class="issue-tl-item ${cls}">
                <div style="font-weight:${isCurrent ? '600' : '400'}">${s.label}</div>
                ${time ? `<div style="font-size:12px;color:var(--color-text-secondary)">${formatDateTime(time)}</div>` : ''}
            </div>
        `;
    }).join('');

    body.innerHTML = `
        <div class="info-grid" style="margin-bottom:var(--spacing-4)">
            <div class="info-item">
                <div class="info-label">标题</div>
                <div class="info-value">${escapeHtml(issue.title)}</div>
            </div>
            <div class="info-item">
                <div class="info-label">状态</div>
                <div class="info-value">${statusBadge(issue.status)}</div>
            </div>
            <div class="info-item">
                <div class="info-label">严重度</div>
                <div class="info-value"><span class="badge ${SEVERITY_STYLE[issue.severity] || 'badge-default'}">${SEVERITY_MAP[issue.severity] || issue.severity}</span></div>
            </div>
            <div class="info-item">
                <div class="info-label">类型</div>
                <div class="info-value">${TYPE_MAP[issue.issue_type] || issue.issue_type}</div>
            </div>
            <div class="info-item">
                <div class="info-label">发现人</div>
                <div class="info-value">${escapeHtml(issue.discovered_by || '-')}</div>
            </div>
            <div class="info-item">
                <div class="info-label">创建时间</div>
                <div class="info-value">${formatDateTime(issue.created_at)}</div>
            </div>
        </div>
        ${issue.description ? `<div style="margin-bottom:var(--spacing-4)"><div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-bottom:var(--spacing-1)">描述</div><div>${escapeHtml(issue.description)}</div></div>` : ''}
        ${issue.rectification_plan ? `<div style="margin-bottom:var(--spacing-4)"><div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-bottom:var(--spacing-1)">整改计划</div><div>${escapeHtml(issue.rectification_plan)}</div></div>` : ''}
        ${issue.responsible_person ? `<div style="margin-bottom:var(--spacing-4)"><div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-bottom:var(--spacing-1)">整改负责人</div><div>${escapeHtml(issue.responsible_person)}</div></div>` : ''}
        <div style="margin-top:var(--spacing-4)">
            <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-bottom:var(--spacing-3)">状态时间线</div>
            <div class="issue-timeline">${timelineItems}</div>
        </div>
        ${_renderIssueKnowledgeSection(issue)}
    `;
}

function _renderIssueKnowledgeSection(issue) {
    const knList = issue.related_knowledge || [];
    if (knList.length === 0) return '';
    const knHtml = knList.map(n => `
        <div style="padding:8px 0;border-bottom:1px solid var(--color-border)">
            <div style="display:flex;align-items:flex-start;gap:6px">
                <span>${n.risk === '高' ? '🔴' : n.risk === '中' ? '🟡' : '🟢'}</span>
                <div style="flex:1">
                    <div style="font-weight:600">${escapeHtml(n.title)}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">
                        ${escapeHtml(n.category || '')} ${n.source_level ? '· 可信度 ' + n.source_level : ''}
                        ${n.question_tags && n.question_tags.length > 0 ? ' · ' + n.question_tags.map(t => escapeHtml(t)).join('、') : ''}
                    </div>
                </div>
            </div>
        </div>
    `).join('');
    return `
        <div style="margin-top:var(--spacing-4)">
            <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-bottom:var(--spacing-3)">📖 相关知识（可能原因与处理建议）</div>
            ${knHtml}
        </div>
    `;
}

function _getStatusTime(issue, stage) {
    const map = {
        created: issue.created_at,
        pending: issue.created_at,
        in_rework: issue.assigned_at || issue.in_rework_at,
        pending_review: issue.submitted_at || issue.pending_review_at,
        closed: issue.closed_at,
    };
    return map[stage] || null;
}

function closeIssueDetail() {
    const modal = document.getElementById('issueDetailModal');
    modal.style.display = 'none';
    modal.innerHTML = '';
}

// ============ 操作处理 ============

async function handleAssign(issueId) {
    const result = await showInputDialog('指派整改', '请输入整改计划', '描述整改方案和措施', '请输入整改负责人', '例如：张师傅');
    if (!result) return;
    showLoading();
    const res = await API.assignIssue(issueId, { rectification_plan: result.value, responsible_person: result.value2 });
    hideLoading();
    if (res) { showSuccess('已指派整改'); await loadIssues(); }
}

async function handleSubmitReview(issueId) {
    const result = await showInputDialog('提交复核', '请输入提交说明', '描述整改完成情况');
    if (!result) return;
    showLoading();
    const res = await API.submitIssueReview(issueId, { content: result.value, operator: '业主' });
    hideLoading();
    if (res) { showSuccess('已提交复核'); await loadIssues(); }
}

async function handleApprove(issueId) {
    showLoading();
    const result = await API.approveIssue(issueId, { operator: '业主' });
    hideLoading();
    if (result) { showSuccess('Issue 已关闭'); await loadIssues(); }
}

async function handleReject(issueId) {
    const result = await showInputDialog('驳回整改', '请输入驳回说明', '描述驳回原因和要求');
    if (!result) return;
    showLoading();
    const res = await API.rejectIssue(issueId, { content: result.value, operator: '业主' });
    hideLoading();
    if (res) { showSuccess('已驳回，退回整改'); await loadIssues(); }
}

// ============ 新建 Issue 表单 ============

function showCreateForm() {
    const card = document.getElementById('createFormCard');
    card.style.display = 'block';
    card.innerHTML = `
        <div class="card-header"><h2>新建问题</h2><button class="btn btn-outline btn-sm" onclick="hideCreateForm()">取消</button></div>
        <div class="card-body">
            <div class="form-section">
                <div class="form-row">
                    <div class="form-group" style="flex:1">
                        <label class="form-label">标题 <span style="color:var(--color-danger)">*</span></label>
                        <input type="text" id="issueTitle" class="form-input" placeholder="问题标题">
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group" style="flex:1">
                        <label class="form-label">描述</label>
                        <textarea id="issueDesc" class="form-input" rows="3" placeholder="问题描述"></textarea>
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label class="form-label">类型 <span style="color:var(--color-danger)">*</span></label>
                        <select id="issueType" class="form-input" style="width:150px">
                            <option value="inspection">验收问题</option>
                            <option value="construction">施工问题</option>
                            <option value="contract">合同问题</option>
                            <option value="material">材料问题</option>
                            <option value="legacy">遗留问题</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label class="form-label">严重度</label>
                        <select id="issueSeverity" class="form-input" style="width:150px">
                            <option value="normal">普通</option>
                            <option value="minor">轻微</option>
                            <option value="severe">严重</option>
                            <option value="urgent">紧急</option>
                        </select>
                    </div>
                </div>
                <div style="margin-top:var(--spacing-3)">
                    <button class="btn btn-primary" onclick="createIssueForm()">提交</button>
                </div>
            </div>
        </div>
    `;
}

function hideCreateForm() {
    document.getElementById('createFormCard').style.display = 'none';
}

async function createIssueForm() {
    const title = document.getElementById('issueTitle').value.trim();
    if (!title) { showError('请填写标题'); return; }

    const data = {
        title,
        description: document.getElementById('issueDesc').value.trim() || null,
        issue_type: document.getElementById('issueType').value,
        severity: document.getElementById('issueSeverity').value,
        discovered_by: '业主',
    };

    showLoading();
    const result = await API.createIssue(_projectId, data);
    hideLoading();
    if (result) {
        showSuccess('问题已创建');
        hideCreateForm();
        await loadIssues();
    }
}

// ============ D8.10: 问题相关知识 ============

async function showIssueKnowledge(issueId) {
    let modal = document.getElementById('issueKnowledgeModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'issueKnowledgeModal';
        document.body.appendChild(modal);
    }

    modal.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) this.parentElement.innerHTML=''">
            <div class="modal" style="max-width:500px">
                <div class="modal-header">
                    <h3>📖 相关装修知识</h3>
                    <button class="modal-close" onclick="this.parentElement.parentElement.parentElement.innerHTML=''">×</button>
                </div>
                <div class="modal-body">
                    <p style="color:var(--color-text-secondary)">加载中...</p>
                </div>
            </div>
        </div>
    `;

    const issue = await API.getIssue(issueId).catch(() => null);
    if (!issue) {
        modal.innerHTML = `
            <div class="modal-overlay" onclick="if(event.target===this) this.parentElement.innerHTML=''">
                <div class="modal" style="max-width:500px">
                    <div class="modal-header"><h3>📖 相关装修知识</h3><button class="modal-close" onclick="this.parentElement.parentElement.parentElement.innerHTML=''">×</button></div>
                    <div class="modal-body"><p style="color:var(--color-text-secondary)">加载失败</p></div>
                </div>
            </div>
        `;
        return;
    }

    const knList = issue.related_knowledge || [];
    const knHtml = knList.length > 0 ? knList.map(n => `
        <div style="padding:8px 0;border-bottom:1px solid var(--color-border)">
            <div style="display:flex;align-items:flex-start;gap:6px">
                <span>${n.risk === '高' ? '🔴' : n.risk === '中' ? '🟡' : '🟢'}</span>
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
                    <h3>📖 ${escapeHtml(issue.title)} — 相关知识</h3>
                    <button class="modal-close" onclick="this.parentElement.parentElement.parentElement.innerHTML=''">×</button>
                </div>
                <div class="modal-body">
                    ${issue.description ? `<div style="margin-bottom:var(--spacing-3);padding:var(--spacing-2);background:var(--color-bg-secondary);border-radius:6px;font-size:var(--font-size-sm)"><strong>问题描述：</strong>${escapeHtml(issue.description)}</div>` : ''}
                    ${knHtml}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="this.parentElement.parentElement.parentElement.parentElement.innerHTML=''">关闭</button>
                </div>
            </div>
        </div>
    `;
}
