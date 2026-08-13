/**
 * home.js - 首页逻辑（D8.13 我的装修首页）
 * 对应页面：pages/index.html
 * 职责：装修状态 + 今日关注 + 最近动态 + 装修档案入口 + 项目列表
 */

let _allProjects = [];

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    await loadDashboard();
});

async function loadDashboard() {
    const app = document.getElementById('app');
    showLoading();

    try {
        const data = await API.getProjects();
        hideLoading();

        if (!data) {
            app.innerHTML = renderErrorState('项目列表加载失败');
            return;
        }

        _allProjects = data.list || [];

        // 异步获取档案汇总统计
        const archiveStats = await loadArchiveStats(_allProjects);

        if (_allProjects.length === 0) {
            app.innerHTML = renderStatsHTML(computeStats(_allProjects), archiveStats) + renderEmptyState();
            return;
        }

        app.innerHTML = renderDashboardPage(_allProjects, archiveStats);
    } catch (err) {
        hideLoading();
        app.innerHTML = renderErrorState('项目列表加载异常：' + err.message);
    }
}

// ============ 档案汇总统计 ============

async function loadArchiveStats(projects) {
    const empty = { events: 0, images: 0, materials: 0, expenseAmount: 0, eventByMonth: {}, projectHealth: [], automation: null, pendingIssueCount: 0, highRiskProjects: [], overdueIssueTotal: 0, myProjectStatus: null, recentActivity: [], stage_navigation: null, today_actions: [] };
    if (projects.length === 0) return empty;
    try {
        // D8.6: 优先使用 dashboard/summary API
        const summary = await API.getDashboardSummary();
        if (summary) {
            return {
                events: summary.event_total || 0,
                images: summary.image_total || 0,
                materials: summary.material_total || 0,
                expenseAmount: summary.expense_total_amount || 0,
                eventByMonth: summary.event_by_month || {},
                projectHealth: summary.project_health || [],
                // D8.7 新增
                automation: summary.automation || null,
                pendingIssueCount: summary.pending_issue_count || 0,
                // D8.8 新增
                highRiskProjects: summary.high_risk_projects || [],
                overdueIssueTotal: summary.overdue_issue_total || 0,
                // D8.9 新增
                myProjectStatus: summary.my_project_status || null,
                recentActivity: summary.recent_activity || [],
                // D9.1 新增
                stage_navigation: summary.stage_navigation || null,
                // D9.2 新增
                today_actions: summary.today_actions || [],
            };
        }
        // Fallback: 逐项目查询（保持向后兼容）
        const results = await Promise.all(projects.map(async p => {
            const [evStats, imgStats, matStats, expStats] = await Promise.all([
                API.getEventStats(p.id).catch(() => null),
                API.getImageStats(p.id).catch(() => null),
                API.getMaterialStats(p.id).catch(() => null),
                API.getExpenseStats(p.id).catch(() => null),
            ]);
            return {
                events: evStats ? evStats.total || 0 : 0,
                images: imgStats ? imgStats.total || 0 : 0,
                materials: matStats ? matStats.total || 0 : 0,
                expenseAmount: expStats ? expStats.total_amount || 0 : 0,
            };
        }));
        return results.reduce((acc, r) => ({
            events: acc.events + r.events,
            images: acc.images + r.images,
            materials: acc.materials + r.materials,
            expenseAmount: acc.expenseAmount + r.expenseAmount,
        }), empty);
    } catch (e) {
        return empty;
    }
}

// ============ 统计卡片 ============

function computeStats(projects) {
    const total = projects.length;
    const inProgress = projects.filter(p => p.status === 'in_progress').length;
    const completed = projects.filter(p => p.status === 'completed').length;
    const pendingIssues = projects.reduce((sum, p) => sum + (p.pending_issue_count || 0), 0);
    return { total, inProgress, completed, pendingIssues };
}

function renderStatsHTML(stats, archiveStats) {
    // D8.11: 弱化运营统计，精简为核心数字
    const as = archiveStats || { events: 0, images: 0, materials: 0, expenseAmount: 0, eventByMonth: {}, projectHealth: [] };
    return `
        <div class="stat-grid" id="dashboardStats">
            <div class="stat-card">
                <div class="stat-label">项目总数</div>
                <div class="stat-value">${stats.total}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">进行中</div>
                <div class="stat-value" style="color:var(--color-primary)">${stats.inProgress}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">已完成</div>
                <div class="stat-value" style="color:var(--color-success)">${stats.completed}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">事件/图片</div>
                <div class="stat-value" style="font-size:var(--font-size-lg)">${as.events} / ${as.images}</div>
            </div>
        </div>
    `;
}

function renderDashboardStats(projects, archiveStats) {
    return renderStatsHTML(computeStats(projects), archiveStats);
}

// ============ Dashboard 整体渲染 ============

function renderDashboardPage(projects, archiveStats) {
    const stats = computeStats(projects);

    // 最近项目（按创建时间倒序，取前5）
    const recent = [...projects].sort((a, b) =>
        new Date(b.created_at) - new Date(a.created_at)
    ).slice(0, 5);

    // D9.4: 首页产品化改造 — 行动优先，降低信息干扰
    // 1. 当前装修状态 2. 今日行动（最高优先级）3. 装修路线 4. 今日关注→装修提醒 5. 最近动态 6. 装修档案入口 7. 统计
    return renderMyProjectStatus(archiveStats)
        + renderTodayActions(archiveStats)  // D9.2: 今日装修行动（首屏核心）
        + renderStageNavigation(archiveStats)  // D9.1: 装修路线
        + renderTodayFocus(archiveStats)  // D8.12: 装修提醒（降级为提醒）
        + renderRecentActivity(archiveStats)
        + renderArchiveEntrance(archiveStats)  // D8.13: 装修档案入口
        + renderStatsHTML(stats, archiveStats)
        + renderRecentProjects(recent)
        + renderAllProjects(projects);
}

function renderRecentProjects(projects) {
    if (projects.length === 0) return '';

    const cards = projects.map(p => `
        <div class="stat-card" style="cursor:pointer" onclick="window.location.href='/pages/project_detail.html?id=${p.id}'">
            <div class="stat-label">${formatDate(p.created_at)}</div>
            <div style="font-size:var(--font-size-lg);font-weight:600;margin:4px 0">${escapeHtml(p.name)}</div>
            <div style="display:flex;gap:4px;align-items:center">
                ${statusBadge(p.status)}
                <span style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">${renoTypeText(p.renovation_type)}</span>
            </div>
        </div>
    `).join('');

    return `
        <div class="card">
            <div class="card-header"><h2>最近项目</h2></div>
            <div class="card-body">
                <div class="stat-grid">${cards}</div>
            </div>
        </div>
    `;
}

function renderAllProjects(projects) {
    const rows = projects.map(p => `
        <tr class="clickable" onclick="window.location.href='/pages/project_detail.html?id=${p.id}'">
            <td><strong>${escapeHtml(p.name)}</strong></td>
            <td>${statusBadge(p.status)}</td>
            <td>${renoTypeText(p.renovation_type)}</td>
            <td>${p.stage_count || 0} 阶段 / ${p.task_count || 0} 任务</td>
            <td>${formatDate(p.created_at)}</td>
        </tr>
    `).join('');

    return `
        <div class="card">
            <div class="card-header">
                <h2>全部项目</h2>
                <a href="/pages/project.html" class="btn btn-primary">+ 创建项目</a>
            </div>
            <div class="card-body">
                <table>
                    <thead>
                        <tr>
                            <th>项目名称</th>
                            <th>状态</th>
                            <th>装修类型</th>
                            <th>规模</th>
                            <th>创建时间</th>
                        </tr>
                    </thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
        </div>
    `;
}

function renderEmptyState() {
    return `
        <div class="card" style="text-align:center;padding:var(--spacing-8) var(--spacing-6)">
            <div style="font-size:64px;margin-bottom:var(--spacing-4)">🏠</div>
            <h2 style="font-size:var(--font-size-xl);color:var(--color-text);margin-bottom:var(--spacing-2)">欢迎使用装修数字管家</h2>
            <p style="color:var(--color-text-secondary);margin-bottom:var(--spacing-6);max-width:400px;margin-left:auto;margin-right:auto">
                从创建装修项目开始，记录您的装修全过程
            </p>
            <div style="display:flex;flex-direction:column;gap:var(--spacing-3);max-width:320px;margin:0 auto">
                <a href="/pages/project.html" class="btn btn-primary" style="justify-content:center;font-size:var(--font-size-lg);padding:var(--spacing-3) var(--spacing-4)">
                    1. 创建装修项目
                </a>
                <span style="color:var(--color-text-secondary);font-size:var(--font-size-sm)">设置项目名称、装修类型和计划时间</span>
                <span style="color:var(--color-text-secondary);font-size:var(--font-size-sm);margin-top:var(--spacing-2)">2. 设置装修阶段</span>
                <span style="color:var(--color-text-secondary);font-size:var(--font-size-sm)">3. 开始记录装修过程</span>
            </div>
        </div>
    `;
}

function renderErrorState(msg) {
    return `
        <div class="card">
            <div class="empty-state-enhanced">
                <div class="empty-icon">⚠️</div>
                <div class="empty-title">加载失败</div>
                <div class="empty-desc">${escapeHtml(msg)}</div>
                <button class="btn btn-outline" onclick="loadDashboard()">重新加载</button>
            </div>
        </div>
    `;
}

// ============ 事件趋势卡片（纯CSS柱状图，D8.6） ============

function renderEventTrendCard(archiveStats) {
    const byMonth = (archiveStats && archiveStats.eventByMonth) || {};
    const months = Object.keys(byMonth).sort();

    if (months.length === 0) return '';

    const maxCount = Math.max(...months.map(m => safeNumber(byMonth[m], 0)), 1);
    const bars = months.map(m => {
        const count = safeNumber(byMonth[m], 0);
        const pct = Math.round(count / maxCount * 100);
        const label = m.slice(5);
        return `
            <div style="display:flex;flex-direction:column;align-items:center;flex:1;min-width:36px">
                <div style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-bottom:4px">${count}</div>
                <div style="width:24px;height:80px;background:var(--color-bg-secondary);border-radius:4px;position:relative;overflow:hidden">
                    <div style="position:absolute;bottom:0;width:100%;height:${pct}%;background:var(--color-primary);border-radius:4px;transition:height 0.3s"></div>
                </div>
                <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">${label}</div>
            </div>
        `;
    }).join('');

    return `
        <div class="card">
            <div class="card-header"><h2>📈 事件趋势</h2></div>
            <div class="card-body">
                <div style="display:flex;align-items:flex-end;justify-content:center;gap:8px;padding:8px 0">
                    ${bars}
                </div>
            </div>
        </div>
    `;
}

// ============ 项目健康度卡片（D8.6 + D8.7 risk_level） ============

function renderProjectHealthCard(archiveStats) {
    const projectHealth = (archiveStats && archiveStats.projectHealth) || [];
    if (projectHealth.length === 0) return '';

    const rows = projectHealth.map(p => {
        const score = p.health_score || 0;
        const color = score > 80 ? 'var(--color-success)' : score >= 60 ? 'var(--color-warning)' : 'var(--color-error)';
        const label = score > 80 ? '正常' : score >= 60 ? '风险' : '高危';
        // D8.7: risk_level 标签
        const riskLvl = p.risk_level || 'normal';
        const riskLabel = { normal: '正常', attention: '需关注', high: '高风险' }[riskLvl] || '正常';
        const riskColor = { normal: 'var(--color-success)', attention: 'var(--color-warning)', high: 'var(--color-error)' }[riskLvl] || 'var(--color-success)';
        return `
            <tr class="clickable" onclick="window.location.href='/pages/project_detail.html?id=${p.id}'">
                <td><strong>${escapeHtml(p.name)}</strong></td>
                <td><span style="color:${color};font-weight:600">${score}</span></td>
                <td><span style="display:inline-block;padding:2px 8px;border-radius:12px;font-size:var(--font-size-xs);background:${color}20;color:${color}">${label}</span></td>
                <td><span style="display:inline-block;padding:2px 8px;border-radius:12px;font-size:var(--font-size-xs);background:${riskColor}20;color:${riskColor}">${riskLabel}</span></td>
            </tr>
        `;
    }).join('');

    return `
        <div class="card">
            <div class="card-header"><h2>❤️ 项目健康度</h2></div>
            <div class="card-body">
                <table>
                    <thead>
                        <tr><th>项目</th><th>健康分</th><th>状态</th><th>风险等级</th></tr>
                    </thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
        </div>
    `;
}

// ============ 风险项目卡片（D8.7） ============

function renderRiskProjectCard(archiveStats) {
    const projectHealth = (archiveStats && archiveStats.projectHealth) || [];
    // 筛选需关注和高风险项目
    const riskProjects = projectHealth.filter(p => p.risk_level === 'attention' || p.risk_level === 'high');
    if (riskProjects.length === 0) return '';

    const rows = riskProjects.map(p => {
        const riskLvl = p.risk_level;
        const riskLabel = { attention: '需关注', high: '高风险' }[riskLvl] || '需关注';
        const riskColor = { attention: 'var(--color-warning)', high: 'var(--color-error)' }[riskLvl] || 'var(--color-warning)';
        return `
            <tr class="clickable" onclick="window.location.href='/pages/project_detail.html?id=${p.id}'">
                <td><strong>${escapeHtml(p.name)}</strong></td>
                <td><span style="color:${riskColor};font-weight:600">${p.health_score || 0}</span></td>
                <td><span style="display:inline-block;padding:2px 8px;border-radius:12px;font-size:var(--font-size-xs);background:${riskColor}20;color:${riskColor}">${riskLabel}</span></td>
            </tr>
        `;
    }).join('');

    return `
        <div class="card" style="border-left:3px solid var(--color-warning)">
            <div class="card-header"><h2>⚠️ 风险项目</h2></div>
            <div class="card-body">
                <table>
                    <thead>
                        <tr><th>项目</th><th>健康分</th><th>风险等级</th></tr>
                    </thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
        </div>
    `;
}

// ============ 自动化运营卡片（D8.7） ============

function renderAutomationCard(archiveStats) {
    const automation = (archiveStats && archiveStats.automation) || null;
    if (!automation) return '';

    const autoCount = automation.auto_count || 0;
    const manualCount = automation.manual_count || 0;
    const coverage = automation.auto_coverage || 0;
    const total = autoCount + manualCount;

    const coverageColor = coverage >= 80 ? 'var(--color-success)' : coverage >= 60 ? 'var(--color-warning)' : 'var(--color-error)';

    // 自动化覆盖率进度条
    const progressBar = `
        <div style="margin-top:var(--spacing-2)">
            <div style="display:flex;justify-content:space-between;font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-bottom:4px">
                <span>自动化覆盖率</span><span>${coverage}%</span>
            </div>
            <div class="progress-bar" style="height:8px"><div class="progress-bar-fill" style="width:${coverage}%;background:${coverageColor}"></div></div>
        </div>
    `;

    // auto vs manual 比例条
    const ratioBar = total > 0 ? `
        <div style="margin-top:var(--spacing-3);display:flex;height:12px;border-radius:6px;overflow:hidden">
            <div style="width:${autoCount/total*100}%;background:var(--color-primary)" title="自动事件 ${autoCount}"></div>
            <div style="width:${manualCount/total*100}%;background:var(--color-bg-secondary)" title="手动事件 ${manualCount}"></div>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">
            <span>🤖 自动 ${autoCount}</span>
            <span>✋ 手动 ${manualCount}</span>
        </div>
    ` : '';

    return `
        <div class="card">
            <div class="card-header"><h2>🤖 事件自动化</h2></div>
            <div class="card-body">
                <div class="stat-grid">
                    <div class="stat-card">
                        <div class="stat-label">自动事件</div>
                        <div class="stat-value" style="color:var(--color-primary)">${autoCount}</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">手动事件</div>
                        <div class="stat-value">${manualCount}</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">自动化率</div>
                        <div class="stat-value" style="color:${coverageColor}">${coverage}%</div>
                    </div>
                </div>
                ${progressBar}
                ${ratioBar}
            </div>
        </div>
    `;
}

// ============ 超期问题卡片（D8.8） ============

function renderOverdueCard(archiveStats) {
    const overdue = (archiveStats && archiveStats.overdueIssueTotal) || 0;
    if (overdue === 0) return '';

    return `
        <div class="card" style="border-left:3px solid var(--color-error)">
            <div class="card-header"><h2>🚨 超期问题</h2></div>
            <div class="card-body">
                <div class="stat-grid">
                    <div class="stat-card">
                        <div class="stat-label">超期未处理</div>
                        <div class="stat-value" style="color:var(--color-error)">${overdue}</div>
                        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">
                            超过30天未闭环
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
}

// ============ 项目风险概览卡片（D8.8） ============

function renderRiskOverviewCard(archiveStats) {
    const projectHealth = (archiveStats && archiveStats.projectHealth) || [];
    if (projectHealth.length === 0) return '';

    const highCount = projectHealth.filter(p => p.risk_level === 'high').length;
    const attentionCount = projectHealth.filter(p => p.risk_level === 'attention').length;
    const normalCount = projectHealth.filter(p => p.risk_level === 'normal').length;
    const avgScore = projectHealth.length > 0 ? Math.round(projectHealth.reduce((s, p) => s + (p.health_score || 0), 0) / projectHealth.length) : 0;

    // 纯 CSS 环形图（用 conic-gradient 模拟）
    const total = projectHealth.length || 1;
    const highPct = Math.round(highCount / total * 100);
    const attentionPct = Math.round(attentionCount / total * 100);
    const normalPct = 100 - highPct - attentionPct;

    return `
        <div class="card">
            <div class="card-header"><h2>🎯 项目风险概览</h2></div>
            <div class="card-body">
                <div class="stat-grid">
                    <div class="stat-card">
                        <div class="stat-label">平均健康度</div>
                        <div class="stat-value" style="color:${avgScore >= 80 ? 'var(--color-success)' : avgScore >= 60 ? 'var(--color-warning)' : 'var(--color-error)'}">${avgScore}</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">高风险项目</div>
                        <div class="stat-value" style="color:${highCount > 0 ? 'var(--color-error)' : 'var(--color-success)'}">${highCount}</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">需关注项目</div>
                        <div class="stat-value" style="color:${attentionCount > 0 ? 'var(--color-warning)' : 'var(--color-success)'}">${attentionCount}</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">正常项目</div>
                        <div class="stat-value" style="color:var(--color-success)">${normalCount}</div>
                    </div>
                </div>
                <!-- 风险分布条 -->
                <div style="margin-top:var(--spacing-3)">
                    <div style="display:flex;height:16px;border-radius:8px;overflow:hidden">
                        <div style="width:${normalPct}%;background:var(--color-success)" title="正常 ${normalCount}"></div>
                        <div style="width:${attentionPct}%;background:var(--color-warning)" title="需关注 ${attentionCount}"></div>
                        <div style="width:${highPct}%;background:var(--color-error)" title="高风险 ${highCount}"></div>
                    </div>
                    <div style="display:flex;justify-content:space-between;font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">
                        <span>✅ 正常 ${normalCount}</span>
                        <span>⚠️ 需关注 ${attentionCount}</span>
                        <span>🔴 高风险 ${highCount}</span>
                    </div>
                </div>
            </div>
        </div>
    `;
}

/**
 * renderMyProjectStatus - 装修状态卡片
 * 显示当前阶段、整体进度条、任务统计、待办提醒
 */
function renderMyProjectStatus(archiveStats) {
    var status = archiveStats.my_project_status;
    if (!status) return '<div class="card"><div class="card-body">暂无装修状态数据</div></div>';

    var cs = status.current_stage || {};
    var ts = status.task_summary || {};
    var todos = status.todo || [];
    var progress = status.overall_progress || 0;

    var todoHtml = '';
    if (todos.length > 0) {
        todoHtml = '<div style="margin-top:var(--spacing-3);border-top:1px solid var(--color-border);padding-top:var(--spacing-3)">';
        todos.forEach(function(t) {
            var iconMap = { overdue: '🔴', pending_inspection: '🔍', next_stage_prep: '📋', upcoming_start: '⏰', stale_update: '💤', need_records: '📎' };
            var colorMap = { overdue: 'var(--color-error)', pending_inspection: 'var(--color-warning)', next_stage_prep: 'var(--color-primary)', upcoming_start: 'var(--color-info)', stale_update: 'var(--color-text-secondary)', need_records: 'var(--color-warning)' };
            var icon = iconMap[t.type] || '📌';
            var color = colorMap[t.type] || 'var(--color-primary)';
            todoHtml += '<div style="display:flex;align-items:flex-start;gap:8px;margin-bottom:8px">' +
                '<span style="font-size:16px">' + icon + '</span>' +
                '<div>' +
                '<div style="font-weight:600;color:' + color + '">' + escapeHtml(t.title) + '</div>' +
                '<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">' + escapeHtml(t.detail) + '</div>' +
                '</div>' +
            '</div>';
        });
        todoHtml += '</div>';
    } else {
        todoHtml = '<div style="margin-top:var(--spacing-3);border-top:1px solid var(--color-border);padding-top:var(--spacing-3);text-align:center;color:var(--color-text-secondary)">✅ 暂无待办事项</div>';
    }

    var stageName = cs.name ? escapeHtml(cs.name) : '尚未开始';
    var stageStatus = cs.status === 'in_progress' ? '进行中' : cs.status === 'completed' ? '已完成' : '待开始';
    var stageColor = cs.status === 'in_progress' ? 'var(--color-warning)' : cs.status === 'completed' ? 'var(--color-success)' : 'var(--color-text-secondary)';
    var stageProgress = cs.task_total > 0 ? Math.round((cs.task_completed / cs.task_total) * 100) : 0;

    return `
    <div class="card">
        <div class="card-header">
            <h3 class="card-title">🏠 我的装修进度</h3>
        </div>
        <div class="card-body">
            <!-- 当前阶段 -->
            <div style="margin-bottom:var(--spacing-3)">
                <div style="display:flex;justify-content:space-between;align-items:center">
                    <div>
                        <span style="font-size:var(--font-size-lg);font-weight:700">${stageName}</span>
                        <span style="margin-left:8px;font-size:var(--font-size-xs);color:${stageColor};background:${stageColor}1a;padding:2px 8px;border-radius:4px">${stageStatus}</span>
                    </div>
                    <span style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">${cs.task_completed || 0}/${cs.task_total || 0} 任务</span>
                </div>
                <div style="margin-top:6px;height:6px;background:var(--color-bg);border-radius:3px;overflow:hidden">
                    <div style="width:${stageProgress}%;height:100%;background:${stageColor};border-radius:3px;transition:width .3s"></div>
                </div>
            </div>
            <!-- 整体进度 -->
            <div style="margin-bottom:var(--spacing-3)">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
                    <span style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">整体进度</span>
                    <span style="font-weight:700;color:var(--color-primary)">${progress}%</span>
                </div>
                <div style="height:10px;background:var(--color-bg);border-radius:5px;overflow:hidden">
                    <div style="width:${progress}%;height:100%;background:linear-gradient(90deg,var(--color-primary),var(--color-primary-light));border-radius:5px;transition:width .5s"></div>
                </div>
            </div>
            <!-- 任务统计 -->
            <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:var(--spacing-2);margin-bottom:var(--spacing-2)">
                <div style="text-align:center">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">已完成</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-success)">${ts.completed || 0}</div>
                </div>
                <div style="text-align:center">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">进行中</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-warning)">${ts.processing || 0}</div>
                </div>
                <div style="text-align:center">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">待验收</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-primary)">${ts.pending_inspection || 0}</div>
                </div>
                <div style="text-align:center">
                    <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">待开始</div>
                    <div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-text-secondary)">${ts.pending || 0}</div>
                </div>
            </div>
            ${todoHtml}
        </div>
    </div>
    `;
}

/**
 * renderRecentActivity - 最近动态卡片
 * 显示最近的事件、图片、费用、问题
 */
function renderRecentActivity(archiveStats) {
    var activities = archiveStats.recent_activity;
    if (!activities || activities.length === 0) return '<div class="card"><div class="card-body">暂无最近动态</div></div>';

    var itemsHtml = '';
    activities.forEach(function(a) {
        var icon = '📝';
        var color = 'var(--color-text-primary)';
        if (a.type === 'event') { icon = '📋'; color = 'var(--color-primary)'; }
        else if (a.type === 'image') { icon = '📷'; color = 'var(--color-info)'; }
        else if (a.type === 'expense') { icon = '💰'; color = 'var(--color-warning)'; }
        else if (a.type === 'issue') { icon = '⚠️'; color = 'var(--color-error)'; }

        itemsHtml += '<div style="display:flex;align-items:flex-start;gap:10px;padding:10px 0;border-bottom:1px solid var(--color-border)">' +
            '<span style="font-size:18px;flex-shrink:0">' + icon + '</span>' +
            '<div style="flex:1;min-width:0">' +
            '<div style="font-weight:600;color:' + color + ';overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + escapeHtml(a.title) + '</div>' +
            '<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:2px">' + formatDateTime(a.time) + '</div>' +
            '</div>' +
        '</div>';
    });

    return `
    <div class="card">
        <div class="card-header">
            <h3 class="card-title">🕐 最近动态</h3>
        </div>
        <div class="card-body">
            ${itemsHtml}
        </div>
    </div>
    `;
}

// ============ D8.12: 今日装修关注 ============

function renderTodayFocus(archiveStats) {
    var status = archiveStats.my_project_status;
    if (!status) return '';

    var todos = status.todo || [];
    if (todos.length === 0) return '';

    // 按类型分组统计
    var overdueCount = todos.filter(function(t) { return t.type === 'overdue'; }).length;
    var inspectionCount = todos.filter(function(t) { return t.type === 'pending_inspection'; }).length;
    var upcomingCount = todos.filter(function(t) { return t.type === 'upcoming_start'; }).length;
    var prepCount = todos.filter(function(t) { return t.type === 'next_stage_prep'; }).length;
    var staleCount = todos.filter(function(t) { return t.type === 'stale_update'; }).length;
    var recordsCount = todos.filter(function(t) { return t.type === 'need_records'; }).length;

    var iconMap = { overdue: '🔴', pending_inspection: '🔍', next_stage_prep: '📋', upcoming_start: '⏰', stale_update: '💤', need_records: '📎' };
    var colorMap = { overdue: 'var(--color-error)', pending_inspection: 'var(--color-warning)', next_stage_prep: 'var(--color-primary)', upcoming_start: 'var(--color-info)', stale_update: 'var(--color-text-secondary)', need_records: 'var(--color-warning)' };
    var labelMap = { overdue: '超期任务', pending_inspection: '待验收', next_stage_prep: '阶段准备', upcoming_start: '即将开始', stale_update: '需更新', need_records: '待补充' };

    // 显示最多6条关注项
    var itemsHtml = todos.slice(0, 6).map(function(t) {
        var icon = iconMap[t.type] || '📌';
        var color = colorMap[t.type] || 'var(--color-primary)';
        var label = labelMap[t.type] || '';

        return '<div style="display:flex;align-items:flex-start;gap:10px;padding:8px 0;border-bottom:1px solid var(--color-border)">' +
            '<span style="font-size:16px;flex-shrink:0">' + icon + '</span>' +
            '<div style="flex:1;min-width:0">' +
            (label ? '<span style="display:inline-block;padding:1px 6px;border-radius:4px;font-size:var(--font-size-xs);background:' + color + '15;color:' + color + ';margin-bottom:2px">' + label + '</span>' : '') +
            '<div style="font-weight:600;font-size:var(--font-size-sm);color:' + color + '">' + escapeHtml(t.title) + '</div>' +
            '<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:1px">' + escapeHtml(t.detail) + '</div>' +
            '</div>' +
        '</div>';
    }).join('');

    // 统计摘要
    var summaryBadges = [];
    if (overdueCount > 0) summaryBadges.push('<span style="color:var(--color-error);font-weight:600">🔴 超期 ' + overdueCount + '</span>');
    if (inspectionCount > 0) summaryBadges.push('<span style="color:var(--color-warning);font-weight:600">🔍 待验收 ' + inspectionCount + '</span>');
    if (upcomingCount > 0) summaryBadges.push('<span style="color:var(--color-info);font-weight:600">⏰ 即将开始 ' + upcomingCount + '</span>');
    if (prepCount > 0) summaryBadges.push('<span style="color:var(--color-primary);font-weight:600">📋 阶段准备 ' + prepCount + '</span>');

    return `
    <div class="card" style="border-left:3px solid var(--color-primary)">
        <div class="card-header">
            <h3 class="card-title">📅 今日装修关注</h3>
            ${summaryBadges.length > 0 ? '<div style="display:flex;gap:var(--spacing-2);flex-wrap:wrap">' + summaryBadges.join('') + '</div>' : ''}
        </div>
        <div class="card-body">
            ${itemsHtml}
        </div>
    </div>
    `;
}

// ============ D8.13: 装修档案入口 ============

function renderArchiveEntrance(archiveStats) {
    var status = archiveStats.my_project_status;
    if (!status || !status.project_id) return '';

    var pid = status.project_id;

    return `
    <div class="card">
        <div class="card-header">
            <h3 class="card-title">📦 装修档案</h3>
        </div>
        <div class="card-body">
            <div class="archive-entrance-grid" style="display:grid;grid-template-columns:repeat(6,1fr);gap:var(--spacing-3)">
                <a href="/pages/archive_report.html?id=${pid}" style="text-decoration:none;color:inherit">
                    <div class="stat-card" style="text-align:center;cursor:pointer;transition:box-shadow .2s;border:2px solid var(--color-primary)">
                        <div style="font-size:28px;margin-bottom:4px">📊</div>
                        <div style="font-weight:600;color:var(--color-primary)">装修总结</div>
                        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">复盘与成果沉淀</div>
                    </div>
                </a>
                <a href="/pages/archive.html?id=${pid}" style="text-decoration:none;color:inherit">
                    <div class="stat-card" style="text-align:center;cursor:pointer;transition:box-shadow .2s">
                        <div style="font-size:28px;margin-bottom:4px">📋</div>
                        <div style="font-weight:600">装修档案</div>
                        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">阶段/任务/时间线</div>
                    </div>
                </a>
                <a href="/pages/expense.html?id=${pid}" style="text-decoration:none;color:inherit">
                    <div class="stat-card" style="text-align:center;cursor:pointer;transition:box-shadow .2s">
                        <div style="font-size:28px;margin-bottom:4px">💰</div>
                        <div style="font-weight:600">费用统计</div>
                        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">支出记录与分析</div>
                    </div>
                </a>
                <a href="/pages/gallery.html?id=${pid}" style="text-decoration:none;color:inherit">
                    <div class="stat-card" style="text-align:center;cursor:pointer;transition:box-shadow .2s">
                        <div style="font-size:28px;margin-bottom:4px">🖼️</div>
                        <div style="font-weight:600">照片档案</div>
                        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">按阶段归档浏览</div>
                    </div>
                </a>
                <a href="/pages/event.html?id=${pid}" style="text-decoration:none;color:inherit">
                    <div class="stat-card" style="text-align:center;cursor:pointer;transition:box-shadow .2s">
                        <div style="font-size:28px;margin-bottom:4px">📝</div>
                        <div style="font-weight:600">事件记录</div>
                        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">施工日志与问题</div>
                    </div>
                </a>
                <a href="/pages/issue.html?id=${pid}" style="text-decoration:none;color:inherit">
                    <div class="stat-card" style="text-align:center;cursor:pointer;transition:box-shadow .2s;border:2px solid var(--color-warning)">
                        <div style="font-size:28px;margin-bottom:4px">🔧</div>
                        <div style="font-weight:600;color:var(--color-warning)">问题管理</div>
                        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-top:4px">缺陷闭环跟踪</div>
                    </div>
                </a>
            </div>
        </div>
    </div>
    `;
}

// ============ D9.1: 装修路线导航 ============

function renderStageNavigation(archiveStats) {
    var nav = archiveStats.stage_navigation;
    if (!nav || !nav.stages || nav.stages.length === 0) return '';

    var stages = nav.stages;
    var currentStage = nav.current_stage;
    var nextStage = nav.next_stage;

    // 阶段状态图标映射
    var statusIcon = { completed: '✅', in_progress: '🔵', pending: '⏳' };
    var statusLabel = { completed: '已完成', in_progress: '进行中', pending: '待开始' };
    var statusColor = { completed: 'var(--color-success)', in_progress: 'var(--color-primary)', pending: 'var(--color-text-secondary)' };

    // 构建阶段路线条
    var stagesHtml = stages.map(function(s) {
        var isCurrent = currentStage && s.id === currentStage.id;
        var icon = statusIcon[s.status] || '⏳';
        var color = statusColor[s.status] || 'var(--color-text-secondary)';
        var label = statusLabel[s.status] || '待开始';
        var highlightStyle = isCurrent ? 'border:2px solid var(--color-primary);box-shadow:0 0 8px var(--color-primary-alpha,rgba(0,123,255,.2))' : 'border:1px solid var(--color-border)';

        return '<div style="flex:1;text-align:center;min-width:80px;cursor:pointer" onclick="window.location.href=\'/pages/project_detail.html?id=' + (archiveStats.my_project_status ? archiveStats.my_project_status.project_id : '') + '\'" title="' + escapeHtml(s.name) + '">'
            + '<div style="width:36px;height:36px;border-radius:50%;display:flex;align-items:center;justify-content:center;margin:0 auto 4px;background:' + (isCurrent ? 'var(--color-primary)' : 'var(--color-bg)') + ';' + highlightStyle + '">'
            + '<span style="font-size:16px">' + icon + '</span>'
            + '</div>'
            + '<div style="font-size:var(--font-size-xs);font-weight:' + (isCurrent ? '700' : '400') + ';color:' + color + ';line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + escapeHtml(s.name) + '</div>'
            + (isCurrent ? '<div style="font-size:10px;color:var(--color-primary);margin-top:1px">' + (s.progress || 0) + '%</div>' : '')
            + '</div>';
    }).join('');

    // 连接线
    var connector = '<div style="position:absolute;top:18px;left:0;right:0;height:2px;background:var(--color-border);z-index:0"></div>';

    // 下一阶段准备事项
    var prepareHtml = '';
    if (nextStage && nextStage.prepare_items && nextStage.prepare_items.length > 0) {
        var items = nextStage.prepare_items.map(function(p) {
            var itemLines = p.items.map(function(item) {
                return '<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);padding:2px 0">• ' + escapeHtml(item) + '</div>';
            }).join('');
            return '<div style="margin-top:var(--spacing-1)">'
                + '<div style="font-size:var(--font-size-xs);font-weight:600;color:var(--color-primary)">' + escapeHtml(p.category) + '</div>'
                + itemLines
                + '</div>';
        }).join('');

        prepareHtml = '<div style="margin-top:var(--spacing-3);border-top:1px solid var(--color-border);padding-top:var(--spacing-2)">'
            + '<div style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:var(--spacing-1)">'
            + '📋 下一阶段「' + escapeHtml(nextStage.name) + '」准备事项</div>'
            + items
            + '</div>';
    }

    return `
    <div class="card">
        <div class="card-header">
            <h3 class="card-title">🗺️ 我的装修路线</h3>
        </div>
        <div class="card-body">
            <div style="position:relative;padding:var(--spacing-2) 0">
                ${connector}
                <div style="display:flex;gap:4px;position:relative;z-index:1;overflow-x:auto;padding-bottom:4px">
                    ${stagesHtml}
                </div>
            </div>
            ${prepareHtml}
        </div>
    </div>
    `;
}

// ============ D9.2+D9.4: 今日装修行动（产品化升级） ============

function renderTodayActions(archiveStats) {
    var actions = archiveStats.today_actions || [];
    if (actions.length === 0) return '';

    var itemsHtml = actions.map(function(a) {
        return '<div class="action-card action-card-' + a.priority + '">'
            + '<span class="action-priority action-priority-' + a.priority + '">' + a.priority + '</span>'
            + '<div style="flex:1;min-width:0">'
            + '<div style="font-weight:600">' + escapeHtml(a.title || '') + '</div>'
            + '<div style="color:var(--color-text-secondary);font-size:var(--font-size-sm);margin-top:2px">' + escapeHtml(a.detail || '') + '</div>'
            + '</div>'
            + '<span style="color:var(--color-text-secondary);font-size:var(--font-size-sm);white-space:nowrap;font-weight:500">' + escapeHtml(a.action || '') + '</span>'
            + '</div>';
    }).join('');

    return `
    <div class="card" style="border-left:3px solid var(--color-danger)">
        <div class="card-header">
            <h3 class="card-title">🎯 今日装修行动</h3>
            <span style="font-size:var(--font-size-sm);color:var(--color-text-secondary)">${actions.length} 项待处理</span>
        </div>
        <div class="card-body">
            ${itemsHtml}
        </div>
    </div>
    `;
}
