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
            'font-size:14px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;';
        document.body.prepend(bar);
    }
    bar.textContent = msg;
    bar.style.display = 'block';
    clearTimeout(bar._timer);
    bar._timer = setTimeout(() => { bar.style.display = 'none'; }, 3000);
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

/** 项目状态文本 */
function statusText(status) {
    const map = { preparing: '筹备中', in_progress: '施工中', completed: '已完工', paused: '已暂停' };
    return map[status] || status || '';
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

// ============ D9.2: 版本号与GIT号 ============

var APP_VERSION = 'v9.2';
var GIT_HASH = '7a2dc69';

// 自动在导航栏右侧注入版本号
(function injectVersionBadge() {
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', injectVersionBadge);
        return;
    }
    var navRight = document.querySelector('.navbar-right');
    if (navRight && !navRight.querySelector('.app-version-badge')) {
        var badge = document.createElement('span');
        badge.className = 'app-version-badge';
        badge.style.cssText = 'font-size:11px;color:var(--color-text-secondary);margin-right:8px;opacity:0.7;white-space:nowrap';
        badge.textContent = APP_VERSION + ' (' + GIT_HASH + ')';
        navRight.insertBefore(badge, navRight.firstChild);
    }
})();