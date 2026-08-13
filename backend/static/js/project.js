/**
 * project.js - 项目创建页逻辑
 * 对应页面：pages/project.html
 * 职责：创建项目表单、前端校验、提交、成功跳转
 */

document.addEventListener('DOMContentLoaded', () => {
    checkAuth();
    highlightNav();
    renderForm();
});

function renderForm() {
    const container = document.getElementById('projectForm');
    container.innerHTML = `
        <form id="createForm" onsubmit="handleSubmit(event)">
            <!-- 项目信息 -->
            <div class="form-section">
                <h3 class="form-section-title">项目信息</h3>
                <div class="form-group">
                    <label>项目名称 <span class="required">*</span></label>
                    <input type="text" id="name" placeholder="例如：XX小区新房装修" required>
                </div>
            </div>

            <!-- 房屋信息 -->
            <div class="form-section">
                <h3 class="form-section-title">房屋信息</h3>
                <div class="form-row">
                    <div class="form-group">
                        <label>小区名称 <span class="required">*</span></label>
                        <input type="text" id="community" placeholder="小区名称" required>
                    </div>
                    <div class="form-group">
                        <label>楼栋</label>
                        <input type="text" id="building" placeholder="例如：1栋">
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label>房号</label>
                        <input type="text" id="room_no" placeholder="例如：101">
                    </div>
                    <div class="form-group">
                        <label>户型</label>
                        <input type="text" id="layout" placeholder="例如：三室两厅">
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label>建筑面积 (m²)</label>
                        <input type="number" id="gross_area" placeholder="建筑面积" step="0.01">
                    </div>
                    <div class="form-group">
                        <label>套内面积 (m²)</label>
                        <input type="number" id="net_area" placeholder="套内面积" step="0.01">
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label>楼层</label>
                        <input type="number" id="floor" placeholder="楼层">
                    </div>
                    <div class="form-group">
                        <label>朝向</label>
                        <input type="text" id="facing" placeholder="例如：南北通透">
                    </div>
                </div>
                <div class="form-group">
                    <label>交付状态</label>
                    <select id="delivery_status">
                        <option value="">请选择</option>
                        <option value="毛坯">毛坯</option>
                        <option value="简装">简装</option>
                        <option value="精装">精装</option>
                        <option value="二手房">二手房</option>
                    </select>
                </div>
            </div>

            <!-- 装修信息 -->
            <div class="form-section">
                <h3 class="form-section-title">装修信息</h3>
                <div class="form-group">
                    <label>装修方式 <span class="required">*</span></label>
                    <select id="renovation_type" required>
                        <option value="">请选择装修方式</option>
                        <option value="full">全包</option>
                        <option value="half">半包</option>
                        <option value="labor_only">清包</option>
                        <option value="self">自装</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>装修目标</label>
                    <textarea id="renovation_goal" placeholder="例如：简约现代风，注重收纳和环保"></textarea>
                </div>
            </div>

            <!-- 预算 -->
            <div class="form-section">
                <h3 class="form-section-title">预算</h3>
                <div class="form-row">
                    <div class="form-group">
                        <label>总预算 (元)</label>
                        <input type="number" id="budget_total" placeholder="总预算" step="0.01">
                    </div>
                    <div class="form-group">
                        <label>预算下限 (元)</label>
                        <input type="number" id="budget_lower" placeholder="预算下限" step="0.01">
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label>预算上限 (元)</label>
                        <input type="number" id="budget_upper" placeholder="预算上限" step="0.01">
                    </div>
                </div>
            </div>

            <!-- 时间 -->
            <div class="form-section">
                <h3 class="form-section-title">时间安排</h3>
                <div class="form-row">
                    <div class="form-group">
                        <label>计划开工日期</label>
                        <input type="date" id="start_date">
                    </div>
                    <div class="form-group">
                        <label>计划完工日期</label>
                        <input type="date" id="expected_end_date">
                    </div>
                </div>
            </div>

            <!-- 校验错误提示 -->
            <div id="formError" style="color:var(--color-danger);font-size:var(--font-size-sm);margin-bottom:var(--spacing-4);display:none"></div>

            <!-- 提交按钮 -->
            <div class="btn-group">
                <button type="submit" class="btn btn-primary" id="submitBtn">创建项目</button>
                <button type="button" class="btn btn-outline" onclick="window.location.href='/pages/index.html'">取消</button>
            </div>
        </form>
    `;
}

async function handleSubmit(e) {
    e.preventDefault();

    const errEl = document.getElementById('formError');
    errEl.style.display = 'none';

    // 读取表单值
    const name = document.getElementById('name').value.trim();
    const community = document.getElementById('community').value.trim();
    const renovation_type = document.getElementById('renovation_type').value;

    // 前端校验
    const errors = [];
    if (!name) errors.push('项目名称不能为空');
    if (!community) errors.push('小区名称不能为空');
    if (!renovation_type) errors.push('请选择装修方式');

    if (errors.length > 0) {
        errEl.textContent = errors.join('；');
        errEl.style.display = 'block';
        return;
    }

    // 组装请求体
    const data = {
        name,
        house_info: {
            community,
            building: document.getElementById('building').value.trim(),
            room_no: document.getElementById('room_no').value.trim(),
            gross_area: document.getElementById('gross_area').value ? parseFloat(document.getElementById('gross_area').value) : null,
            net_area: document.getElementById('net_area').value ? parseFloat(document.getElementById('net_area').value) : null,
            layout: document.getElementById('layout').value.trim(),
            floor: document.getElementById('floor').value ? parseInt(document.getElementById('floor').value) : null,
            facing: document.getElementById('facing').value.trim(),
            delivery_status: document.getElementById('delivery_status').value,
        },
        renovation_type,
        renovation_goal: document.getElementById('renovation_goal').value.trim(),
        budget_total: document.getElementById('budget_total').value ? parseFloat(document.getElementById('budget_total').value) : null,
        budget_lower: document.getElementById('budget_lower').value ? parseFloat(document.getElementById('budget_lower').value) : null,
        budget_upper: document.getElementById('budget_upper').value ? parseFloat(document.getElementById('budget_upper').value) : null,
        start_date: document.getElementById('start_date').value || null,
        expected_end_date: document.getElementById('expected_end_date').value || null,
    };

    // 禁用提交按钮
    const btn = document.getElementById('submitBtn');
    btn.disabled = true;
    btn.textContent = '创建中...';

    try {
        const result = await API.createProject(data);

        if (result && result.id) {
            const msg = `项目创建成功，已生成${result.stage_count || 13}个阶段、${result.task_count || 78}个任务`;
            showSuccess(msg);
            setTimeout(() => {
                window.location.href = `/pages/project_detail.html?id=${result.id}`;
            }, 2000);
        } else {
            btn.disabled = false;
            btn.textContent = '创建项目';
        }
    } catch (err) {
        btn.disabled = false;
        btn.textContent = '创建项目';
        showError('创建失败：' + err.message);
    }
}
