/**
 * archive_report.js - D9.3 装修总结报告页面
 */

(function () {
    'use strict';

    var _projectId = null;

    // 页面初始化
    async function init() {
        checkAuth();

        var params = new URLSearchParams(window.location.search);
        _projectId = params.get('id');
        if (!_projectId) {
            document.getElementById('app').innerHTML = renderEmpty('未指定项目');
            return;
        }

        highlightNav();
        showLoading();
        await loadReport();
        hideLoading();
    }

    function renderEmpty(msg, desc) {
        return '<div class="empty-state-enhanced"><div class="empty-icon">📊</div><div class="empty-title">' + escapeHtml(msg) + '</div>' + (desc ? '<div class="empty-desc">' + escapeHtml(desc) + '</div>' : '') + '</div>';
    }

    // 加载总结报告
    async function loadReport() {
        var app = document.getElementById('app');
        try {
            var dash = await API.getDashboardStats(_projectId);
            if (!dash) {
                app.innerHTML = renderEmpty('项目不存在', '请确认项目ID是否正确');
                return;
            }

            var report = dash.archive_report;
            var archiveSummary = dash.archive_summary || {};
            var imageArchive = dash.image_archive || [];

            app.innerHTML = ''
                + renderBreadcrumb()
                + renderOverview(report, archiveSummary)
                + renderProgressSummary(report)
                + renderExpenseSummary(report, dash)
                + renderIssueSummary(report)
                + renderImageArchive(imageArchive)
                + renderExperience(report);
        } catch (e) {
            app.innerHTML = renderEmpty('加载失败', '数据加载异常，请刷新重试：' + escapeHtml(e.message || String(e)));
        }
    }

    // 面包屑导航
    function renderBreadcrumb() {
        return '<div style="margin-bottom:var(--spacing-4);font-size:var(--font-size-sm);color:var(--color-text-secondary)">'
            + '<a href="/pages/index.html" style="color:var(--color-primary);text-decoration:none">首页</a>'
            + ' <span style="margin:0 6px">/</span> '
            + '<span style="font-weight:600">装修总结报告</span>'
            + '</div>';
    }

    // 1. 装修概况
    function renderOverview(report, archiveSummary) {
        var duration = report.duration || {};
        var resource = report.resource || {};
        var days = duration.days || 0;
        var startDate = duration.start_date || '未开始';
        var endDate = duration.end_date || '进行中';

        return ''
            + '<div class="card">'
            + '  <div class="card-header"><h2>🏠 装修概况</h2></div>'
            + '  <div class="card-body">'
            + '    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:var(--spacing-4);text-align:center">'
            + '      <div class="stat-card">'
            + '        <div style="font-size:28px;margin-bottom:4px">📅</div>'
            + '        <div style="font-size:var(--font-size-2xl);font-weight:700;color:var(--color-primary)">' + days + '</div>'
            + '        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">装修天数</div>'
            + '      </div>'
            + '      <div class="stat-card">'
            + '        <div style="font-size:28px;margin-bottom:4px">📸</div>'
            + '        <div style="font-size:var(--font-size-2xl);font-weight:700;color:var(--color-info)">' + (resource.image_count || 0) + '</div>'
            + '        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">记录照片</div>'
            + '      </div>'
            + '      <div class="stat-card">'
            + '        <div style="font-size:28px;margin-bottom:4px">📝</div>'
            + '        <div style="font-size:var(--font-size-2xl);font-weight:700;color:var(--color-success)">' + (resource.event_count || 0) + '</div>'
            + '        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">记录事件</div>'
            + '      </div>'
            + '      <div class="stat-card">'
            + '        <div style="font-size:28px;margin-bottom:4px">💰</div>'
            + '        <div style="font-size:var(--font-size-2xl);font-weight:700;color:var(--color-warning)">' + (resource.expense_count || 0) + '</div>'
            + '        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">费用笔数</div>'
            + '      </div>'
            + '    </div>'
            + '    <div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:var(--color-bg-secondary);border-radius:var(--radius-md);font-size:var(--font-size-sm);color:var(--color-text-secondary)">'
            + '      <span>起止日期：' + escapeHtml(String(startDate)) + ' ~ ' + escapeHtml(String(endDate)) + '</span>'
            + '    </div>'
            + '  </div>'
            + '</div>';
    }

    // 2. 进度总结
    function renderProgressSummary(report) {
        var progress = report.progress || {};
        var stageTotal = progress.stage_total || 0;
        var stageCompleted = progress.stage_completed || 0;
        var taskTotal = progress.task_total || 0;
        var taskCompleted = progress.task_completed || 0;

        var stagePct = stageTotal > 0 ? Math.round(stageCompleted / stageTotal * 100) : 0;
        var taskPct = taskTotal > 0 ? Math.round(taskCompleted / taskTotal * 100) : 0;

        return ''
            + '<div class="card">'
            + '  <div class="card-header"><h2>📊 进度总结</h2></div>'
            + '  <div class="card-body">'
            + '    <div style="margin-bottom:var(--spacing-4)">'
            + '      <div style="display:flex;justify-content:space-between;margin-bottom:4px">'
            + '        <span style="font-weight:600">阶段进度</span>'
            + '        <span style="color:var(--color-text-secondary)">' + stageCompleted + '/' + stageTotal + ' (' + stagePct + '%)</span>'
            + '      </div>'
            + '      <div style="height:12px;background:var(--color-bg-secondary);border-radius:6px;overflow:hidden">'
            + '        <div style="height:100%;width:' + stagePct + '%;background:var(--color-primary);border-radius:6px;transition:width .3s"></div>'
            + '      </div>'
            + '    </div>'
            + '    <div>'
            + '      <div style="display:flex;justify-content:space-between;margin-bottom:4px">'
            + '        <span style="font-weight:600">任务进度</span>'
            + '        <span style="color:var(--color-text-secondary)">' + taskCompleted + '/' + taskTotal + ' (' + taskPct + '%)</span>'
            + '      </div>'
            + '      <div style="height:12px;background:var(--color-bg-secondary);border-radius:6px;overflow:hidden">'
            + '        <div style="height:100%;width:' + taskPct + '%;background:var(--color-success);border-radius:6px;transition:width .3s"></div>'
            + '      </div>'
            + '    </div>'
            + '  </div>'
            + '</div>';
    }

    // 3. 费用总结
    function renderExpenseSummary(report, dash) {
        var expense = report.expense || {};
        var totalAmount = expense.total_amount || 0;
        var maxCategory = expense.max_category;
        var top5 = expense.top5 || [];
        var resource = report.resource || {};
        var totalExpenseAmount = resource.expense_amount || 0;

        var maxCatHtml = '';
        if (maxCategory) {
            maxCatHtml = '<div style="margin-top:var(--spacing-3);padding:var(--spacing-3);background:#fff8e1;border-radius:var(--radius-md);border-left:4px solid var(--color-warning)">'
                + '<div style="font-weight:600;margin-bottom:4px">💡 最大支出</div>'
                + '<div style="font-size:var(--font-size-sm)">' + escapeHtml(maxCategory.name) + '：' + formatMoney(maxCategory.amount || 0) + '</div>'
                + '</div>';
        }

        var top5Html = '';
        if (top5.length > 0) {
            var rows = top5.map(function (item) {
                return '<tr>'
                    + '<td style="padding:8px 12px;border-bottom:1px solid var(--color-border)">' + escapeHtml(item.category) + '</td>'
                    + '<td style="padding:8px 12px;border-bottom:1px solid var(--color-border);text-align:right">' + formatMoney(item.amount || 0) + '</td>'
                    + '<td style="padding:8px 12px;border-bottom:1px solid var(--color-border);text-align:right">'
                    + '  <div style="display:flex;align-items:center;gap:8px;justify-content:flex-end">'
                    + '    <div style="flex:1;max-width:120px;height:8px;background:var(--color-bg-secondary);border-radius:4px;overflow:hidden">'
                    + '      <div style="height:100%;width:' + item.percent + '%;background:var(--color-primary);border-radius:4px"></div>'
                    + '    </div>'
                    + '    <span style="min-width:36px;text-align:right">' + item.percent + '%</span>'
                    + '  </div>'
                    + '</td>'
                    + '</tr>';
            }).join('');

            top5Html = '<div style="margin-top:var(--spacing-3)">'
                + '<h3 style="font-size:var(--font-size-sm);font-weight:600;margin-bottom:8px">TOP5 费用分类</h3>'
                + '<table style="width:100%;border-collapse:collapse">'
                + '<thead><tr style="background:var(--color-bg-secondary);font-size:var(--font-size-xs)">'
                + '<th style="padding:8px 12px;text-align:left">分类</th>'
                + '<th style="padding:8px 12px;text-align:right">金额</th>'
                + '<th style="padding:8px 12px;text-align:right">占比</th>'
                + '</tr></thead>'
                + '<tbody>' + rows + '</tbody>'
                + '</table></div>';
        }

        return ''
            + '<div class="card">'
            + '  <div class="card-header"><h2>💰 费用总结</h2></div>'
            + '  <div class="card-body">'
            + '    <div style="text-align:center;padding:var(--spacing-3) 0">'
            + '      <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary);margin-bottom:4px">总费用</div>'
            + '      <div style="font-size:var(--font-size-3xl);font-weight:700;color:var(--color-primary)">' + formatMoney(totalAmount || 0) + '</div>'
            + '    </div>'
            + maxCatHtml
            + top5Html
            + '  </div>'
            + '</div>';
    }

    // 4. 问题总结
    function renderIssueSummary(report) {
        var issue = report.issue || {};
        var total = issue.total || 0;
        var closed = issue.closed || 0;
        var rate = total > 0 ? Math.round(closed / total * 100) : 0;

        var colorClass = rate >= 80 ? 'var(--color-success)' : rate >= 50 ? 'var(--color-warning)' : 'var(--color-danger)';

        return ''
            + '<div class="card">'
            + '  <div class="card-header"><h2>⚠️ 问题总结</h2></div>'
            + '  <div class="card-body">'
            + '    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:var(--spacing-4);text-align:center">'
            + '      <div class="stat-card">'
            + '        <div style="font-size:var(--font-size-2xl);font-weight:700">' + total + '</div>'
            + '        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">问题总数</div>'
            + '      </div>'
            + '      <div class="stat-card">'
            + '        <div style="font-size:var(--font-size-2xl);font-weight:700;color:var(--color-success)">' + closed + '</div>'
            + '        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">已解决</div>'
            + '      </div>'
            + '      <div class="stat-card">'
            + '        <div style="font-size:var(--font-size-2xl);font-weight:700;color:' + colorClass + '">' + rate + '%</div>'
            + '        <div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">闭环率</div>'
            + '      </div>'
            + '    </div>'
            + '  </div>'
            + '</div>';
    }

    // 5. 图片归档
    function renderImageArchive(imageArchive) {
        if (!imageArchive || imageArchive.length === 0) {
            return '<div class="card">'
                + '<div class="card-header"><h2>🖼️ 图片归档</h2></div>'
                + '<div class="card-body"><div class="empty-state-enhanced"><div class="empty-icon">📸</div><div class="empty-title">暂未上传装修照片</div><div class="empty-desc">记录施工过程，方便以后复盘</div></div></div>'
                + '</div>';
        }

        var cards = imageArchive.map(function (stage) {
            return '<div class="stat-card" style="text-align:center">'
                + '<div style="font-weight:600;font-size:var(--font-size-sm);margin-bottom:4px">' + escapeHtml(stage.name || '') + '</div>'
                + '<div style="font-size:var(--font-size-lg);font-weight:700;color:var(--color-info)">' + (stage.count || 0) + '</div>'
                + '<div style="font-size:var(--font-size-xs);color:var(--color-text-secondary)">张</div>'
                + '</div>';
        }).join('');

        return ''
            + '<div class="card">'
            + '  <div class="card-header"><h2>🖼️ 图片归档</h2></div>'
            + '  <div class="card-body">'
            + '    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:var(--spacing-3)">'
            + cards
            + '    </div>'
            + '  </div>'
            + '</div>';
    }

    // 6. 我的经验
    function renderExperience(report) {
        var experience = report.experience || [];
        var archiveSummaryText = [];

        if (experience.length === 0) {
            archiveSummaryText = ['暂无经验总结'];
        } else {
            archiveSummaryText = experience;
        }

        var expHtml = archiveSummaryText.map(function (text, idx) {
            return '<div style="display:flex;gap:var(--spacing-3);padding:var(--spacing-3) 0;border-bottom:1px solid var(--color-border)">'
                + '<div style="min-width:28px;height:28px;border-radius:50%;background:var(--color-primary);color:white;display:flex;align-items:center;justify-content:center;font-size:var(--font-size-xs);font-weight:700;flex-shrink:0">' + (idx + 1) + '</div>'
                + '<div style="font-size:var(--font-size-sm);line-height:1.6;padding-top:4px">' + escapeHtml(text) + '</div>'
                + '</div>';
        }).join('');

        return ''
            + '<div class="card">'
            + '  <div class="card-header"><h2>💡 我的经验</h2></div>'
            + '  <div class="card-body">'
            + expHtml
            + '  </div>'
            + '</div>';
    }

    // 启动
    document.addEventListener('DOMContentLoaded', init);
})();
