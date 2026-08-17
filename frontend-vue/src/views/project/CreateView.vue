<template>
  <div class="page-container">
    <el-card shadow="never" class="create-card">
      <template #header>
        <span class="card-title">创建装修项目</span>
      </template>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
        label-position="top"
        @submit.prevent="handleSubmit"
      >
        <!-- 项目信息（必填区） -->
        <div class="form-section">
          <el-form-item label="项目名称" prop="name">
            <el-input v-model="form.name" placeholder="例如：XX小区新房装修" />
          </el-form-item>
          <el-form-item label="小区名称" prop="community">
            <el-input v-model="form.community" placeholder="小区名称" />
          </el-form-item>
          <el-form-item label="装修方式" prop="renovation_type">
            <el-select v-model="form.renovation_type" placeholder="请选择装修方式" style="width: 100%">
              <el-option label="全包" value="full" />
              <el-option label="半包" value="half" />
              <el-option label="清包" value="labor_only" />
              <el-option label="自装" value="self" />
            </el-select>
          </el-form-item>
        </div>

        <!-- 更多信息（选填区，默认折叠） -->
        <el-collapse v-model="optionalExpanded" class="optional-collapse">
          <el-collapse-item name="optional" title="更多信息（选填）">
            <!-- 房屋信息 -->
            <div class="form-section">
              <div class="form-section-title">房屋信息</div>
              <el-row :gutter="16">
                <el-col :xs="24" :sm="12">
                  <el-form-item label="楼栋">
                    <el-input v-model="form.building" placeholder="例如：1栋" />
                  </el-form-item>
                </el-col>
                <el-col :xs="24" :sm="12">
                  <el-form-item label="房号">
                    <el-input v-model="form.room_no" placeholder="例如：101" />
                  </el-form-item>
                </el-col>
              </el-row>
              <el-row :gutter="16">
                <el-col :xs="24" :sm="12">
                  <el-form-item label="户型">
                    <el-input v-model="form.layout" placeholder="例如：三室两厅" />
                  </el-form-item>
                </el-col>
                <el-col :xs="24" :sm="12">
                  <el-form-item label="交付状态">
                    <el-select v-model="form.delivery_status" placeholder="请选择" clearable style="width: 100%">
                      <el-option label="毛坯" value="毛坯" />
                      <el-option label="简装" value="简装" />
                      <el-option label="精装" value="精装" />
                      <el-option label="二手房" value="二手房" />
                    </el-select>
                  </el-form-item>
                </el-col>
              </el-row>
              <el-row :gutter="16">
                <el-col :xs="24" :sm="12">
                  <el-form-item label="建筑面积 (m²)">
                    <el-input-number v-model="form.gross_area" :controls="false" :precision="2" placeholder="建筑面积" style="width: 100%" />
                  </el-form-item>
                </el-col>
                <el-col :xs="24" :sm="12">
                  <el-form-item label="套内面积 (m²)">
                    <el-input-number v-model="form.net_area" :controls="false" :precision="2" placeholder="套内面积" style="width: 100%" />
                  </el-form-item>
                </el-col>
              </el-row>
              <el-row :gutter="16">
                <el-col :xs="24" :sm="12">
                  <el-form-item label="楼层">
                    <el-input-number v-model="form.floor" :controls="false" placeholder="楼层" style="width: 100%" />
                  </el-form-item>
                </el-col>
                <el-col :xs="24" :sm="12">
                  <el-form-item label="朝向">
                    <el-input v-model="form.facing" placeholder="例如：南北通透" />
                  </el-form-item>
                </el-col>
              </el-row>
            </div>

            <!-- 装修目标 -->
            <div class="form-section">
              <div class="form-section-title">装修目标</div>
              <el-form-item label="装修目标">
                <el-input v-model="form.renovation_goal" type="textarea" :rows="3" placeholder="例如：简约现代风，注重收纳和环保" />
              </el-form-item>
            </div>

            <!-- 预算 -->
            <div class="form-section">
              <div class="form-section-title">预算</div>
              <el-row :gutter="16">
                <el-col :xs="24" :sm="8">
                  <el-form-item label="总预算 (元)">
                    <el-input-number v-model="form.budget_total" :controls="false" :precision="2" placeholder="总预算" style="width: 100%" />
                  </el-form-item>
                </el-col>
                <el-col :xs="24" :sm="8">
                  <el-form-item label="预算下限 (元)">
                    <el-input-number v-model="form.budget_lower" :controls="false" :precision="2" placeholder="预算下限" style="width: 100%" />
                  </el-form-item>
                </el-col>
                <el-col :xs="24" :sm="8">
                  <el-form-item label="预算上限 (元)">
                    <el-input-number v-model="form.budget_upper" :controls="false" :precision="2" placeholder="预算上限" style="width: 100%" />
                  </el-form-item>
                </el-col>
              </el-row>
            </div>

            <!-- 时间安排 -->
            <div class="form-section">
              <div class="form-section-title">时间安排</div>
              <el-row :gutter="16">
                <el-col :xs="24" :sm="12">
                  <el-form-item label="计划开工日期">
                    <el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
                  </el-form-item>
                </el-col>
                <el-col :xs="24" :sm="12">
                  <el-form-item label="计划完工日期">
                    <el-date-picker v-model="form.expected_end_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
                  </el-form-item>
                </el-col>
              </el-row>
            </div>
          </el-collapse-item>
        </el-collapse>

        <!-- 提交按钮 -->
        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="handleSubmit">创建项目</el-button>
          <el-button @click="router.push('/home')">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { projectApi } from '@/api/project'
import { useProjectStore } from '@/stores/project'

const router = useRouter()
const projectStore = useProjectStore()
const formRef = ref()
const submitting = ref(false)
const optionalExpanded = ref([])  // 选填区折叠状态，默认收起

// 表单数据（对齐 V1.0 project.js handleSubmit 的 data 结构）
const form = reactive({
  name: '',
  community: '',
  building: '',
  room_no: '',
  layout: '',
  gross_area: null,
  net_area: null,
  floor: null,
  facing: '',
  delivery_status: '',
  renovation_type: '',
  renovation_goal: '',
  budget_total: null,
  budget_lower: null,
  budget_upper: null,
  start_date: null,
  expected_end_date: null,
})

// 表单校验规则（对齐 V1.0 前端校验：name + community + renovation_type 必填）
const rules = {
  name: [{ required: true, message: '项目名称不能为空', trigger: 'blur' }],
  community: [{ required: true, message: '小区名称不能为空', trigger: 'blur' }],
  renovation_type: [{ required: true, message: '请选择装修方式', trigger: 'change' }],
}

async function handleSubmit() {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
  } catch {
    return // 校验不通过，el-form 自动显示错误
  }

  submitting.value = true

  // 组装请求体（对齐 V1.0 project.js data 结构）
  const data = {
    name: form.name.trim(),
    house_info: {
      community: form.community.trim(),
      building: form.building.trim(),
      room_no: form.room_no.trim(),
      gross_area: form.gross_area,
      net_area: form.net_area,
      layout: form.layout.trim(),
      floor: form.floor,
      facing: form.facing.trim(),
      delivery_status: form.delivery_status,
    },
    renovation_type: form.renovation_type,
    renovation_goal: form.renovation_goal.trim(),
    budget_total: form.budget_total,
    budget_lower: form.budget_lower,
    budget_upper: form.budget_upper,
    start_date: form.start_date || null,
    expected_end_date: form.expected_end_date || null,
  }

  try {
    const result = await projectApi.create(data)

    if (result && result.id) {
      ElMessage.success(`项目创建成功，已生成${result.stage_count || 13}个阶段、${result.task_count || 78}个任务`)
      projectStore.setCurrentProjectId(result.id)
      router.push({ path: '/plan', query: { project_id: result.id } })
    }
  } catch (err) {
    // Axios 拦截器已统一 ElMessage.error
  } finally {
    submitting.value = false
  }
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.create-card {
  max-width: 800px;
  margin: 0 auto;
  border-radius: $radius;

  .card-title {
    font-size: $font-size-xl;
    font-weight: 600;
  }
}

.form-section {
  margin-bottom: $spacing-4;

  .form-section-title {
    font-size: $font-size;
    font-weight: 600;
    margin-bottom: $spacing-3;
    padding-bottom: $spacing-2;
    border-bottom: 1px solid $color-border;
    color: $color-primary;
  }
}

.optional-collapse {
  margin-bottom: $spacing-4;

  :deep(.el-collapse-item__header) {
    font-size: $font-size;
    font-weight: 600;
    color: $color-text-secondary;
    border-bottom: 1px solid $color-border;
  }

  :deep(.el-collapse-item__content) {
    padding-top: $spacing-3;
  }
}

:deep(.el-input-number) {
  .el-input__inner {
    text-align: left;
  }
}
</style>
