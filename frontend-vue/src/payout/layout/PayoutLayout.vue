<template>
  <div class="payout-app">
    <!-- 顶栏 -->
    <header class="po-top">
      <div class="po-top-inner">
        <RouterLink to="/payout" class="po-brand">
          <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-8 9 8"/><path d="M5 9.5V21h14V9.5"/><path d="M9.5 21v-6h5v6"/></svg>
          <span>家庭装修费用台账</span>
        </RouterLink>
        <nav class="po-nav">
          <RouterLink to="/payout" end class="po-nav-link" :class="{ on: isActive('/payout', true) }">概览</RouterLink>
          <RouterLink to="/payout/expenses" class="po-nav-link" :class="{ on: isActive('/payout/expenses') }">费用记录</RouterLink>
          <RouterLink to="/payout/stats" class="po-nav-link" :class="{ on: isActive('/payout/stats') }">统计分析</RouterLink>
          <RouterLink to="/payout/settings" class="po-nav-link" :class="{ on: isActive('/payout/settings') }">设置</RouterLink>
        </nav>
        <div class="po-top-right">
          <span v-if="store.displayName" class="po-user">{{ store.displayName }}</span>
          <button class="po-top-logout" @click="doLogout">退出</button>
        </div>
      </div>
    </header>

    <main class="po-main">
      <RouterView v-if="ready" />
      <div v-else class="po-empty" style="padding-top:80px">正在检查登录状态…</div>
    </main>

    <!-- 移动端底部导航 -->
    <nav class="po-tabbar">
      <RouterLink to="/payout" end class="po-tab" :class="{ on: isActive('/payout', true) }">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-8 9 8"/><path d="M5 9.5V21h14V9.5"/></svg>
        <span>概览</span>
      </RouterLink>
      <RouterLink to="/payout/expenses" class="po-tab" :class="{ on: isActive('/payout/expenses') }">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 10l-2 2 2 2M16 10l2 2-2 2M13 9l-2 6"/></svg>
        <span>费用</span>
      </RouterLink>
      <RouterLink to="/payout/stats" class="po-tab" :class="{ on: isActive('/payout/stats') }">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/></svg>
        <span>统计</span>
      </RouterLink>
      <RouterLink to="/payout/settings" class="po-tab" :class="{ on: isActive('/payout/settings') }">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 00.33 1.82l.06.06a2 2 0 11-2.83 2.83l-.06-.06a1.7 1.7 0 00-1.82-.33 1.7 1.7 0 00-1 1.51V21a2 2 0 11-4 0v-.09a1.7 1.7 0 00-1-1.51 1.7 1.7 0 00-1.82.33l-.06.06a2 2 0 11-2.83-2.83l.06-.06a1.7 1.7 0 00.33-1.82 1.7 1.7 0 00-1.51-1H3a2 2 0 110-4h.09a1.7 1.7 0 001.51-1 1.7 1.7 0 00-.33-1.82l-.06-.06a2 2 0 112.83-2.83l.06.06a1.7 1.7 0 001.82.33h.08a1.7 1.7 0 001-1.51V3a2 2 0 114 0v.09a1.7 1.7 0 001 1.51h.08a1.7 1.7 0 001.82-.33l.06-.06a2 2 0 112.83 2.83l-.06.06a1.7 1.7 0 00-.33 1.82v.08a1.7 1.7 0 001.51 1H21a2 2 0 110 4h-.09a1.7 1.7 0 00-1.51 1z"/></svg>
        <span>设置</span>
      </RouterLink>
    </nav>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { usePayoutStore } from '@/payout/payoutStore'

const route = useRoute()
const router = useRouter()
const store = usePayoutStore()
const ready = ref(false)

function isActive(path, exact = false) {
  if (exact) return route.path === path
  return route.path.startsWith(path)
}

async function doLogout() {
  await store.logout()
  router.push('/payout/login')
}

onMounted(async () => {
  if (!store.checked) {
    try {
      const r = await store.checkSession()
      if (!r.loggedIn) { router.push('/payout/login'); return }
    } catch {
      router.push('/payout/login'); return
    }
  } else if (!store.isAuthed) {
    router.push('/payout/login'); return
  }
  ready.value = true
})
</script>

<style scoped>
.po-top {
  position: sticky; top: 0; z-index: 50;
  background: rgba(255, 253, 248, 0.92);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--po-border);
  .po-top-inner {
    max-width: 1080px; margin: 0 auto; padding: 0 16px;
    display: flex; align-items: center; gap: 18px;
    height: 56px;
  }
}
.po-brand {
  display: flex; align-items: center; gap: 8px;
  font-weight: 800; font-size: 15.5px; color: var(--po-text);
  svg { color: var(--po-accent); flex: none; }
  span { white-space: nowrap; }
}
.po-nav { display: none; gap: 4px; flex: 1; margin-left: 10px; }
.po-nav-link {
  padding: 6px 14px; border-radius: 999px; font-size: 14px; font-weight: 600;
  color: var(--po-text-sub); transition: all .18s;
  &:hover { color: var(--po-main); background: rgba(216, 197, 172, .25); }
  &.on { color: #fff; background: var(--po-main); box-shadow: 0 3px 8px rgba(182, 154, 123, .3); }
}
.po-top-right { display: flex; align-items: center; gap: 10px; margin-left: auto; }
.po-user { font-size: 13px; color: var(--po-text-sub); max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.po-top-logout {
  border: 1.5px solid var(--po-border); background: transparent; color: var(--po-text-sub);
  border-radius: 999px; padding: 4px 13px; font-size: 12.5px; cursor: pointer;
  &:hover { border-color: var(--po-accent); color: var(--po-accent); }
}
.po-main { flex: 1; }
.po-tabbar {
  position: fixed; left: 0; right: 0; bottom: 0; z-index: 60;
  display: flex; background: rgba(255, 253, 248, 0.96);
  border-top: 1px solid var(--po-border);
  padding-bottom: env(safe-area-inset-bottom);
  .po-tab {
    flex: 1; display: flex; flex-direction: column; align-items: center; gap: 2px;
    padding: 7px 0 5px; color: var(--po-text-sub); font-size: 11px;
    svg { transition: transform .18s; }
    &.on { color: var(--po-accent); svg { transform: translateY(-1px); } }
  }
}
@media (min-width: 769px) {
  .po-tabbar { display: none; }
  .po-nav { display: flex; }
}
</style>
