/**
 * project_detail.js - 项目详情页逻辑（D6.2 增强 + D8.5.3 驾驶舱 + D8.7 风险分析 + D8.8 整改闭环）
 * 对应页面：pages/project_detail.html
 * 职责：项目基础信息、房屋信息、资源驾驶舱、风险分析、整改闭环、进度统计、阶段时间轴、当前阶段、阶段列表
 */

let _projectId = null;

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    _projectId = getQueryParam('id');
    if (!_projectId) {
        document.getElementById('app').innerHTML =
            '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">缺少项目ID参数</div><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }
    await loadProjectDetail();
});

async function loadProjectDetail() {
    const app = document.getElementById('app');
    showLoading();

    try {
        const data = await API.getProject(_projectId);
        hideLoading();

        if (!data) {
            app.innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">项目不存在或加载失败</div><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
            return;
        }

        buildBreadcrumb(data);
        renderProjectInfo(data);
        renderHouseInfo(data);
        // D9.1: 装修路线导航卡片（置于顶部最显眼位置）
        await renderStageNavigationCard();
        await renderResourceCockpit();
        await renderRiskAnalysisCard();
        renderProgress(data);
        await renderTimeline();
        renderCurrentStage(data);
        await loadStageList();
        // D8.9: 装修进度总览 + 待办提醒 + 时间线
        await renderProgressSummary();
        await renderTodoReminder();
        await renderRenovationTimeline();
        // D8.10: 装修知识推荐
        await renderKnowledgeRecommendation();
        // D8.12: 阶段注意事项
        await renderStageTips();
        // D8.13: 装修档案汇总
        await renderArchiveSummaryCard();
        // D9.2: 装修日记时间线
        await renderDiaryTimeline();
        // D9.3: 装修总结报告入口
        await renderArchiveReportCard();
    } catch (err) {
        hideLoading();
        app.innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">加载异常</div><div class="empty-desc">页面数据加载失败，请刷新重试</div><button class="btn btn-primary" onclick="location.reload()">刷新页面</button></div>';
    }
}

// ============ 面包屑 ============

function buildBreadcrumb(project) {
    renderBreadcrumb([
        { label: '首页', href: '/pages/index.html' },
        { label: escapeHtml(project.name) },
    ]);
}

// ============ 项目信息 Card ============

function renderProjectInfo(p) {
    const card = document.getElementById('projectInfoCard');
    card.innerHTML = `
        <div class="card-header"><h2>项目信息</h2><div style="display:flex;gap:var(--spacing-2)">${statusBadge(p.status)}<a href="/pages/archive.html?id=${p.id}" class="btn btn-outline btn-sm">📁 装修档案</a><a href="/pages/gallery.html?id=${p.id}" class="btn btn-outline btn-sm">🖼️ 图片浏览</a><a href="/pages/event.html?id=${p.id}" class="btn btn-outline btn-sm">📋 事件档案</a><a href="/pages/material.html?id=${p.id}" class="btn btn-outline btn-sm">🧱 材料档案</a><a href="/pages/expense.html?id=${p.id}" class="btn btn-outline btn-sm">💰 费用档案</a></div></div>
        <div class="card-body">
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">项目名称</div>
                    <div class="info-value">${escapeHtml(p.name)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">装修类型</div>
                    <div class="info-value">${renoTypeText(p.renovation_type)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">装修目标</div>
                    <div class="info-value">${escapeHtml(p.renovation_goal || '未设置')}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">总预算</div>
                    <div class="info-value">${p.budget_total ? '¥' + Number(p.budget_total).toLocaleString() : '未设置'}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">计划开工</div>
                    <div class="info-value">${formatDate(p.start_date)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">计划完工</div>
                    <div class="info-value">${formatDate(p.expected_end_date)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">创建时间</div>
                    <div class="info-value">${formatDateTime(p.created_at)}</div>
                </div>
            </div>
        </div>
    `;
}

// ============ 房屋信息 Card ============

function renderHouseInfo(p) {
    const hi = p.house_info || {};
    const card = document.getElementById('houseInfoCard');
    card.innerHTML = `
        <div class="card-header"><h2>房屋信息</h2></div>
        <div class="card-body">
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">小区</div>
                    <div class="info-value">${escapeHtml(hi.community || '-')}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">楼栋</div>
                    <div class="info-value">${escapeHtml(hi.building || '-')}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">房号</div>
                    <div class="info-value">${escapeHtml(hi.room_no || '-')}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">户型</div>
                    <div class="info-value">${escapeHtml(hi.layout || '-')}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">建筑面积</div>
                    <div class="info-value">${hi.gross_area ? hi.gross_area + ' m²' : '-'}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">套内面积</div>
                    <div class="info-value">${hi.net_area ? hi.net_area + ' m²' : '-'}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">楼层</div>
                    <div class="info-value">${hi.floor || '-'}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">朝向</div>
                    <div class="info-value">${escapeHtml(hi.facing || '-')}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">交付状态</div>
                    <div class="info-value">${escapeHtml(hi.delivery_status || '-')}</div>
                </div>
            </div>
        </div>
    `;
}

// ============ 资源驾驶舱 Card (D8.5.3) ============

async function renderResourceCockpit() {
    const card = document.getElementById('resourceCockpitCard');
    if (!card) return;

    // D8.6: 使用 dashboard/stats API 获取驾驶舱汇总数据
    const [dashData, imgStats, evStats, matStats, expStats] = await Promise.all([
        API.getDashboardStats(_projectId).catch(() => null),
        API.getImageStats(_projectId).catch(() => null),
        API.getEventStats(_projectId).catch(() => null),
        API.getMaterialStats(_projectId).catch(() => null),
        API.getExpenseStats(_projectId).catch(() => null),
    ]);

    const imageCount = imgStats ? imgStats.total || 0 : 0;
    const eventCount = evStats ? evStats.total || 0 : 0;
    const materialCount = matStats ? matStats.total || 0 : 0;
    const materialAmount = matStats ? matStats.total_amount || 0 : 0;
    const expenseCount = expStats ? expStats.total || 0 : 0;
    const expenseAmount = expStats ? expStats.total_amount || 0 : 0;

    // D8.6 新增指标
    const dash = dashData || {};
    const issueRate = dash.issue_rate || 0;
    const checkRate = dash.check_rate || 0;
    const healthScore = dash.health_score || 0;
    const pendingIssueCount = (dash.issue_total || 0) - (dash.issue_closed || 0);

    // 健康度颜色
    const healthColor = healthScore > 80 ? 'var(--color-success)' :
                        healthScore >= 60 ? 'var(--color-warning)' : 'var(--color-error)';

    card.innerHTML = `
        <div class="card-header"><h2>资源驾驶舱</h2></div>
        <div class="card-body">
            <div class="stat-grid">
                <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/gallery.html?id=${_projectId}'">
                    <div class="stat-label">图片档案</div>
                    <div class="stat-value">${imageCount}</div>
                </div>
                <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/event.html?id=${_projectId}'">
                    <div class="stat-label">事件档案</div>
                    <div class="stat-value">${eventCount}</div>
                </div>
                <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/material.html?id=${_projectId}'">
                    <div class="stat-label">材料档案</div>
                    <div class="stat-value">${materialCount}</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:4px">
                        ¥${materialAmount.toLocaleString()}
                    </div>
                </div>
                <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/expense.html?id=${_projectId}'">
                    <div class="stat-label">费用档案</div>
                    <div class="stat-value">${expenseCount}</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:4px">
                        ¥${expenseAmount.toLocaleString()}
                    </div>
                </div>
                <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/issue.html?id=${_projectId}'">
                    <div class="stat-label">问题闭环率</div>
                    <div class="stat-value" style="color:${issueRate >= 80 ? 'var(--color-success)' : issueRate >= 60 ? 'var(--color-warning)' : 'var(--color-error)'}">${issueRate}%</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:4px">
                        ${dash.issue_closed || 0} / ${dash.issue_total || 0} 已闭环
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">验收通过率</div>
                    <div class="stat-value" style="color:var(--color-success)">${checkRate}%</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:4px">
                        ${dash.check_pass || 0} / ${dash.check_total || 0} 通过
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">项目健康度</div>
                    <div class="stat-value" style="color:${healthColor}">${healthScore}</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:4px">
                        ${healthScore > 80 ? '正常' : healthScore >= 60 ? '存在风险' : '高风险'}
                    </div>
                </div>
            </div>
            ${renderEventTrendMini(dash.event_by_month || {})}
        </div>
    `;
}

// ============ 项目进度 Card ============

function renderProgress(p) {
    const prog = p.progress || {};
    const stagePct = prog.stage_total > 0 ? Math.round(prog.stage_completed / prog.stage_total * 100) : 0;
    const taskPct = prog.task_total > 0 ? Math.round(prog.task_completed / prog.task_total * 100) : 0;

    const card = document.getElementById('progressCard');
    card.innerHTML = `
        <div class="card-header"><h2>项目进度</h2></div>
        <div class="card-body">
            <div class="stat-grid">
                <div class="stat-card">
                    <div class="stat-label">阶段完成</div>
                    <div class="stat-value">${prog.stage_completed || 0} / ${prog.stage_total || 0}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">任务完成</div>
                    <div class="stat-value">${prog.task_completed || 0} / ${prog.task_total || 0}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">任务完成率</div>
                    <div class="stat-value" style="color:var(--color-success)">${taskPct}%</div>
                </div>
                <div class="stat-card" id="issueStatCard">
                    <div class="stat-label">待处理 Issue</div>
                    <div class="stat-value" style="color:var(--color-warning)" id="issueStatValue">-</div>
                </div>
            </div>
            <div style="margin-bottom:var(--spacing-4)">
                <div style="display:flex;justify-content:space-between;margin-bottom:var(--spacing-1)">
                    <span>阶段进度</span><span>${stagePct}%</span>
                </div>
                <div class="progress-bar"><div class="progress-bar-fill ${stagePct === 100 ? 'success' : ''}" style="width:${stagePct}%"></div></div>
            </div>
            <div>
                <div style="display:flex;justify-content:space-between;margin-bottom:var(--spacing-1)">
                    <span>任务进度</span><span>${taskPct}%</span>
                </div>
                <div class="progress-bar"><div class="progress-bar-fill ${taskPct === 100 ? 'success' : ''}" style="width:${taskPct}%"></div></div>
            </div>
        </div>
    `;
    // 异步加载 Issue 统计（不阻塞主流程）
    loadIssueStat();
}

// ============ 阶段时间轴 Card (D6.2) ============

async function renderTimeline() {
    const card = document.getElementById('timelineCard');
    if (!card) return;

    const stages = await API.getStages(_projectId);
    if (!stages || !stages.list || stages.list.length === 0) {
        card.innerHTML = `
            <div class="card-header"><h2>阶段时间轴</h2></div>
            <div class="card-body"><p style="color:var(--color-text-secondary)">暂无阶段数据</p></div>
        `;
        return;
    }

    const nodes = stages.list.map((s, i) => {
        const dotClass = s.status === 'completed' ? 'tl-dot-done' :
                         s.status === 'in_progress' ? 'tl-dot-current' : 'tl-dot-pending';
        const lineClass = s.status === 'completed' ? 'tl-line-done' : 'tl-line-pending';
        const isLast = i === stages.list.length - 1;
        return `
            <div class="tl-node">
                <div class="tl-marker">
                    <div class="tl-dot ${dotClass}"></div>
                    ${!isLast ? `<div class="tl-line ${lineClass}"></div>` : ''}
                </div>
                <div class="tl-content">
                    <div class="tl-title">${escapeHtml(s.name)}</div>
                    <div class="tl-meta">${statusBadge(s.status)} ${s.task_completed || 0}/${s.task_total || 0} 任务</div>
                </div>
            </div>
        `;
    }).join('');

    card.innerHTML = `
        <div class="card-header"><h2>阶段时间轴</h2></div>
        <div class="card-body">
            <div class="timeline">${nodes}</div>
        </div>
    `;
}

// ============ 当前阶段 Card ============

function renderCurrentStage(p) {
    const card = document.getElementById('currentStageCard');
    const cs = p.current_stage;
    if (!cs) {
        card.innerHTML = `
            <div class="card-header"><h2>当前阶段</h2></div>
            <div class="card-body"><p style="color:var(--color-text-secondary)">暂无进行中的阶段</p></div>
        `;
        return;
    }
    card.innerHTML = `
        <div class="card-header"><h2>当前阶段</h2>${statusBadge(cs.status)}</div>
        <div class="card-body">
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">阶段名称</div>
                    <div class="info-value">${escapeHtml(cs.name)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">完成进度</div>
                    <div class="info-value">${cs.progress || 0}%</div>
                </div>
            </div>
            <div style="margin-top:var(--spacing-3)">
                <a href="/pages/plan.html?stage_id=${cs.id}&project_id=${_projectId}" class="btn btn-primary btn-sm">查看任务</a>
            </div>
        </div>
    `;
}

// ============ 阶段列表 Card ============

async function loadStageList() {
    const card = document.getElementById('stageListCard');

    const stages = await API.getStages(_projectId);
    if (!stages || !stages.list || stages.list.length === 0) {
        card.innerHTML = `
            <div class="card-header"><h2>阶段列表</h2></div>
            <div class="card-body"><div class="empty-state"><p>暂无阶段数据</p></div></div>
        `;
        return;
    }

    const rows = stages.list.map((s, i) => `
        <tr class="clickable" onclick="window.location.href='/pages/plan.html?stage_id=${s.id}&project_id=${_projectId}'">
            <td>${i + 1}</td>
            <td><strong>${escapeHtml(s.name)}</strong></td>
            <td>${statusBadge(s.status)}</td>
            <td>${s.task_completed || 0} / ${s.task_total || 0}</td>
            <td><a href="/pages/plan.html?stage_id=${s.id}&project_id=${_projectId}" class="btn btn-outline btn-sm">查看任务</a></td>
        </tr>
    `).join('');

    card.innerHTML = `
        <div class="card-header"><h2>阶段列表</h2><span style="color:var(--color-text-secondary);font-size:var(--font-size-sm)">共 ${stages.list.length} 个阶段</span></div>
        <div class="card-body">
            <table>
                <thead>
                    <tr>
                        <th>序号</th>
                        <th>阶段名称</th>
                        <th>状态</th>
                        <th>任务完成</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>
    `;
}

// ============ Issue 统计 (D6.2) ============

async function loadIssueStat() {
    const el = document.getElementById('issueStatValue');
    if (!el) return;
    try {
        const data = await API.getIssues(_projectId, {});
        const total = data ? data.total || 0 : 0;
        const pending = data && data.list
            ? data.list.filter(i => i.status === 'pending' || i.status === 'in_rework' || i.status === 'pending_review').length
            : 0;
        el.textContent = pending + ' / ' + total;
    } catch (e) {
        el.textContent = '0';
    }
}

// ============ 事件趋势迷你图（纯CSS，D8.6） ============

function renderEventTrendMini(byMonth) {
    const months = Object.keys(byMonth).sort();
    if (months.length === 0) return '';

    const maxCount = Math.max(...months.map(m => byMonth[m]), 1);
    const bars = months.map(m => {
        const count = byMonth[m];
        const pct = Math.round(count / maxCount * 100);
        const label = m.slice(5);
        return `
            <div style="display:flex;flex-direction:column;align-items:center;flex:1;min-width:24px">
                <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">${count}</div>
                <div style="width:16px;height:48px;background:var(--color-bg-secondary);border-radius:3px;position:relative;overflow:hidden;margin:2px 0">
                    <div style="position:absolute;bottom:0;width:100%;height:${pct}%;background:var(--color-primary);border-radius:3px"></div>
                </div>
                <div style="font-size:10px;color:var(--color-text-secondary)">${label}</div>
            </div>
        `;
    }).join('');

    return `
        <div style="margin-top:var(--spacing-3);padding-top:var(--spacing-3);border-top:1px solid var(--color-border)">
            <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-bottom:var(--spacing-2)">事件月度趋势</div>
            <div style="display:flex;align-items:flex-end;justify-content:center;gap:6px">
                ${bars}
            </div>
        </div>
    `;
}

// ============ 风险分析卡片 (D8.7 + D8.8增强) ============

async function renderRiskAnalysisCard() {
    const container = document.getElementById('riskAnalysisCard');
    if (!container) return;

    const dash = await API.getDashboardStats(_projectId).catch(() => null);
    if (!dash) {
        container.innerHTML = '';
        return;
    }

    const riskLevel = dash.risk_level || 'normal';
    const riskReasons = dash.risk_reasons || [];
    const suggestions = dash.suggestions || [];
    const issueAnalysis = dash.issue_analysis || {};
    const automation = dash.automation || {};
    const responsibleAnalysis = dash.responsible_analysis || [];
    const operationSummary = dash.operation_summary || '';

    // 风险等级样式
    const riskStyle = {
        normal: { bg: 'var(--color-success)', bgLight: 'var(--color-success)15', label: '正常', icon: '✅' },
        attention: { bg: 'var(--color-warning)', bgLight: 'var(--color-warning)15', label: '需关注', icon: '⚠️' },
        high: { bg: 'var(--color-error)', bgLight: 'var(--color-error)15', label: '高风险', icon: '🔴' },
    }[riskLevel] || { bg: 'var(--color-success)', bgLight: 'var(--color-success)15', label: '正常', icon: '✅' };

    // 问题闭环分析
    const iaNew = issueAnalysis.new_count || 0;
    const iaClosed = issueAnalysis.closed_count || 0;
    const iaRemaining = issueAnalysis.remaining_count || 0;
    const iaAvgDays = issueAnalysis.avg_close_days || 0;
    const iaOverdue = issueAnalysis.overdue_count || 0;
    const sevDist = issueAnalysis.severity_distribution || {};
    const statusDist = issueAnalysis.status_distribution || {};

    // 自动化分析
    const autoCount = automation.auto_count || 0;
    const manualCount = automation.manual_count || 0;
    const autoCoverage = automation.auto_coverage || 0;

    // D8.8: 风险原因跳转联动
    const riskReasonLinks = {
        '存在未关闭问题，需要及时处理': `/pages/issue.html?id=${_projectId}`,
        '验收完成不足，请推进验收工作': `/pages/plan.html?project_id=${_projectId}`,
        '施工资料不足，请补充图片或事件记录': `/pages/gallery.html?id=${_projectId}`,
    };
    function getRiskLink(reason) {
        for (const [key, url] of Object.entries(riskReasonLinks)) {
            if (reason.includes(key.slice(0, 4))) return url;
        }
        return null;
    }

    // D8.8: 整改进度条
    const closePct = iaNew > 0 ? Math.round(iaClosed / iaNew * 100) : 100;

    container.innerHTML = `
        <div class="card-header"><h2>${riskStyle.icon} 风险分析</h2></div>
        <div class="card-body">
            <div class="stat-grid">
                <div class="stat-card" style="border-left:3px solid ${riskStyle.bg}">
                    <div class="stat-label">风险等级</div>
                    <div class="stat-value" style="color:${riskStyle.bg}">${riskStyle.label}</div>
                </div>
                <div class="stat-card" style="border-left:3px solid var(--color-primary)">
                    <div class="stat-label">问题闭环</div>
                    <div class="stat-value" style="font-size:var(--font-size-lg)">${iaClosed} / ${iaNew}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">
                        未闭环 ${iaRemaining} | 平均 ${iaAvgDays} 天
                    </div>
                </div>
                <div class="stat-card" style="border-left:3px solid var(--color-primary)">
                    <div class="stat-label">事件自动化</div>
                    <div class="stat-value" style="font-size:var(--font-size-lg)">${autoCoverage}%</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">
                        自动 ${autoCount} | 手动 ${manualCount}
                    </div>
                </div>
            </div>

            ${riskReasons.length > 0 ? `
                <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:${riskStyle.bgLight};border-radius:8px">
                    <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2)">风险原因</div>
                    ${riskReasons.map(r => {
                        const link = getRiskLink(r);
                        const linkHtml = link ? `<a href="${link}" style="margin-left:6px;font-size:var(--font-size-xs);color:var(--color-primary);text-decoration:none">查看 &rarr;</a>` : '';
                        return `<div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);padding:2px 0">• ${escapeHtml(r)}${linkHtml}</div>`;
                    }).join('')}
                </div>
            ` : ''}

            ${suggestions.length > 0 ? `
                <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-bg-secondary);border-radius:8px">
                    <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2)">运营建议</div>
                    ${suggestions.map(s => `<div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);padding:2px 0">💡 ${escapeHtml(s)}</div>`).join('')}
                </div>
            ` : ''}

            <!-- D8.8: 整改运营卡片 -->
            <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-bg-secondary);border-radius:8px">
                <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2)">整改状态</div>
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:var(--spacing-2)">
                    <span style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">${iaNew}个问题</span>
                    <span style="font-size:var(--font-size-sm);font-weight:600;color:var(--color-primary)">${closePct}%</span>
                </div>
                <div class="progress-bar" style="height:8px">
                    <div class="progress-bar-fill" style="width:${closePct}%;background:var(--color-success)"></div>
                </div>
                <div style="display:flex;gap:var(--spacing-3);margin-top:var(--spacing-2);font-size:var(--font-size-xs);color:var(--color-text-secondary)">
                    <span>已关闭 ${iaClosed}</span>
                    <span>处理中 ${iaRemaining}</span>
                    <span style="${iaOverdue > 0 ? 'color:var(--color-error);font-weight:600' : ''}">超期 ${iaOverdue}</span>
                    <span>平均 ${iaAvgDays} 天</span>
                </div>
            </div>

            <!-- D8.8: 严重等级分布 -->
            ${(sevDist.high || sevDist.medium || sevDist.low) ? `
                <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-bg-secondary);border-radius:8px">
                    <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2)">问题等级分布</div>
                    <div style="display:flex;gap:var(--spacing-2)">
                        <span style="padding:4px 10px;border-radius:12px;font-size:var(--font-size-xs);background:var(--color-error)20;color:var(--color-error)">高危 ${sevDist.high || 0}</span>
                        <span style="padding:4px 10px;border-radius:12px;font-size:var(--font-size-xs);background:var(--color-warning)20;color:var(--color-warning)">中等 ${sevDist.medium || 0}</span>
                        <span style="padding:4px 10px;border-radius:12px;font-size:var(--font-size-xs);background:var(--color-success)20;color:var(--color-success)">低级 ${sevDist.low || 0}</span>
                    </div>
                </div>
            ` : ''}

            <!-- D8.8: 责任人分析 -->
            ${responsibleAnalysis.length > 0 ? `
                <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-bg-secondary);border-radius:8px">
                    <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2)">责任人整改进度</div>
                    <table style="font-size:var(--font-size-sm)">
                        <thead><tr><th>责任人</th><th>总数</th><th>已闭环</th><th>未闭环</th><th>闭环率</th></tr></thead>
                        <tbody>
                            ${responsibleAnalysis.map(r => {
                                const pct = r.total > 0 ? Math.round(r.closed / r.total * 100) : 100;
                                return `<tr>
                                    <td>${escapeHtml(r.person)}</td>
                                    <td>${r.total}</td>
                                    <td>${r.closed}</td>
                                    <td>${r.remaining}</td>
                                    <td><span style="color:${pct >= 80 ? 'var(--color-success)' : 'var(--color-warning)'}">${pct}%</span></td>
                                </tr>`;
                            }).join('')}
                        </tbody>
                    </table>
                </div>
            ` : ''}

            <!-- D8.8: 运营摘要 -->
            ${operationSummary ? `
                <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-primary)10;border-radius:8px;border-left:3px solid var(--color-primary)">
                    <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-1)">运营摘要</div>
                    <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);line-height:1.6">${escapeHtml(operationSummary)}</div>
                </div>
            ` : ''}
        </div>
    `;
}

// ============ D8.9: 装修进度总览 Card ============

async function renderProgressSummary() {
    const container = document.getElementById('progressSummaryCard');
    if (!container) return;

    const dash = await API.getDashboardStats(_projectId).catch(() => null);
    if (!dash || !dash.progress_summary) {
        container.innerHTML = `
            <div class="card-header"><h2>🏠 装修进度总览</h2></div>
            <div class="card-body"><p style="color:var(--color-text-secondary)">暂无进度数据</p></div>
        `;
        return;
    }

    const ps = dash.progress_summary;
    const cs = ps.current_stage || {};
    const ts = ps.task_summary || {};
    const progress = ps.overall_progress || 0;

    const stageName = cs.name ? escapeHtml(cs.name) : '尚未开始';
    const stageStatus = cs.status === 'in_progress' ? '进行中' : cs.status === 'completed' ? '已完成' : '待开始';
    const stageColor = cs.status === 'in_progress' ? 'var(--color-warning)' : cs.status === 'completed' ? 'var(--color-success)' : 'var(--color-text-secondary)';
    const stageProgress = cs.task_total > 0 ? Math.round((cs.task_completed / cs.task_total) * 100) : 0;

    container.innerHTML = `
        <div class="card-header"><h2>🏠 装修进度总览</h2></div>
        <div class="card-body">
            <div class="stat-grid">
                <div class="stat-card" style="border-left:3px solid var(--color-primary)">
                    <div class="stat-label">当前阶段</div>
                    <div class="stat-value" style="font-size:var(--font-size-lg)">${stageName}</div>
                    <div style="font-size:var(--font-size-xs);color:${stageColor};margin-top:2px">${stageStatus}</div>
                </div>
                <div class="stat-card" style="border-left:3px solid var(--color-primary)">
                    <div class="stat-label">整体进度</div>
                    <div class="stat-value" style="color:var(--color-primary)">${progress}%</div>
                    <div style="margin-top:6px;height:6px;background:var(--color-bg);border-radius:3px;overflow:hidden">
                        <div style="width:${progress}%;height:100%;background:var(--color-primary);border-radius:3px"></div>
                    </div>
                </div>
                <div class="stat-card" style="border-left:3px solid var(--color-success)">
                    <div class="stat-label">已完成任务</div>
                    <div class="stat-value" style="color:var(--color-success)">${ts.completed || 0}</div>
                </div>
                <div class="stat-card" style="border-left:3px solid var(--color-warning)">
                    <div class="stat-label">待验收</div>
                    <div class="stat-value" style="color:var(--color-warning)">${ts.pending_inspection || 0}</div>
                </div>
            </div>
            ${cs.task_total > 0 ? `
                <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-bg-secondary);border-radius:8px">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:var(--spacing-2)">
                        <span style="font-size:var(--font-size-sm);font-weight:600">当前阶段进度</span>
                        <span style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">${cs.task_completed || 0}/${cs.task_total || 0} 任务</span>
                    </div>
                    <div class="progress-bar" style="height:8px">
                        <div class="progress-bar-fill" style="width:${stageProgress}%;background:${stageColor}"></div>
                    </div>
                </div>
            ` : ''}
        </div>
    `;
}

// ============ D8.9: 装修待办提醒 Card ============

async function renderTodoReminder() {
    const container = document.getElementById('todoReminderCard');
    if (!container) return;

    const dash = await API.getDashboardStats(_projectId).catch(() => null);
    if (!dash || !dash.progress_summary) {
        container.innerHTML = `
            <div class="card-header"><h2>📌 装修待办提醒</h2></div>
            <div class="card-body"><p style="color:var(--color-text-secondary)">暂无待办</p></div>
        `;
        return;
    }

    const todos = dash.progress_summary.todo || [];

    const itemsHtml = todos.length > 0 ? todos.map(t => {
        const iconMap = {
            overdue: '🔴', pending_inspection: '🔍', next_stage_prep: '📋',
            upcoming_start: '⏰', stale_update: '💤', need_records: '📎',
        };
        const colorMap = {
            overdue: 'var(--color-error)', pending_inspection: 'var(--color-warning)', next_stage_prep: 'var(--color-primary)',
            upcoming_start: 'var(--color-info)', stale_update: 'var(--color-text-secondary)', need_records: 'var(--color-warning)',
        };
        const icon = iconMap[t.type] || '📌';
        const color = colorMap[t.type] || 'var(--color-primary)';
        return `
            <div style="display:flex;align-items:flex-start;gap:10px;padding:10px 0;border-bottom:1px solid var(--color-border)">
                <span style="font-size:18px;flex-shrink:0">${icon}</span>
                <div style="flex:1;min-width:0">
                    <div style="font-weight:600;color:${color}">${escapeHtml(t.title)}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">${escapeHtml(t.detail)}</div>
                </div>
            </div>
        `;
    }).join('') : '<div style="text-align:center;color:var(--color-text-secondary);padding:var(--spacing-4)">✅ 暂无待办事项</div>';

    container.innerHTML = `
        <div class="card-header"><h2>📌 装修待办提醒</h2></div>
        <div class="card-body">${itemsHtml}</div>
    `;
}

// ============ D8.9: 装修时间线 Card ============

async function renderRenovationTimeline() {
    const container = document.getElementById('renovationTimelineCard');
    if (!container) return;

    const dash = await API.getDashboardStats(_projectId).catch(() => null);
    if (!dash || !dash.progress_summary || !dash.progress_summary.timeline || dash.progress_summary.timeline.length === 0) {
        container.innerHTML = `
            <div class="card-header"><h2>📅 装修时间线</h2></div>
            <div class="card-body"><p style="color:var(--color-text-secondary)">暂无时间线数据</p></div>
        `;
        return;
    }

    const timeline = dash.progress_summary.timeline;

    const rowsHtml = timeline.map(d => {
        const titles = (d.event_titles || []).map(t => escapeHtml(t)).join('、');
        return `
            <tr>
                <td style="font-weight:600;white-space:nowrap">${d.date}</td>
                <td>${d.event_count || 0}</td>
                <td style="max-width:300px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${titles}">${titles || '-'}</td>
                <td style="text-align:center">${d.img_count || 0}</td>
                <td style="text-align:right">¥${Number(d.exp_amount || 0).toLocaleString()}</td>
                <td style="text-align:center">${d.issue_count || 0}</td>
            </tr>
        `;
    }).join('');

    container.innerHTML = `
        <div class="card-header"><h2>📅 装修时间线</h2></div>
        <div class="card-body">
            <table>
                <thead>
                    <tr>
                        <th>日期</th>
                        <th>事件数</th>
                        <th>事件摘要</th>
                        <th>图片</th>
                        <th>费用</th>
                        <th>问题</th>
                    </tr>
                </thead>
                <tbody>${rowsHtml}</tbody>
            </table>
        </div>
    `;
}

// ============ D8.10: 装修知识推荐 Card ============

async function renderKnowledgeRecommendation() {
    const container = document.getElementById('knowledgeRecommendationCard');
    if (!container) return;

    const dash = await API.getDashboardStats(_projectId).catch(() => null);
    if (!dash || !dash.knowledge_recommendations) {
        container.innerHTML = `
            <div class="card-header"><h2>📖 装修知识推荐</h2></div>
            <div class="card-body"><p style="color:var(--color-text-secondary)">暂无知识推荐</p></div>
        `;
        return;
    }

    const kr = dash.knowledge_recommendations;

    // 阶段知识
    let stageHtml = '';
    if (kr.stage && kr.stage.recommendations && kr.stage.recommendations.length > 0) {
        const items = kr.stage.recommendations.map(n => `
            <div style="display:flex;align-items:flex-start;gap:8px;padding:8px 0;border-bottom:1px solid var(--color-border)">
                <span style="font-size:14px;flex-shrink:0;color:${n.risk === '高' ? 'var(--color-error)' : n.risk === '中' ? 'var(--color-warning)' : 'var(--color-success)'}">${n.risk === '高' ? '🔴' : n.risk === '中' ? '🟡' : '🟢'}</span>
                <div style="flex:1;min-width:0">
                    <div style="font-weight:600;font-size:var(--font-size-sm)">${escapeHtml(n.title)}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">
                        ${escapeHtml(n.category)} · ${n.source_level ? '可信度 ' + n.source_level : ''}
                        ${n.question_tags && n.question_tags.length > 0 ? ' · ' + n.question_tags.map(t => escapeHtml(t)).join('、') : ''}
                    </div>
                </div>
            </div>
        `).join('');

        stageHtml = `
            <div style="margin-bottom:var(--spacing-3)">
                <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2);color:var(--color-primary)">
                    🏗️ ${escapeHtml(kr.stage.stage_name)}阶段知识
                </div>
                ${items}
            </div>
        `;
    }

    // 任务知识
    let tasksHtml = '';
    if (kr.tasks && kr.tasks.length > 0) {
        const taskItems = kr.tasks.filter(t => t.related_knowledge && t.related_knowledge.length > 0).map(t => {
            const knItems = t.related_knowledge.map(n => `
                <div style="padding:4px 0;font-size:var(--font-size-xs)">
                    <span style="color:${n.risk === '高' ? 'var(--color-error)' : n.risk === '中' ? 'var(--color-warning)' : 'var(--color-success)'}">●</span>
                    ${escapeHtml(n.title)}
                </div>
            `).join('');
            return `
                <div style="margin-bottom:var(--spacing-2);padding:var(--spacing-2);background:var(--color-bg-secondary);border-radius:6px">
                    <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:4px">
                        ${t.task_status === 'pending_inspection' ? '🔍' : '🔨'} ${escapeHtml(t.task_name)}
                    </div>
                    ${knItems}
                </div>
            `;
        }).join('');

        if (taskItems) {
            tasksHtml = `
                <div style="margin-bottom:var(--spacing-3)">
                    <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2);color:var(--color-primary)">
                        📋 当前任务知识
                    </div>
                    ${taskItems}
                </div>
            `;
        }
    }

    // D8.11 验收提醒（增强：含资源统计+跳转）
    let inspectionHtml = '';
    if (kr.inspection && kr.inspection.length > 0) {
        const inspItems = kr.inspection.map(i => {
            const tips = (i.inspection_tips || []).map(n => `
                <div style="padding:4px 0;font-size:var(--font-size-xs)">
                    ✓ ${escapeHtml(n.title)}
                    <span style="color:var(--color-text-secondary);margin-left:4px">${n.risk ? '[' + n.risk + '风险]' : ''}</span>
                </div>
            `).join('');
            // D8.11: 资源统计
            const rs = i.resource_summary || {};
            const rsBadges = [
                rs.image_count > 0 ? `📷 ${rs.image_count}` : '',
                rs.event_count > 0 ? `📋 ${rs.event_count}` : '',
                rs.expense_amount > 0 ? `💰 ¥${Number(rs.expense_amount).toLocaleString()}` : '',
                rs.log_count > 0 ? `📝 ${rs.log_count}` : '',
            ].filter(Boolean).join(' · ');
            return `
                <div style="margin-bottom:var(--spacing-2);padding:var(--spacing-2);background:var(--color-warning)10;border-left:3px solid var(--color-warning);border-radius:0 6px 6px 0">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
                        <div style="font-size:var(--font-size-sm);font-weight:600">
                            🔍 ${escapeHtml(i.task_name)} — 验收前提醒
                        </div>
                        <a href="/pages/checklist.html?task_id=${i.task_id}&project_id=${_projectId}" class="btn btn-warning btn-sm" style="font-size:var(--font-size-xs)">前往验收</a>
                    </div>
                    ${rsBadges ? `<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-bottom:4px">${rsBadges}</div>` : ''}
                    ${tips || '<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">暂无验收知识提醒</div>'}
                </div>
            `;
        }).join('');

        inspectionHtml = `
            <div>
                <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2);color:var(--color-warning)">
                    ⚠️ 验收知识提醒
                </div>
                ${inspItems}
            </div>
        `;
    }

    if (!stageHtml && !tasksHtml && !inspectionHtml) {
        container.innerHTML = `
            <div class="card-header"><h2>📖 装修知识推荐</h2></div>
            <div class="card-body"><p style="color:var(--color-text-secondary)">当前阶段暂无知识推荐</p></div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="card-header"><h2>📖 装修知识推荐</h2></div>
        <div class="card-body">
            ${stageHtml}
            ${tasksHtml}
            ${inspectionHtml}
        </div>
    `;
}

// ============ D8.12: 阶段注意事项卡片 ============

async function renderStageTips() {
    // 创建容器（如果 HTML 中没有预设）
    let container = document.getElementById('stageTipsCard');
    if (!container) {
        container = document.createElement('div');
        container.id = 'stageTipsCard';
        container.className = 'card collapsible';
        const knCard = document.getElementById('knowledgeRecommendationCard');
        if (knCard && knCard.nextSibling) {
            knCard.parentNode.insertBefore(container, knCard.nextSibling);
        } else if (knCard) {
            knCard.parentNode.appendChild(container);
        }
    }

    const dash = await API.getDashboardStats(_projectId).catch(() => null);
    if (!dash) {
        container.innerHTML = '';
        return;
    }

    const stageTips = dash.stage_tips || [];
    const todayFocus = dash.today_focus || [];

    // 阶段注意事项
    let tipsHtml = '';
    if (stageTips.length > 0) {
        const tipsItems = stageTips.map(t => {
            const riskColor = t.risk === '高' ? 'var(--color-error)' : t.risk === '中' ? 'var(--color-warning)' : 'var(--color-success)';
            const riskIcon = t.risk === '高' ? '🔴' : t.risk === '中' ? '🟡' : '🟢';
            return `
                <div style="display:flex;align-items:flex-start;gap:8px;padding:8px 0;border-bottom:1px solid var(--color-border)">
                    <span style="font-size:14px;flex-shrink:0">${riskIcon}</span>
                    <div style="flex:1;min-width:0">
                        <div style="font-weight:600;font-size:var(--font-size-sm)">${escapeHtml(t.tip)}</div>
                        ${t.source_title ? `<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">来源：${escapeHtml(t.source_title)}</div>` : ''}
                    </div>
                </div>
            `;
        }).join('');
        tipsHtml = `
            <div style="margin-bottom:var(--spacing-3)">
                <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2);color:var(--color-primary)">
                    💡 阶段注意事项
                </div>
                ${tipsItems}
            </div>
        `;
    }

    // 今日装修关注
    let focusHtml = '';
    if (todayFocus.length > 0) {
        const focusIconMap = { overdue: '🔴', pending_inspection: '🔍', next_stage_prep: '📋', upcoming_start: '⏰', stale_update: '💤', need_records: '📎' };
        const focusColorMap = { overdue: 'var(--color-error)', pending_inspection: 'var(--color-warning)', next_stage_prep: 'var(--color-primary)', upcoming_start: 'var(--color-info)', stale_update: 'var(--color-text-secondary)', need_records: 'var(--color-warning)' };
        const focusItems = todayFocus.map(f => {
            const icon = focusIconMap[f.type] || '📌';
            const color = focusColorMap[f.type] || 'var(--color-primary)';
            return `
                <div style="display:flex;align-items:flex-start;gap:8px;padding:6px 0">
                    <span style="font-size:14px;flex-shrink:0">${icon}</span>
                    <div style="flex:1;min-width:0">
                        <div style="font-weight:600;font-size:var(--font-size-sm);color:${color}">${escapeHtml(f.title)}</div>
                        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">${escapeHtml(f.detail)}</div>
                    </div>
                </div>
            `;
        }).join('');
        focusHtml = `
            <div>
                <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2);color:var(--color-primary)">
                    📅 今日装修关注
                </div>
                ${focusItems}
            </div>
        `;
    }

    if (!tipsHtml && !focusHtml) {
        container.innerHTML = '';
        return;
    }

    container.innerHTML = `
        <div class="card-header"><h2>🎯 装修决策辅助</h2></div>
        <div class="card-body">
            ${tipsHtml}
            ${focusHtml}
        </div>
    `;
}

// ============ D8.13: 装修档案汇总卡片 ============

async function renderArchiveSummaryCard() {
    let container = document.getElementById('archiveSummaryCard');
    if (!container) {
        container = document.createElement('div');
        container.id = 'archiveSummaryCard';
        container.className = 'card collapsible collapsed';
        const prevCard = document.getElementById('stageTipsCard');
        if (prevCard && prevCard.nextSibling) {
            prevCard.parentNode.insertBefore(container, prevCard.nextSibling);
        } else if (prevCard) {
            prevCard.parentNode.appendChild(container);
        }
    }

    const dash = await API.getDashboardStats(_projectId).catch(() => null);
    if (!dash) {
        container.innerHTML = '';
        return;
    }

    const archive = dash.archive_summary;
    if (!archive) {
        container.innerHTML = '';
        return;
    }

    const duration = archive.duration || {};
    const progress = archive.progress || {};
    const resource = archive.resource || {};
    const issue = archive.issue || {};

    // 装修周期
    const days = duration.days || 0;
    const startDate = duration.start_date || '未开始';
    const endDate = duration.end_date || '进行中';

    // 进度
    const stageProgress = progress.stage_total > 0
        ? Math.round(progress.stage_completed / progress.stage_total * 100) : 0;
    const taskProgress = progress.task_total > 0
        ? Math.round(progress.task_completed / progress.task_total * 100) : 0;

    // 经验总结
    const summaryText = dash.archive_summary_text || [];
    const summaryHtml = summaryText.length > 0
        ? summaryText.map(s => `<div style="padding:6px 0;border-bottom:1px solid var(--color-border);font-size:var(--font-size-sm);line-height:1.6">${escapeHtml(s)}</div>`).join('')
        : '<div style="text-align:center;color:var(--color-text-secondary);padding:var(--spacing-2)">暂无经验总结</div>';

    container.innerHTML = `
        <div class="card-header"><h2>📦 装修档案汇总</h2></div>
        <div class="card-body">
            <!-- 装修周期 + 进度 -->
            <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:var(--spacing-2);margin-bottom:var(--spacing-3)">
                <div style="text-align:center">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">装修天数</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-primary)">${days}</div>
                </div>
                <div style="text-align:center">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">阶段完成</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700">${progress.stage_completed || 0}/${progress.stage_total || 0}</div>
                </div>
                <div style="text-align:center">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">任务完成</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700">${progress.task_completed || 0}/${progress.task_total || 0}</div>
                </div>
                <div style="text-align:center">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">问题闭环</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700">${issue.closed || 0}/${issue.total || 0}</div>
                </div>
            </div>

            <!-- 进度条 -->
            <div style="margin-bottom:var(--spacing-2)">
                <div style="display:flex;justify-content:space-between;font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-bottom:4px">
                    <span>阶段进度</span><span>${stageProgress}%</span>
                </div>
                <div style="height:6px;background:var(--color-bg);border-radius:3px;overflow:hidden">
                    <div style="width:${stageProgress}%;height:100%;background:var(--color-primary);border-radius:3px"></div>
                </div>
            </div>
            <div style="margin-bottom:var(--spacing-3)">
                <div style="display:flex;justify-content:space-between;font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-bottom:4px">
                    <span>任务进度</span><span>${taskProgress}%</span>
                </div>
                <div style="height:6px;background:var(--color-bg);border-radius:3px;overflow:hidden">
                    <div style="width:${taskProgress}%;height:100%;background:var(--color-success);border-radius:3px"></div>
                </div>
            </div>

            <!-- 资源统计 -->
            <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:var(--spacing-2);margin-bottom:var(--spacing-3)">
                <div style="text-align:center;padding:var(--spacing-2);background:var(--color-bg);border-radius:var(--radius-md)">
                    <div style="font-size:20px">📷</div>
                    <div style="font-weight:700;margin-top:2px">${resource.image_count || 0}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">照片</div>
                </div>
                <div style="text-align:center;padding:var(--spacing-2);background:var(--color-bg);border-radius:var(--radius-md)">
                    <div style="font-size:20px">📝</div>
                    <div style="font-weight:700;margin-top:2px">${resource.event_count || 0}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">事件</div>
                </div>
                <div style="text-align:center;padding:var(--spacing-2);background:var(--color-bg);border-radius:var(--radius-md)">
                    <div style="font-size:20px">💰</div>
                    <div style="font-weight:700;margin-top:2px">${resource.expense_count || 0}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">费用笔数</div>
                </div>
                <div style="text-align:center;padding:var(--spacing-2);background:var(--color-bg);border-radius:var(--radius-md)">
                    <div style="font-size:20px">💵</div>
                    <div style="font-weight:700;margin-top:2px">¥${(resource.expense_amount || 0).toLocaleString()}</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">费用总额</div>
                </div>
            </div>

            <!-- 经验总结 -->
            <div>
                <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-2);color:var(--color-primary)">
                    📝 装修经验总结
                </div>
                ${summaryHtml}
            </div>
        </div>
    `;
}

// ============ D9.1: 装修路线导航卡片 ============

async function renderStageNavigationCard() {
    let container = document.getElementById('stageNavCard');
    if (!container) {
        container = document.createElement('div');
        container.id = 'stageNavCard';
        container.className = 'card collapsible';
        const infoCard = document.getElementById('projectInfoCard');
        if (infoCard && infoCard.nextSibling) {
            infoCard.parentNode.insertBefore(container, infoCard.nextSibling);
        } else if (infoCard) {
            infoCard.parentNode.appendChild(container);
        }
    }

    const dash = await API.getDashboardStats(_projectId).catch(() => null);
    if (!dash || !dash.stage_navigation) {
        container.innerHTML = '';
        return;
    }

    const nav = dash.stage_navigation;
    const stages = nav.stages || [];
    if (stages.length === 0) {
        container.innerHTML = '';
        return;
    }

    const currentStage = nav.current_stage;
    const nextStage = nav.next_stage;

    // 阶段状态映射
    const statusIcon = { completed: '✅', in_progress: '🔵', pending: '⏳' };
    const statusLabel = { completed: '已完成', in_progress: '进行中', pending: '待开始' };
    const statusColor = { completed: 'var(--color-success)', in_progress: 'var(--color-primary)', pending: 'var(--color-text-secondary)' };

    // 阶段路线条
    const stagesHtml = stages.map(s => {
        const isCurrent = currentStage && s.id === currentStage.id;
        const icon = statusIcon[s.status] || '⏳';
        const color = statusColor[s.status] || 'var(--color-text-secondary)';
        const highlightStyle = isCurrent ? 'border:2px solid var(--color-primary);background:var(--color-primary)' : 'border:1px solid var(--color-border);background:var(--color-bg)';

        return `<div style="flex:1;text-align:center;min-width:70px;cursor:pointer" onclick="window.location.href='/pages/plan.html?stage_id=${s.id}&project_id=${_projectId}'" title="${escapeHtml(s.name)}">
            <div style="width:32px;height:32px;border-radius:50%;display:flex;align-items:center;justify-content:center;margin:0 auto 4px;${highlightStyle}">
                <span style="font-size:14px">${icon}</span>
            </div>
            <div style="font-size:var(--font-size-xs);font-weight:${isCurrent ? '700' : '400'};color:${color};line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${escapeHtml(s.name)}</div>
            ${isCurrent ? `<div style="font-size:10px;color:var(--color-primary);margin-top:1px">${s.progress || 0}%</div>` : ''}
        </div>`;
    }).join('');

    const connector = '<div style="position:absolute;top:16px;left:0;right:0;height:2px;background:var(--color-border);z-index:0"></div>';

    // 当前阶段详情 + 下一阶段准备事项
    let currentDetailHtml = '';
    if (currentStage) {
        currentDetailHtml = `
            <div style="display:flex;gap:var(--spacing-3);margin-bottom:var(--spacing-3);flex-wrap:wrap">
                <div style="flex:1;min-width:150px">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">当前阶段</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-primary)">${escapeHtml(currentStage.name)}</div>
                </div>
                <div style="flex:1;min-width:100px">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">阶段进度</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700">${currentStage.progress || 0}%</div>
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">${currentStage.task_completed || 0}/${currentStage.task_total || 0} 任务</div>
                </div>
                ${nextStage ? `
                <div style="flex:1;min-width:150px">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">下一阶段</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-warning)">${escapeHtml(nextStage.name)}</div>
                </div>
                ` : ''}
            </div>
        `;
    }

    // 下一阶段准备事项
    let prepareHtml = '';
    if (nextStage && nextStage.prepare_items && nextStage.prepare_items.length > 0) {
        const items = nextStage.prepare_items.map(p => {
            const itemLines = p.items.map(item =>
                `<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);padding:2px 0">• ${escapeHtml(item)}</div>`
            ).join('');
            return `<div style="margin-top:var(--spacing-1)">
                <div style="font-size:var(--font-size-xs);font-weight:600;color:var(--color-primary)">${escapeHtml(p.category)}</div>
                ${itemLines}
            </div>`;
        }).join('');

        prepareHtml = `
            <div style="margin-top:var(--spacing-2);padding:var(--spacing-2);background:var(--color-bg);border-radius:var(--radius-md);border-left:3px solid var(--color-warning)">
                <div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-1);color:var(--color-warning)">
                    📋 下一阶段「${escapeHtml(nextStage.name)}」提前准备
                </div>
                <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:var(--spacing-2)">
                    ${items}
                </div>
            </div>
        `;
    }

    container.innerHTML = `
        <div class="card-header"><h2>🗺️ 装修路线</h2></div>
        <div class="card-body">
            ${currentDetailHtml}
            <div style="position:relative;padding:var(--spacing-2) 0">
                ${connector}
                <div style="display:flex;gap:4px;position:relative;z-index:1;overflow-x:auto;padding-bottom:4px">
                    ${stagesHtml}
                </div>
            </div>
            ${prepareHtml}
        </div>
    `;
}

// ============ D9.2: 装修日记时间线 ============

async function renderDiaryTimeline() {
    // 复用 dashboard/stats 中的 timeline 数据（来自 progress_summary.timeline）
    var container = document.getElementById('diaryTimelineCard');
    if (!container) {
        container = document.createElement('div');
        container.id = 'diaryTimelineCard';
        container.className = 'card collapsible collapsed';
        // 插入到 stageListCard 之后
        var stageList = document.getElementById('stageListCard');
        if (stageList && stageList.nextSibling) {
            stageList.parentNode.insertBefore(container, stageList.nextSibling);
        } else if (stageList) {
            stageList.parentNode.appendChild(container);
        } else {
            document.getElementById('app').appendChild(container);
        }
    }

    try {
        var dash = await API.getDashboardStats(_projectId);
        var timeline = (dash.progress_summary && dash.progress_summary.timeline) || [];

        if (timeline.length === 0) {
            container.innerHTML = '<div class="card-header"><h2>📔 装修日记</h2></div><div class="card-body"><p style="color:var(--color-text-secondary);text-align:center;padding:var(--spacing-4)">暂无装修记录</p></div>';
            return;
        }

        // 按日期分组渲染
        var timelineHtml = timeline.map(function(day) {
            var date = day.date || '';
            var eventCount = day.event_count || 0;
            var eventTitles = day.event_titles || [];
            var imgCount = day.img_count || 0;
            var expAmount = day.exp_amount || 0;
            var issueCount = day.issue_count || 0;

            // 日期标题 + 统计徽章
            var badges = [];
            if (eventCount > 0) badges.push('📋 ' + eventCount + ' 事件');
            if (imgCount > 0) badges.push('📷 ' + imgCount + ' 张');
            if (expAmount > 0) badges.push('💰 ¥' + Number(expAmount).toLocaleString());
            if (issueCount > 0) badges.push('⚠️ ' + issueCount + ' 问题');

            var badgeHtml = badges.length > 0
                ? '<div style="display:flex;gap:var(--spacing-2);flex-wrap:wrap;margin-top:4px">' + badges.map(function(b) {
                    return '<span style="font-size:var(--font-size-xs);background:var(--color-bg);padding:2px 8px;border-radius:12px;color:var(--color-text-secondary)">' + b + '</span>';
                }).join('') + '</div>'
                : '';

            // 事件标题列表
            var titlesHtml = eventTitles.length > 0
                ? '<div style="margin-top:var(--spacing-1);padding-left:var(--spacing-2)">' + eventTitles.map(function(t) {
                    return '<div style="font-size:var(--font-size-sm);color:var(--color-text);padding:2px 0">• ' + escapeHtml(t) + '</div>';
                }).join('') + '</div>'
                : '';

            return '<div style="display:flex;gap:var(--spacing-3);padding:var(--spacing-3) 0;border-bottom:1px solid var(--color-border)">'
                + '<div style="flex-shrink:0;width:100px;text-align:right">'
                + '<div style="font-weight:600;font-size:var(--font-size-sm)">' + date + '</div>'
                + badgeHtml
                + '</div>'
                + '<div style="width:2px;background:var(--color-border);position:relative">'
                + '<div style="position:absolute;top:6px;left:-5px;width:12px;height:12px;border-radius:50%;background:var(--color-primary);border:2px solid #fff;box-shadow:0 0 0 1px var(--color-border)"></div>'
                + '</div>'
                + '<div style="flex:1;min-width:0">'
                + titlesHtml
                + '</div>'
                + '</div>';
        }).join('');

        container.innerHTML = ''
            + '<div class="card-header"><h2>📔 装修日记</h2><span style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">' + timeline.length + ' 天记录</span></div>'
            + '<div class="card-body" style="max-height:400px;overflow-y:auto">'
            + timelineHtml
            + '</div>';
    } catch (e) {
        container.innerHTML = '<div class="card-header"><h2>📔 装修日记</h2></div><div class="card-body"><p style="color:var(--color-text-secondary)">加载失败：' + escapeHtml(e.message) + '</p></div>';
    }
}

// ============ D9.3: 装修总结报告入口 ============

async function renderArchiveReportCard() {
    var container = document.getElementById('archiveReportCard');
    if (!container) {
        container = document.createElement('div');
        container.className = 'card collapsible';
        var diaryCard = document.getElementById('diaryTimelineCard');
        if (diaryCard && diaryCard.nextSibling) {
            diaryCard.parentNode.insertBefore(container, diaryCard.nextSibling);
        } else if (diaryCard) {
            diaryCard.parentNode.appendChild(container);
        }
    }

    try {
        var dash = await API.getDashboardStats(_projectId).catch(function () { return null; });
        if (!dash || !dash.archive_report) {
            container.innerHTML = '';
            return;
        }

        var report = dash.archive_report;
        var duration = report.duration || {};
        var expense = report.expense || {};
        var experience = report.experience || [];
        var days = duration.days || 0;
        var totalAmount = expense.total_amount || 0;
        container.innerHTML = ''
            + '<div class="card-header">'
            + '  <h2>📊 装修总结报告</h2>'
            + '  <a href="/pages/archive_report.html?id=' + _projectId + '" style="font-size:var(--font-size-sm);color:var(--color-primary);text-decoration:none">查看完整报告 &rarr;</a>'
            + '</div>'
            + '<div class="card-body">'
            + '  <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:var(--spacing-4);text-align:center">'
            + '    <div class="stat-card">'
            + '      <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">装修天数</div>'
            + '      <div style="font-size:var(--font-size-xl);font-weight:700;color:var(--color-primary)">' + days + ' 天</div>'
            + '    </div>'
            + '    <div class="stat-card">'
            + '      <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">总费用</div>'
            + '      <div style="font-size:var(--font-size-xl);font-weight:700;color:var(--color-warning)">' + formatMoney(totalAmount) + '</div>'
            + '    </div>'
            + '    <div class="stat-card">'
            + '      <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">经验总结</div>'
            + '      <div style="font-size:var(--font-size-xl);font-weight:700;color:var(--color-success)">' + experience.length + ' 条</div>'
            + '    </div>'
            + '  </div>'
            + '</div>';
    } catch (e) {
        container.innerHTML = '';
    }
}

// ============ D9.4: 折叠卡片与交互优化 ============

// 折叠/展开卡片
function toggleCardCollapse(cardId) {
    var card = document.getElementById(cardId);
    if (!card) return;
    card.classList.toggle('collapsed');
    // 记住折叠状态
    try {
        var key = 'card_collapsed_' + cardId;
        if (card.classList.contains('collapsed')) {
            localStorage.setItem(key, '1');
        } else {
            localStorage.removeItem(key);
        }
    } catch (e) {}
}

// 初始化卡片折叠状态（页面加载后调用）
function initCardCollapse() {
    var collapsibleCards = document.querySelectorAll('.card.collapsible');
    collapsibleCards.forEach(function(card) {
        var id = card.id;
        if (!id) return;
        // 恢复记忆状态
        try {
            if (localStorage.getItem('card_collapsed_' + id) === '1') {
                card.classList.add('collapsed');
            }
        } catch (e) {}
        // 绑定点击
        var header = card.querySelector('.card-header');
        if (header && !header.getAttribute('onclick')) {
            header.setAttribute('onclick', 'toggleCardCollapse(\'' + id + '\')');
        }
    });
}

// 在 loadProjectDetail 末尾调用初始化
var _origLoadProjectDetail = loadProjectDetail;
