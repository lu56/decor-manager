/**
 * api.js - API 调用封装
 * 职责：统一 Fetch 封装、API Key 管理、响应解析、错误处理、UI状态
 */

const API_BASE = '';  // 同源部署，无需配置 baseURL

// ============ API Key 管理 ============

function getApiKey() {
    return localStorage.getItem('decor_api_key') || '';
}

function setApiKey(key) {
    localStorage.setItem('decor_api_key', key);
}

function removeApiKey() {
    localStorage.removeItem('decor_api_key');
}

/**
 * 检查是否已配置 API Key，未配置则跳转登录页
 */
function checkAuth() {
    if (!getApiKey() && !window.location.pathname.endsWith('login.html')) {
        window.location.href = '/pages/login.html';
    }
}

// ============ UI 状态工具 ============

/**
 * 显示错误提示（页面顶部红色提示条，3秒后消失）
 */
function showError(msg) {
    console.error('[API Error]', msg);
    let bar = document.getElementById('error-bar');
    if (!bar) {
        bar = document.createElement('div');
        bar.id = 'error-bar';
        bar.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:9999;' +
            'background:#ef4444;color:#fff;padding:12px 24px;text-align:center;' +
            'font-size:14px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;cursor:pointer;';
        bar.title = '点击关闭';
        bar.addEventListener('click', function() { bar.style.display = 'none'; });
        document.body.prepend(bar);
    }
    bar.textContent = msg;
    bar.style.display = 'block';
    clearTimeout(bar._timer);
    bar._timer = setTimeout(() => { bar.style.display = 'none'; }, 5000);
}

/**
 * 显示成功提示（页面顶部绿色提示条，2秒后消失）
 */
function showSuccess(msg) {
    let bar = document.getElementById('success-bar');
    if (!bar) {
        bar = document.createElement('div');
        bar.id = 'success-bar';
        bar.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:9999;' +
            'background:#10b981;color:#fff;padding:12px 24px;text-align:center;' +
            'font-size:14px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;';
        document.body.prepend(bar);
    }
    bar.textContent = msg;
    bar.style.display = 'block';
    clearTimeout(bar._timer);
    bar._timer = setTimeout(() => { bar.style.display = 'none'; }, 2000);
}

/**
 * 显示全局加载遮罩
 */
function showLoading(text = '加载中...') {
    let mask = document.getElementById('loading-mask');
    if (!mask) {
        mask = document.createElement('div');
        mask.id = 'loading-mask';
        mask.style.cssText = 'position:fixed;top:0;left:0;right:0;bottom:0;z-index:9998;' +
            'background:rgba(255,255,255,.7);display:flex;align-items:center;justify-content:center;' +
            'font-size:16px;color:#6b7280;';
        document.body.appendChild(mask);
    }
    mask.textContent = text;
    mask.style.display = 'flex';
}

/**
 * 隐藏全局加载遮罩
 */
function hideLoading() {
    const mask = document.getElementById('loading-mask');
    if (mask) mask.style.display = 'none';
}

// ============ 统一 API 调用 ============

async function api(path, options = {}) {
    const url = API_BASE + path;
    const headers = {
        'X-API-Key': getApiKey(),
        ...options.headers,
    };
    if (options.body && typeof options.body === 'object') {
        headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(options.body);
    }

    try {
        const resp = await fetch(url, { ...options, headers });

        // 401 = API Key 认证失败，跳转登录
        if (resp.status === 401) {
            removeApiKey();
            showError('API Key 无效，请重新登录');
            setTimeout(() => { window.location.href = '/pages/login.html'; }, 1000);
            return null;
        }

        const data = await resp.json();
        if (data.code !== 0) {
            showError(data.msg || '操作失败');
            return null;
        }
        return data.data;
    } catch (err) {
        showError('网络连接失败，请检查网络');
        return null;
    }
}

// ============ 公共工具函数 ============

/** 导航栏高亮当前页 */
function highlightNav() {
    const path = window.location.pathname;
    const page = path.substring(path.lastIndexOf('/') + 1).replace('.html', '');
    document.querySelectorAll('.navbar-links a[data-nav]').forEach(a => {
        if (a.dataset.nav === page) a.classList.add('active');
    });
}

/** 退出登录 */
function doLogout() {
    removeApiKey();
    window.location.href = '/pages/login.html';
}

/** 日期格式化 YYYY-MM-DD */
function formatDate(dt) {
    if (!dt) return '';
    const d = new Date(dt);
    if (isNaN(d)) return dt;
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
}

/** 日期时间格式化 YYYY-MM-DD HH:mm */
function formatDateTime(dt) {
    if (!dt) return '';
    const d = new Date(dt);
    if (isNaN(d)) return dt;
    return formatDate(dt) + ' ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
}

/** 项目状态文本（D9.5: 统一状态名称） */
function statusText(status) {
    const map = { preparing: '筹备中', in_progress: '进行中', completed: '已完成', paused: '已暂停' };
    return map[status] || status || '';
}

/** 任务状态文本（D9.5: 统一状态名称） */
function taskStatusText(status) {
    const map = { not_started: '待开始', in_progress: '进行中', paused: '已暂停', pending_inspection: '待验收', in_rework: '整改中', completed: '已完成', skipped: '已跳过' };
    return map[status] || status || '';
}

/** 统一金额格式化（D9.5: ¥千分位+2位小数） */
function formatMoney(amount) {
    var n = Number(amount);
    if (isNaN(n)) return '¥0.00';
    return '¥' + n.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

/** 项目状态徽章 */
function statusBadge(status) {
    const clsMap = { preparing: 'badge-primary', in_progress: 'badge-warning', completed: 'badge-success', paused: 'badge-secondary' };
    const cls = clsMap[status] || 'badge-default';
    return `<span class="badge ${cls}">${statusText(status)}</span>`;
}

/** 装修类型文本 */
function renoTypeText(type) {
    const map = { full: '全包', half: '半包', labor_only: '清包', self: '自装' };
    return map[type] || type || '';
}

/** 获取 URL 查询参数 */
function getQueryParam(name) {
    const params = new URLSearchParams(window.location.search);
    return params.get(name) || '';
}

/** 构建查询字符串 */
function buildQuery(params) {
    if (!params || Object.keys(params).length === 0) return '';
    const usp = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== null && v !== '') usp.append(k, v);
    }
    const q = usp.toString();
    return q ? '?' + q : '';
}

/** HTML 转义 */
function escapeHtml(str) {
    if (str === undefined || str === null) return '';
    return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/** 渲染面包屑 */
function renderBreadcrumb(items) {
    return `<nav class="breadcrumb">${items.map((item, i) => {
        const sep = i > 0 ? '<span class="sep">/</span>' : '';
        const link = item.href ? `<a href="${item.href}">${item.label}</a>` : `<span>${item.label}</span>`;
        return sep + link;
    }).join('')}</nav>`;
}

/** 安全数值：防止 NaN/undefined/null */
function safeNumber(val, defaultVal) {
    if (val === undefined || val === null || val === '') return defaultVal || 0;
    var n = Number(val);
    return isNaN(n) ? (defaultVal || 0) : n;
}

/**
 * 通用输入对话框（替代原生 prompt）
 * @param {string} title - 对话框标题
 * @param {string} label - 输入框标签
 * @param {string} placeholder - 输入框占位文本
 * @param {string} textareaLabel2 - （可选）第二个输入框标签
 * @param {string} placeholder2 - （可选）第二个输入框占位文本
 * @returns {Promise<object|null>} - 返回 {value, value2} 或 null（取消）
 */
function showInputDialog(title, label, placeholder, textareaLabel2, placeholder2) {
    return new Promise((resolve) => {
        const overlay = document.createElement('div');
        overlay.className = 'modal-overlay';
        overlay.style.cssText = 'display:flex;align-items:center;justify-content:center;position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,0.5);z-index:9999';

        overlay.innerHTML = `
            <div class="card" style="width:90%;max-width:480px;background:var(--color-bg);border-radius:var(--radius-md);box-shadow:0 8px 32px rgba(0,0,0,0.2)">
                <div class="card-header">
                    <h3 style="margin:0">${escapeHtml(title)}</h3>
                </div>
                <div class="card-body">
                    <div style="margin-bottom:var(--spacing-3)">
                        <label style="display:block;font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-bottom:var(--spacing-1)">${escapeHtml(label)}</label>
                        <textarea id="dialogInput1" style="width:100%;min-height:80px;padding:var(--spacing-2);border:1px solid var(--color-border);border-radius:var(--radius);font-size:var(--font-size);resize:vertical;box-sizing:border-box" placeholder="${escapeHtml(placeholder || '')}"></textarea>
                    </div>
                    ${textareaLabel2 ? `
                    <div style="margin-bottom:var(--spacing-3)">
                        <label style="display:block;font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-bottom:var(--spacing-1)">${escapeHtml(textareaLabel2)}</label>
                        <input id="dialogInput2" type="text" style="width:100%;padding:var(--spacing-2);border:1px solid var(--color-border);border-radius:var(--radius);font-size:var(--font-size);box-sizing:border-box" placeholder="${escapeHtml(placeholder2 || '')}" />
                    </div>
                    ` : ''}
                    <div style="display:flex;gap:var(--spacing-2);justify-content:flex-end">
                        <button class="btn btn-secondary" id="dialogCancel" style="padding:var(--spacing-2) var(--spacing-4)">取消</button>
                        <button class="btn btn-primary" id="dialogConfirm" style="padding:var(--spacing-2) var(--spacing-4)">确认</button>
                    </div>
                </div>
            </div>
        `;

        const close = (result) => {
            overlay.remove();
            resolve(result);
        };

        const confirm = () => {
            const val1 = document.getElementById('dialogInput1').value.trim();
            const val2 = textareaLabel2 ? document.getElementById('dialogInput2').value.trim() : '';
            if (!val1) return;
            close(textareaLabel2 ? { value: val1, value2: val2 } : { value: val1 });
        };

        document.getElementById('dialogCancel').onclick = () => close(null);
        document.getElementById('dialogConfirm').onclick = confirm;
        overlay.onclick = (e) => { if (e.target === overlay) close(null); };

        document.body.appendChild(overlay);
        setTimeout(() => document.getElementById('dialogInput1').focus(), 50);
    });
}

// ============ API 接口对象 ============

const API = {
    // Init
    health: () => api('/api/health'),
    importTemplates: () => api('/api/init/templates', { method: 'POST' }),
    getInitStatus: () => api('/api/init/status'),

    // Projects
    getProjects: () => api('/api/projects'),
    createProject: (data) => api('/api/projects', { method: 'POST', body: data }),
    getProject: (id) => api(`/api/projects/${id}`),
    updateProject: (id, data) => api(`/api/projects/${id}`, { method: 'PUT', body: data }),
    updateProjectStatus: (id, status) => api(`/api/projects/${id}/status`, { method: 'PATCH', body: { status } }),
    getProjectProgress: (id) => api(`/api/projects/${id}/progress`),

    // Stages
    getStages: (projectId) => api(`/api/projects/${projectId}/stages`),
    getStage: (id) => api(`/api/stages/${id}`),
    startStage: (id, data) => api(`/api/stages/${id}/start`, { method: 'POST', body: data }),
    completeStage: (id) => api(`/api/stages/${id}/complete`, { method: 'POST' }),
    updateStage: (id, data) => api(`/api/stages/${id}`, { method: 'PUT', body: data }),

    // Tasks
    getTasks: (stageId) => api(`/api/stages/${stageId}/tasks`),
    getTask: (id) => api(`/api/tasks/${id}`),
    startTask: (id, data) => api(`/api/tasks/${id}/start`, { method: 'POST', body: data }),
    pauseTask: (id, data) => api(`/api/tasks/${id}/pause`, { method: 'POST', body: data }),
    resumeTask: (id, data) => api(`/api/tasks/${id}/resume`, { method: 'POST', body: data }),
    submitTask: (id, data) => api(`/api/tasks/${id}/submit`, { method: 'POST', body: data }),
    skipTask: (id, data) => api(`/api/tasks/${id}/skip`, { method: 'POST', body: data }),
    addTaskLog: (id, data) => api(`/api/tasks/${id}/logs`, { method: 'POST', body: data }),
    getTaskLogs: (id) => api(`/api/tasks/${id}/logs`),
    resubmitTask: (id, data) => api(`/api/tasks/${id}/resubmit`, { method: 'POST', body: data }),
    updateTask: (id, data) => api(`/api/tasks/${id}`, { method: 'PUT', body: data }),

    // Checklists
    getChecklists: (taskId) => api(`/api/tasks/${taskId}/checklists`),
    submitChecklists: (taskId, data) => api(`/api/tasks/${taskId}/checklists/submit`, { method: 'POST', body: data }),
    getChecklistHistory: (taskId) => api(`/api/tasks/${taskId}/checklists/history`),

    // Issues
    getIssues: (projectId, params) => api(`/api/projects/${projectId}/issues` + buildQuery(params)),
    getIssue: (id) => api(`/api/issues/${id}`),
    createIssue: (projectId, data) => api(`/api/projects/${projectId}/issues`, { method: 'POST', body: data }),
    assignIssue: (id, data) => api(`/api/issues/${id}/assign`, { method: 'POST', body: data }),
    submitIssueReview: (id, data) => api(`/api/issues/${id}/submit-review`, { method: 'POST', body: data }),
    approveIssue: (id, data) => api(`/api/issues/${id}/approve`, { method: 'POST', body: data }),
    rejectIssue: (id, data) => api(`/api/issues/${id}/reject`, { method: 'POST', body: data }),
    closeIssue: (id, data) => api(`/api/issues/${id}/close`, { method: 'POST', body: data }),

    // Templates
    getStageTemplates: () => api('/api/templates/stages'),
    getTaskTemplates: (stageId) => api(`/api/templates/stages/${stageId}/tasks`),

    // Images (D8.1)
    getImages: (projectId, params) => api(`/api/projects/${projectId}/images` + buildQuery(params)),
    getImageStats: (projectId) => api(`/api/projects/${projectId}/images/stats`),
    getImage: (id) => api(`/api/images/${id}`),
    updateImage: (id, data) => api(`/api/images/${id}`, { method: 'PUT', body: data }),
    deleteImage: (id) => api(`/api/images/${id}`, { method: 'DELETE' }),
    imageUrl: (id) => `/api/images/${id}/file`,

    // Events (D8.2)
    getEvents: (projectId, params) => api(`/api/projects/${projectId}/events` + buildQuery(params)),
    getEventStats: (projectId) => api(`/api/projects/${projectId}/events/stats`),
    createEvent: (projectId, data) => api(`/api/projects/${projectId}/events`, { method: 'POST', body: data }),
    getEvent: (id) => api(`/api/events/${id}`),
    updateEvent: (id, data) => api(`/api/events/${id}`, { method: 'PUT', body: data }),
    deleteEvent: (id) => api(`/api/events/${id}`, { method: 'DELETE' }),
    // Materials (D8.3)
    getMaterials: (projectId, params) => api(`/api/projects/${projectId}/materials` + buildQuery(params)),
    getMaterialStats: (projectId) => api(`/api/projects/${projectId}/materials/stats`),
    createMaterial: (projectId, data) => api(`/api/projects/${projectId}/materials`, { method: 'POST', body: data }),
    getMaterial: (id) => api(`/api/materials/${id}`),
    updateMaterial: (id, data) => api(`/api/materials/${id}`, { method: 'PUT', body: data }),
    deleteMaterial: (id) => api(`/api/materials/${id}`, { method: 'DELETE' }),
    // Expenses (D8.4)
    getExpenses: (projectId, params) => api(`/api/projects/${projectId}/expenses` + buildQuery(params)),
    getExpenseStats: (projectId) => api(`/api/projects/${projectId}/expenses/stats`),
    createExpense: (projectId, data) => api(`/api/projects/${projectId}/expenses`, { method: 'POST', body: data }),
    getExpense: (id) => api(`/api/expenses/${id}`),
    updateExpense: (id, data) => api(`/api/expenses/${id}`, { method: 'PUT', body: data }),
    deleteExpense: (id) => api(`/api/expenses/${id}`, { method: 'DELETE' }),
    // Dashboard (D8.6)
    getDashboardStats: (projectId) => api(`/api/projects/${projectId}/dashboard/stats`),
    getDashboardSummary: () => api('/api/dashboard/summary'),
};

// ============ D9.2+D9.4: 版本号与GIT号（弱化显示） ============

var APP_VERSION = 'v1.0';
var GIT_HASH = 'd10.1';

// 自动在导航栏右侧注入版本号（D9.4: 弱化显示，不抢占视觉）
(function injectVersionBadge() {
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', injectVersionBadge);
        return;
    }
    var navRight = document.querySelector('.navbar-right');
    if (navRight && !navRight.querySelector('.version-badge')) {
        var badge = document.createElement('span');
        badge.className = 'version-badge';
        badge.textContent = APP_VERSION + ' (' + GIT_HASH + ')';
        navRight.insertBefore(badge, navRight.firstChild);
    }
})();