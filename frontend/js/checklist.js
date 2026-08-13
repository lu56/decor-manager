/**
 * checklist.js - 验收检查页逻辑（D6.4 增强：全选通过 + 未填提醒 + 确认弹窗 + 结果统计）
 * 对应页面：pages/checklist.html
 * 职责：检查项逐项选择结果 + 批量操作 + 提交校验 + 结果统计 + 历史记录
 * URL参数：?task_id=xxx&project_id=xxx&stage_id=xxx
 */

let _taskId = null;
let _projectId = null;
let _stageId = null;

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    _taskId = getQueryParam('task_id');
    _projectId = getQueryParam('project_id');
    _stageId = getQueryParam('stage_id');
    if (!_taskId) {
        document.getElementById('app').innerHTML =
            '<div class="empty-state"><div class="empty-icon">⚠️</div><p>缺少任务ID参数</p><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }
    await loadChecklistPage();
});

async function loadChecklistPage() {
    const app = document.getElementById('app');
    showLoading();

    try {
        const [task, checklistData] = await Promise.all([
            API.getTask(_taskId),
            API.getChecklists(_taskId),
        ]);
        hideLoading();

        if (!task) {
            app.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><p>任务不存在或加载失败</p></div>';
            return;
        }

        buildBreadcrumb(task);
        renderTaskInfo(task, checklistData);
        renderChecklistItems(task, checklistData);
        await loadHistory();
    } catch (err) {
        hideLoading();
        app.innerHTML = `<div class="empty-state"><div class="empty-icon">⚠️</div><p>加载异常：${escapeHtml(err.message)}</p></div>`;
    }
}

// ============ 面包屑 ============

function buildBreadcrumb(task) {
    renderBreadcrumb([
        { label: '首页', href: '/pages/index.html' },
        { label: '任务详情', href: `/pages/plan.html?stage_id=${_stageId}&project_id=${_projectId}` },
        { label: escapeHtml(task.name || '验收检查') },
    ]);
}

// ============ 任务信息 ============

function renderTaskInfo(task, checklistData) {
    const card = document.getElementById('taskInfoCard');
    const round = checklistData ? checklistData.next_check_round || 1 : 1;
    card.innerHTML = `
        <div class="card-header"><h2>验收检查</h2>${statusBadge(task.status)}</div>
        <div class="card-body">
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">任务名称</div>
                    <div class="info-value">${escapeHtml(task.name)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">当前状态</div>
                    <div class="info-value">${statusBadge(task.status)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">验收轮次</div>
                    <div class="info-value">第 ${round} 轮</div>
                </div>
                <div class="info-item">
                    <div class="info-label">负责人</div>
                    <div class="info-value">${escapeHtml(task.responsible_person || '-')}</div>
                </div>
            </div>
        </div>
    `;
}

// ============ 检查项列表 (D6.4 增强) ============

function renderChecklistItems(task, checklistData) {
    const card = document.getElementById('checklistFormCard');
    const items = checklistData ? checklistData.items || [] : [];

    if (task.status !== 'pending_inspection' && task.status !== 'in_rework') {
        card.innerHTML = `
            <div class="card-header"><h2>检查项</h2></div>
            <div class="card-body">
                <div class="empty-state"><p>当前任务状态不允许提交验收检查（需待验收或整改中状态）</p></div>
            </div>
        `;
        return;
    }

    if (items.length === 0) {
        card.innerHTML = `
            <div class="card-header"><h2>检查项</h2></div>
            <div class="card-body">
                <div class="empty-state">
                    <p>该任务暂无检查项</p>
                    <button class="btn btn-primary" onclick="submitEmptyChecklist()" style="margin-top:12px">直接通过验收</button>
                </div>
            </div>
        `;
        return;
    }

    const rows = items.map((item, i) => {
        const templateId = item.checklist_template_id || item.id || '';
        return `
            <tr data-template-id="${escapeHtml(templateId)}">
                <td>${i + 1}</td>
                <td>${escapeHtml(item.name || item.check_item || `检查项 ${i + 1}`)}</td>
                <td>${escapeHtml(item.description || item.standard || '-')}</td>
                <td>
                    <div class="checklist-radio-group">
                        <label class="checklist-radio pass"><input type="radio" name="cl_${templateId}" value="pass" onchange="updateClStats()"> 通过</label>
                        <label class="checklist-radio fail"><input type="radio" name="cl_${templateId}" value="fail" onchange="updateClStats()"> 不通过</label>
                        <label class="checklist-radio na"><input type="radio" name="cl_${templateId}" value="not_applicable" onchange="updateClStats()"> 不适用</label>
                    </div>
                </td>
                <td><input type="text" class="input-sm" data-remark="${escapeHtml(templateId)}" placeholder="备注" style="width:120px"></td>
            </tr>
        `;
    }).join('');

    card.innerHTML = `
        <div class="card-header">
            <h2>检查项</h2>
            <span style="color:var(--color-text-secondary);font-size:var(--font-size-sm)">共 ${items.length} 项</span>
        </div>
        <div class="card-body">
            <div class="cl-stat-bar" id="clStatBar">
                <div class="cl-stat-item"><span class="cl-stat-num" id="clStatPass" style="color:var(--color-success)">0</span> 通过</div>
                <div class="cl-stat-item"><span class="cl-stat-num" id="clStatFail" style="color:var(--color-danger)">0</span> 不通过</div>
                <div class="cl-stat-item"><span class="cl-stat-num" id="clStatNA" style="color:var(--color-text-secondary)">0</span> 不适用</div>
                <div class="cl-stat-item"><span class="cl-stat-num" id="clStatUnfilled" style="color:var(--color-warning)">${items.length}</span> 未填写</div>
            </div>
            <div style="margin-bottom:var(--spacing-4)">
                <button class="btn btn-success btn-sm" onclick="selectAllPass()">全选通过</button>
                <button class="btn btn-outline btn-sm" onclick="clearAllSelection()" style="margin-left:4px">清空选择</button>
            </div>
            <table>
                <thead>
                    <tr>
                        <th style="width:50px">序号</th>
                        <th>检查项</th>
                        <th>标准</th>
                        <th style="width:240px">结果</th>
                        <th style="width:140px">备注</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
            <div style="margin-top:var(--spacing-4);display:flex;align-items:center;gap:var(--spacing-3)">
                <label style="font-size:14px">检查人：<input type="text" id="checkedBy" class="input-sm" value="业主" style="width:100px"></label>
                <button class="btn btn-primary" onclick="submitChecklistForm()">提交验收</button>
            </div>
        </div>
    `;
    updateClStats();
}

// ============ 统计实时更新 (D6.4) ============

function updateClStats() {
    const rows = document.querySelectorAll('#checklistFormCard tbody tr[data-template-id]');
    let pass = 0, fail = 0, na = 0, unfilled = 0;
    const total = rows.length;

    rows.forEach(row => {
        const radios = row.querySelectorAll('input[type="radio"]');
        let selected = null;
        radios.forEach(r => { if (r.checked) selected = r.value; });
        if (selected === 'pass') pass++;
        else if (selected === 'fail') fail++;
        else if (selected === 'not_applicable') na++;
        else unfilled++;
    });

    const elPass = document.getElementById('clStatPass');
    const elFail = document.getElementById('clStatFail');
    const elNA = document.getElementById('clStatNA');
    const elUnfilled = document.getElementById('clStatUnfilled');
    if (elPass) elPass.textContent = pass;
    if (elFail) elFail.textContent = fail;
    if (elNA) elNA.textContent = na;
    if (elUnfilled) elUnfilled.textContent = unfilled;
}

// ============ 批量操作 (D6.4) ============

function selectAllPass() {
    const rows = document.querySelectorAll('#checklistFormCard tbody tr[data-template-id]');
    rows.forEach(row => {
        const radios = row.querySelectorAll('input[type="radio"]');
        radios.forEach(r => {
            if (r.value === 'pass') { r.checked = true; }
        });
    });
    updateClStats();
    showSuccess('已全选通过');
}

function clearAllSelection() {
    const radios = document.querySelectorAll('#checklistFormCard input[type="radio"]');
    radios.forEach(r => { r.checked = false; });
    updateClStats();
}

// ============ 提交验收 (D6.4 增强：确认弹窗 + 未填提醒) ============

async function submitChecklistForm() {
    const checkedBy = document.getElementById('checkedBy');
    if (!checkedBy || !checkedBy.value.trim()) {
        showError('请填写检查人');
        return;
    }

    const rows = document.querySelectorAll('#checklistFormCard tbody tr[data-template-id]');
    const results = [];
    let unfilled = 0;

    rows.forEach(row => {
        const templateId = row.getAttribute('data-template-id');
        const radios = row.querySelectorAll(`input[type="radio"]`);
        let selected = null;
        radios.forEach(r => { if (r.checked) selected = r.value; });

        if (!selected) {
            unfilled++;
            return;
        }

        const remark = row.querySelector(`input[data-remark="${templateId}"]`);
        results.push({
            checklist_template_id: templateId,
            result: selected,
            remark: remark ? remark.value.trim() : null,
        });
    });

    // D6.4: 未填写检查项提醒
    if (unfilled > 0) {
        const proceed = confirm(`还有 ${unfilled} 项未填写检查结果，未填写项将不提交。确定继续吗？`);
        if (!proceed) return;
    }

    // D6.4: 提交前确认弹窗
    const passCount = results.filter(r => r.result === 'pass').length;
    const failCount = results.filter(r => r.result === 'fail').length;
    const confirmMsg = `即将提交验收：\n通过：${passCount} 项\n不通过：${failCount} 项\n确定提交吗？`;
    if (!confirm(confirmMsg)) return;

    showLoading();
    const result = await API.submitChecklists(_taskId, {
        checked_by: checkedBy.value.trim(),
        results: results,
    });
    hideLoading();

    if (result) {
        if (result.verification_result === 'pass') {
            showSuccess('验收通过！任务已完成');
        } else {
            showSuccess('验收未通过，已自动创建 Issue');
        }
        await loadChecklistPage();
    }
}

async function submitEmptyChecklist() {
    if (!confirm('该任务无检查项，确认直接通过验收吗？')) return;
    showLoading();
    const result = await API.submitChecklists(_taskId, {
        checked_by: '业主',
        results: [],
    });
    hideLoading();
    if (result) {
        showSuccess('验收通过！任务已完成');
        await loadChecklistPage();
    }
}

// ============ 验收历史 ============

async function loadHistory() {
    const card = document.getElementById('historyCard');
    if (!_taskId) { card.innerHTML = ''; return; }

    try {
        const data = await API.getChecklistHistory(_taskId);
        const list = data ? data.list || [] : [];

        if (list.length === 0) {
            card.innerHTML = `
                <div class="card-header"><h2>验收历史</h2></div>
                <div class="card-body"><div class="empty-state"><p>暂无验收记录</p></div></div>
            `;
            return;
        }

        const rows = list.map((h, i) => `
            <tr>
                <td>${i + 1}</td>
                <td>第 ${h.check_round || i + 1} 轮</td>
                <td>${escapeHtml(h.checked_by || '-')}</td>
                <td>${h.result === 'pass' ? '<span class="badge badge-success">通过</span>' : '<span class="badge badge-danger">未通过</span>'}</td>
                <td>${formatDateTime(h.created_at || h.checked_at)}</td>
            </tr>
        `).join('');

        card.innerHTML = `
            <div class="card-header"><h2>验收历史</h2><span style="color:var(--color-text-secondary);font-size:var(--font-size-sm)">${list.length} 条记录</span></div>
            <div class="card-body">
                <table>
                    <thead>
                        <tr><th>序号</th><th>轮次</th><th>检查人</th><th>结果</th><th>时间</th></tr>
                    </thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
        `;
    } catch (e) {
        card.innerHTML = `<div class="card-header"><h2>验收历史</h2></div><div class="card-body"><p style="color:var(--color-text-secondary)">加载失败</p></div>`;
    }
}
