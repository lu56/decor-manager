import { createRouter, createWebHistory } from 'vue-router'
import DefaultLayout from '@/layouts/DefaultLayout.vue'

const routes = [
  // V2.5.0 登录页（无布局，独立页面）
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { title: '登录', public: true },
  },
  // V3.0.0 支出台账独立子系统（独立布局/独立登录/独立账号，与主系统零关联）
  {
    path: '/payout',
    component: () => import('@/payout/layout/PayoutLayout.vue'),
    meta: { payout: true },
    children: [
      { path: '', name: 'PayoutHome', component: () => import('@/payout/views/DashboardView.vue'), meta: { title: '费用概览', payout: true } },
      { path: 'expenses', name: 'PayoutExpenses', component: () => import('@/payout/views/ExpenseListView.vue'), meta: { title: '费用记录', payout: true } },
      { path: 'expenses/:id', name: 'PayoutExpenseDetail', component: () => import('@/payout/views/ExpenseDetailView.vue'), meta: { title: '费用详情', payout: true } },
      { path: 'stats', name: 'PayoutStats', component: () => import('@/payout/views/StatsView.vue'), meta: { title: '统计分析', payout: true } },
      { path: 'settings', name: 'PayoutSettings', component: () => import('@/payout/views/SettingsView.vue'), meta: { title: '台账设置', payout: true } },
    ],
  },
  {
    path: '/payout/login',
    name: 'PayoutLogin',
    component: () => import('@/payout/views/PayoutLogin.vue'),
    meta: { title: '台账登录', payout: true },
  },
  {
    path: '/',
    component: DefaultLayout,
    redirect: '/home',
    children: [
      { path: 'home', name: 'Home', component: () => import('@/views/HomeView.vue'), meta: { title: '首页', icon: 'House' } },
      { path: 'project/create', name: 'ProjectCreate', component: () => import('@/views/project/CreateView.vue'), meta: { title: '创建项目', icon: 'Plus' } },
      { path: 'project/:id', name: 'ProjectDetail', component: () => import('@/views/project/DetailView.vue'), meta: { title: '项目详情' } },
      { path: 'plan', name: 'Plan', component: () => import('@/views/PlanView.vue'), meta: { title: '装修计划', icon: 'Calendar' } },
      { path: 'expense', name: 'Expense', component: () => import('@/views/ExpenseView.vue'), meta: { title: '费用管理', icon: 'Money' } },
      { path: 'gallery', name: 'Gallery', component: () => import('@/views/GalleryView.vue'), meta: { title: '图片档案', icon: 'Picture' } },
      { path: 'issue', name: 'Issue', component: () => import('@/views/IssueView.vue'), meta: { title: '问题管理', icon: 'Warning' } },
      { path: 'event', name: 'Event', component: () => import('@/views/EventView.vue'), meta: { title: '事件记录', icon: 'Clock' } },
      { path: 'material', name: 'Material', component: () => import('@/views/MaterialView.vue'), meta: { title: '材料档案', icon: 'Box' } },
      { path: 'checklist', name: 'Checklist', component: () => import('@/views/ChecklistView.vue'), meta: { title: '验收检查', icon: 'CircleCheck' } },
      { path: 'archive', name: 'Archive', component: () => import('@/views/archive/IndexView.vue'), meta: { title: '装修档案', icon: 'Folder' } },
      { path: 'archive/report', name: 'ArchiveReport', component: () => import('@/views/archive/ReportView.vue'), meta: { title: '装修总结' } },
      { path: 'about', name: 'About', component: () => import('@/views/AboutView.vue'), meta: { title: '关于', icon: 'InfoFilled' } },
      { path: 'knowledge', name: 'Knowledge', component: () => import('@/views/KnowledgeView.vue'), meta: { title: '知识搜索', icon: 'Search' } },
      { path: 'knowledge/:id', name: 'KnowledgeDetail', component: () => import('@/views/KnowledgeDetailView.vue'), meta: { title: '知识详情' } },
      { path: 'global-search', name: 'GlobalSearch', component: () => import('@/views/GlobalSearchView.vue'), meta: { title: '全局搜索' } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// V2.5.0 路由守卫：非公开页面需登录；V2.6.0 payout 子系统自带鉴权（页面内 checkSession），主系统守卫不干涉
router.beforeEach(async (to) => {
  if (to.meta.public || to.meta.payout) return true
  const { useAuthStore } = await import('@/stores/auth')
  const auth = useAuthStore()
  if (!auth.loginChecked) {
    try {
      const s = await auth.checkSession()
      if (!s.loggedIn) return { name: 'Login' }
    } catch {
      // 后端不可用时放行（可能还在启动），由页面请求的 401 兜底
    }
  } else if (!auth.isAuthenticated) {
    return { name: 'Login' }
  }
  return true
})

// V3.0.1 冷启动回概览：新会话初次进入（主屏图标/外部链接，navigation type=navigate）时，
// 若落在台账子页（统计/费用/设置等）则回到「费用概览」；页面内刷新（reload）保留当前页。
let firstNavDone = false
router.beforeEach((to) => {
  if (firstNavDone) return true
  firstNavDone = true
  const navType = (performance.getEntriesByType('navigation')[0] || {}).type
  if (navType !== 'navigate') return true
  if (to.path.startsWith('/payout') && to.path !== '/payout' && to.path !== '/payout/login') {
    return { path: '/payout', replace: true }
  }
  return true
})

// 设置页面标题（台账子系统单独品牌后缀）
router.afterEach((to) => {
  const suffix = to.meta.payout ? '家庭装修费用台账' : '新房装修数字管家'
  document.title = (to.meta.title ? to.meta.title + ' - ' : '') + suffix
})

export default router
