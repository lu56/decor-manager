/**
 * gallery.js - 图片浏览页逻辑 (D8.1)
 * 对应页面：pages/gallery.html
 * 职责：上传图片、按分类筛选、时间排序、图片网格浏览、详情弹窗（含关联事件+跳转）、删除
 */

let _projectId = null;
let _allImages = [];
let _filterCategory = null;  // null = 全部
let _uploadModal = null;

const CATEGORIES = [
    { key: '准备', label: '准备阶段', icon: '📋' },
    { key: '拆改', label: '拆改阶段', icon: '🔨' },
    { key: '水电', label: '水电阶段', icon: '⚡' },
    { key: '泥木', label: '泥木阶段', icon: '🧱' },
    { key: '油工', label: '油工阶段', icon: '🎨' },
    { key: '安装', label: '安装阶段', icon: '🔧' },
    { key: '验收', label: '验收阶段', icon: '✅' },
];

document.addEventListener('DOMContentLoaded', async () => {
    checkAuth();
    highlightNav();
    _projectId = getQueryParam('id');
    if (!_projectId) {
        document.getElementById('app').innerHTML =
            '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">缺少项目ID参数</div><div class="empty-desc">请从项目页面进入图片档案</div><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }
    await loadGallery();
});

// ============ 加载数据 ============

async function loadGallery() {
    const app = document.getElementById('app');
    showLoading();

    // 先获取项目信息（用于面包屑）
    const project = await API.getProject(_projectId);
    if (!project) {
        hideLoading();
        app.innerHTML = '<div class="empty-state-enhanced"><div class="empty-icon">⚠️</div><div class="empty-title">项目不存在或加载失败</div><div class="empty-desc">请确认项目信息后重试</div><a href="/pages/index.html" class="btn btn-primary">返回首页</a></div>';
        return;
    }

    await loadImages();
    hideLoading();
    renderPage(project);
}

async function loadImages() {
    const params = {};
    if (_filterCategory) params.category = _filterCategory;
    const data = await API.getImages(_projectId, params);
    _allImages = data ? (data.list || []) : [];
}

// ============ 渲染 ============

function renderPage(project) {
    const app = document.getElementById('app');
    const projectName = escapeHtml(project.name);

    app.innerHTML = `
        ${renderBreadcrumb([
            { label: '首页', href: '/pages/index.html' },
            { label: projectName, href: `/pages/project_detail.html?id=${_projectId}` },
            { label: '装修档案', href: `/pages/archive.html?id=${_projectId}` },
            { label: '图片浏览' },
        ])}
        <div class="card">
            <div class="card-header">
                <h2>🖼️ 装修图片</h2>
                <button class="btn btn-primary" onclick="openUploadModal()">📤 上传图片</button>
            </div>
            <div class="filter-chips" id="categoryChips">
                ${renderCategoryChips()}
            </div>
            <p id="galleryCount" style="margin-top:var(--spacing-3);font-size:var(--font-size-sm);color:var(--color-text-secondary)">
                共 ${_allImages.length} 张图片
            </p>
        </div>
        <div id="imageArchiveContainer"></div>
        <div id="imageGridContainer">
            ${renderImageGrid()}
        </div>
        <div id="uploadModalContainer"></div>
        <div id="detailModalContainer"></div>
    `;

    // D8.13: 异步加载图片按阶段归档
    loadImageArchive();
}

function renderCategoryChips() {
    let chips = `<div class="filter-chip ${_filterCategory === null ? 'active' : ''}" onclick="setFilterCategory(null)">全部</div>`;
    for (const cat of CATEGORIES) {
        chips += `<div class="filter-chip ${_filterCategory === cat.key ? 'active' : ''}" onclick="setFilterCategory('${cat.key}')">${cat.icon} ${cat.label}</div>`;
    }
    return chips;
}

function renderImageGrid() {
    if (_allImages.length === 0) {
        return `
            <div class="empty-state-enhanced">
                <div class="empty-icon">📷</div>
                <div class="empty-title">暂未上传装修照片</div>
                <div class="empty-desc">记录施工过程，方便以后复盘</div>
                <button class="btn btn-primary" onclick="openUploadModal()">+ 上传照片</button>
            </div>
        `;
    }

    return `
        <div class="gallery-grid">
            ${_allImages.map(img => renderImageCard(img)).join('')}
        </div>
    `;
}

function renderImageCard(img) {
    const imgUrl = API.imageUrl(img.id);
    const catLabel = CATEGORIES.find(c => c.key === img.category)?.label || img.category;
    const subCat = img.sub_category ? ` / ${escapeHtml(img.sub_category)}` : '';
    const desc = img.description ? escapeHtml(img.description) : escapeHtml(img.file_name);
    const timeStr = img.taken_time ? formatDate(img.taken_time) : formatDate(img.created_at);

    return `
        <div class="gallery-card" onclick="openDetailModal('${img.id}')">
            <div class="gallery-thumb">
                <img src="${imgUrl}" alt="${escapeHtml(img.file_name)}" loading="lazy">
            </div>
            <div class="gallery-meta">
                <span class="badge badge-default">${escapeHtml(catLabel)}${subCat}</span>
                <span class="gallery-time">${timeStr}</span>
            </div>
            <p class="gallery-desc">${desc}</p>
        </div>
    `;
}

// ============ 筛选 ============

async function setFilterCategory(cat) {
    _filterCategory = cat;
    showLoading();
    await loadImages();
    hideLoading();

    // 只更新 chips 和网格
    document.getElementById('categoryChips').innerHTML = renderCategoryChips();
    document.getElementById('imageGridContainer').innerHTML = renderImageGrid();
}

// ============ D8.13: 图片按阶段归档 ============

async function loadImageArchive() {
    const container = document.getElementById('imageArchiveContainer');
    if (!container) return;

    try {
        const dash = await API.getDashboardStats(_projectId).catch(() => null);
        if (!dash || !dash.image_archive) {
            container.innerHTML = '';
            return;
        }

        const archive = dash.image_archive;
        const totalImages = archive.reduce((sum, a) => sum + (a.image_count || 0), 0);
        if (totalImages === 0) {
            container.innerHTML = '';
            return;
        }

        const maxCount = Math.max(...archive.map(a => a.image_count || 0), 1);

        const stageItems = archive.map(a => {
            const pct = Math.round((a.image_count || 0) / maxCount * 100);
            const hasImages = (a.image_count || 0) > 0;
            return `
                <div style="display:flex;align-items:center;gap:var(--spacing-2);padding:6px 0;${hasImages ? '' : 'opacity:0.5'}">
                    <div style="width:100px;font-size:var(--font-size-sm);font-weight:600;flex-shrink:0">${escapeHtml(a.stage_name)}</div>
                    <div style="flex:1;height:20px;background:var(--color-bg);border-radius:4px;overflow:hidden;position:relative">
                        <div style="width:${pct}%;height:100%;background:var(--color-primary);border-radius:4px;transition:width .3s"></div>
                    </div>
                    <div style="width:50px;text-align:right;font-size:var(--font-size-sm);font-weight:600;flex-shrink:0">${a.image_count}</div>
                </div>
            `;
        }).join('');

        container.innerHTML = `
            <div class="card">
                <div class="card-header"><h2>📁 按阶段归档</h2></div>
                <div class="card-body">
                    ${stageItems}
                </div>
            </div>
        `;
    } catch (e) {
        container.innerHTML = '';
    }
}

// ============ 上传弹窗 ============

async function openUploadModal() {
    const container = document.getElementById('uploadModalContainer');

    // 加载项目已有事件列表
    const eventsData = await API.getEvents(_projectId, { page: 1, page_size: 100 });
    const events = eventsData ? (eventsData.list || []) : [];

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeUploadModal()">
            <div class="modal">
                <div class="modal-header">
                    <h3>📤 上传图片</h3>
                    <button class="modal-close" onclick="closeUploadModal()">×</button>
                </div>
                <div class="modal-body">
                    <div class="form-group">
                        <label>选择图片 <span class="required">*</span></label>
                        <input type="file" id="uploadFile" accept="image/jpeg,image/png,image/webp,image/gif,image/bmp,image/heic"
                               style="border:none;padding:0">
                        <p style="font-size:var(--font-size-sm);color:var(--color-text-secondary);margin-top:var(--spacing-1)">
                           支持 JPG/PNG/WebP/GIF/BMP/HEIC，最大 20MB
                        </p>
                    </div>
                    <div class="form-group">
                        <label>分类 <span class="required">*</span></label>
                        <select id="uploadCategory">
                            ${CATEGORIES.map(c => `<option value="${c.key}">${c.icon} ${c.label}</option>`).join('')}
                        </select>
                    </div>
                    <div class="form-group">
                        <label>子分类（可选）</label>
                        <input type="text" id="uploadSubCategory" placeholder="如：开槽、布线、水管">
                    </div>
                    <div class="form-group">
                        <label>关联事件（可选）</label>
                        <div style="display:flex;gap:var(--spacing-2);align-items:center">
                            <select id="uploadEvent" style="flex:1">
                                <option value="">不关联事件</option>
                                ${events.map(ev => `<option value="${ev.id}">${escapeHtml(ev.event_time ? formatDate(ev.event_time) : '')} | ${escapeHtml(ev.title)}</option>`).join('')}
                            </select>
                            <button type="button" class="btn btn-outline btn-sm" onclick="toggleNewEventForm()">➕ 新建</button>
                        </div>
                        <div id="newEventForm" style="display:none;margin-top:var(--spacing-2)">
                            <div style="display:flex;gap:var(--spacing-2)">
                                <input type="text" id="newEventTitle" placeholder="事件标题" style="flex:1">
                                <select id="newEventType" style="flex:1">
                                    <option value="施工记录">施工记录</option>
                                    <option value="材料购买">材料购买</option>
                                    <option value="材料收货">材料收货</option>
                                    <option value="验收记录">验收记录</option>
                                    <option value="问题记录">问题记录</option>
                                    <option value="费用记录">费用记录</option>
                                </select>
                            </div>
                            <button type="button" class="btn btn-primary btn-sm" style="margin-top:var(--spacing-2)" onclick="createEventForUpload()">创建事件</button>
                        </div>
                    </div>
                    <div class="form-group">
                        <label>描述（可选）</label>
                        <textarea id="uploadDescription" placeholder="图片说明" style="min-height:60px"></textarea>
                    </div>
                </div>
                <div class="modal-footer">
                    <button class="btn btn-outline" onclick="closeUploadModal()">取消</button>
                    <button class="btn btn-primary" id="uploadBtn" onclick="doUpload()">上传</button>
                </div>
            </div>
        </div>
    `;
}

function toggleNewEventForm() {
    const form = document.getElementById('newEventForm');
    form.style.display = form.style.display === 'none' ? 'block' : 'none';
}

async function createEventForUpload() {
    const title = document.getElementById('newEventTitle').value.trim();
    if (!title) { showError('请输入事件标题'); return; }

    const eventType = document.getElementById('newEventType').value;
    const result = await API.createEvent(_projectId, { title, event_type: eventType });
    if (result) {
        showSuccess('事件创建成功');
        // 将新事件加入下拉框并选中
        const select = document.getElementById('uploadEvent');
        const opt = document.createElement('option');
        opt.value = result.id;
        opt.textContent = `${formatDate(result.event_time)} | ${title}`;
        opt.selected = true;
        select.appendChild(opt);
        document.getElementById('newEventTitle').value = '';
        toggleNewEventForm();
    }
}

function closeUploadModal() {
    document.getElementById('uploadModalContainer').innerHTML = '';
}

async function doUpload() {
    const fileInput = document.getElementById('uploadFile');
    const file = fileInput.files[0];
    if (!file) {
        showError('请选择图片文件');
        return;
    }

    // D9.5: 文件大小校验（20MB）
    const MAX_FILE_SIZE = 20 * 1024 * 1024;
    if (file.size > MAX_FILE_SIZE) {
        showError('文件大小不能超过 20MB，当前 ' + (file.size / 1024 / 1024).toFixed(1) + 'MB');
        return;
    }

    // D9.5: 文件类型校验
    const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'image/bmp', 'image/heic'];
    if (!ALLOWED_TYPES.includes(file.type)) {
        showError('仅支持 JPG/PNG/WebP/GIF/BMP/HEIC 格式');
        return;
    }

    const category = document.getElementById('uploadCategory').value;
    const subCategory = document.getElementById('uploadSubCategory').value.trim() || undefined;
    const description = document.getElementById('uploadDescription').value.trim() || undefined;
    const eventId = document.getElementById('uploadEvent') ? document.getElementById('uploadEvent').value : '';

    const btn = document.getElementById('uploadBtn');
    btn.disabled = true;
    btn.textContent = '上传中...';

    // 构造 FormData
    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', category);
    if (subCategory) formData.append('sub_category', subCategory);
    if (description) formData.append('description', description);
    if (eventId) formData.append('event_id', eventId);

    try {
        const resp = await fetch(`/api/projects/${_projectId}/images/upload`, {
            method: 'POST',
            headers: { 'X-API-Key': getApiKey() },
            body: formData,
        });
        const data = await resp.json();

        if (data.code !== 0) {
            showError(data.msg || '上传失败');
            btn.disabled = false;
            btn.textContent = '上传';
            return;
        }

        showSuccess('图片上传成功');
        closeUploadModal();

        // 重新加载图片列表
        showLoading();
        await loadImages();
        hideLoading();
        document.getElementById('imageGridContainer').innerHTML = renderImageGrid();

        // 更新图片数量
        const countEl = document.getElementById('galleryCount');
        if (countEl) countEl.textContent = `共 ${_allImages.length} 张图片`;

    } catch (err) {
        showError('上传失败：网络错误');
    }

    btn.disabled = false;
    btn.textContent = '上传';
}

// ============ 详情弹窗 ============

async function openDetailModal(imageId) {
    const container = document.getElementById('detailModalContainer');
    container.innerHTML = `
        <div class="modal-overlay">
            <div class="modal" style="max-width:700px">
                <div class="modal-header">
                    <h3>图片详情</h3>
                    <button class="modal-close" onclick="closeDetailModal()">×</button>
                </div>
                <div class="modal-body" style="text-align:center">
                    <p style="color:var(--color-text-secondary)">加载中...</p>
                </div>
            </div>
        </div>
    `;

    const img = await API.getImage(imageId);
    if (!img) {
        closeDetailModal();
        return;
    }

    const catLabel = CATEGORIES.find(c => c.key === img.category)?.label || img.category;
    const imgUrl = API.imageUrl(img.id);
    const sizeStr = img.file_size ? `${(img.file_size / 1024).toFixed(1)} KB` : '-';
    const timeStr = img.taken_time ? formatDate(img.taken_time) : formatDate(img.created_at);

    // D8.11: 关联任务/阶段/事件信息（含跳转链接）
    let relatedHtml = '';
    if (img.task_id && img.task_name) {
        // 查找 task 所在的 stage_id（img.stage_id 可用）
        const stageLink = img.stage_id ? `&stage_id=${img.stage_id}` : '';
        relatedHtml += `
            <div class="info-item">
                <div class="info-label">所属任务</div>
                <div class="info-value" style="font-size:var(--font-size)">
                    <a href="/pages/plan.html?stage_id=${img.stage_id || ''}&project_id=${_projectId}${stageLink}" style="color:var(--color-primary);text-decoration:underline">🔨 ${escapeHtml(img.task_name)}</a>
                </div>
            </div>`;
    }
    if (img.stage_id && img.stage_name) {
        relatedHtml += `
            <div class="info-item">
                <div class="info-label">所属阶段</div>
                <div class="info-value" style="font-size:var(--font-size)">
                    <a href="/pages/plan.html?stage_id=${img.stage_id}&project_id=${_projectId}" style="color:var(--color-primary);text-decoration:underline">🏗️ ${escapeHtml(img.stage_name)}</a>
                </div>
            </div>`;
    }
    if (img.event_id) {
        const eventTitle = img.event_title || '查看关联事件';
        const eventLink = `/pages/event.html?id=${_projectId}&highlight=${img.event_id}`;
        relatedHtml += `
            <div class="info-item">
                <div class="info-label">关联事件</div>
                <div class="info-value" style="font-size:var(--font-size)">
                    <a href="${eventLink}" style="color:var(--color-primary);text-decoration:underline">📋 ${escapeHtml(eventTitle)}</a>
                </div>
            </div>`;
    }

    // 上传时间
    const uploadTime = img.created_at ? formatDateTime(img.created_at) : '-';

    container.innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this) closeDetailModal()">
            <div class="modal" style="max-width:700px">
                <div class="modal-header">
                    <h3>图片详情</h3>
                    <button class="modal-close" onclick="closeDetailModal()">×</button>
                </div>
                <div class="modal-body">
                    <div style="margin-bottom:var(--spacing-4)">
                        <img src="${imgUrl}" alt="${escapeHtml(img.file_name)}"
                             style="max-width:100%;max-height:400px;border-radius:var(--radius-sm)">
                    </div>
                    <div class="info-grid">
                        <div class="info-item"><div class="info-label">文件名</div><div class="info-value" style="font-size:var(--font-size)">${escapeHtml(img.file_name)}</div></div>
                        <div class="info-item"><div class="info-label">分类</div><div class="info-value" style="font-size:var(--font-size)">${escapeHtml(catLabel)}${img.sub_category ? ' / ' + escapeHtml(img.sub_category) : ''}</div></div>
                        <div class="info-item"><div class="info-label">文件大小</div><div class="info-value" style="font-size:var(--font-size)">${sizeStr}</div></div>
                        <div class="info-item"><div class="info-label">拍摄时间</div><div class="info-value" style="font-size:var(--font-size)">${timeStr}</div></div>
                        <div class="info-item"><div class="info-label">上传时间</div><div class="info-value" style="font-size:var(--font-size)">${uploadTime}</div></div>
                        ${relatedHtml}
                    </div>
                    ${img.description ? `<p style="margin-top:var(--spacing-3)"><strong>描述：</strong>${escapeHtml(img.description)}</p>` : ''}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-danger" onclick="doDeleteImage('${img.id}')">🗑️ 删除</button>
                    <button class="btn btn-outline" onclick="closeDetailModal()">关闭</button>
                </div>
            </div>
        </div>
    `;
}

function closeDetailModal() {
    document.getElementById('detailModalContainer').innerHTML = '';
}

async function doDeleteImage(imageId) {
    if (!confirm('确定删除这张图片吗？删除后不可恢复。')) return;

    const result = await API.deleteImage(imageId);
    if (result !== null) {
        showSuccess('图片已删除');
        closeDetailModal();

        // 重新加载
        showLoading();
        await loadImages();
        hideLoading();
        document.getElementById('imageGridContainer').innerHTML = renderImageGrid();

        const countEl = document.getElementById('galleryCount');
        if (countEl) countEl.textContent = `共 ${_allImages.length} 张图片`;
    }
}
