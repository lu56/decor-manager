<template>
  <svg viewBox="0 0 24 24" :width="size" :height="size" fill="none" stroke="currentColor"
       stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" v-html="icon" />
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, default: '' },
  size: { type: [Number, String], default: 20 },
})

/* 装修环节线稿图标（奶油中古风 · 与顶栏品牌小房子同风格） */
const ICONS = {
  '前期设计及准备': '<path d="M16.5 3.5l4 4L7 21H3v-4z"/><path d="M14 6l4 4"/><path d="M3 21h18"/>',
  '拆改及基础工程': '<path d="M2 22l8-8"/><path d="M10 6l4-4 8 8-4 4z"/><path d="M7.5 8.5l8 8"/>',
  '水电工程': '<path d="M13 2L4 14h6l-1 8 9-12h-6z"/>',
  '防水及泥瓦工程': '<path d="M12 3s6 6.4 6 10.6a6 6 0 11-12 0C6 9.4 12 3 12 3z"/>',
  '木工及吊顶工程': '<path d="M8 3v18M16 3v18M8 8h8M8 13h8M8 18h8"/>',
  '油漆及墙面工程': '<rect x="3" y="3" width="12" height="6" rx="2"/><path d="M15 6h3a2 2 0 012 2v3a2 2 0 01-2 2h-7v3"/><path d="M9 16h3v5H9z"/>',
  '门窗及定制安装': '<rect x="6" y="3" width="12" height="18" rx="1.5"/><circle cx="15" cy="12" r="1.1"/><path d="M3 21h18"/>',
  '卫浴及五金': '<path d="M5 20v-6a7 7 0 017-7h2"/><rect x="11" y="3" width="6" height="4" rx="2"/><path d="M7 15l-1 3M12 15l-1 3M17 15l-1 3"/>',
  '厨房及电器': '<path d="M4 10h16v6a4 4 0 01-4 4H8a4 4 0 01-4-4z"/><path d="M2 10h20"/><path d="M8 7c0-1 1.8-2 4-2s4 1 4 2"/>',
  '灯具及电气设备': '<path d="M12 3a6 6 0 00-3.4 10.9c.8.6 1.4 1.6 1.4 2.6h4c0-1 .6-2 1.4-2.6A6 6 0 0012 3z"/><path d="M9.5 19h5M10.5 21.5h3"/>',
  '全屋智能及网络': '<path d="M2.5 9.5a14 14 0 0119 0"/><path d="M5.5 12.8a9.5 9.5 0 0113 0"/><path d="M8.5 16a5 5 0 017 0"/><circle cx="12" cy="19.6" r="1.3"/>',
  '家具及软装': '<path d="M4 11V8a3 3 0 013-3h10a3 3 0 013 3v3"/><path d="M2 13a2 2 0 012-2 2 2 0 012 2v4h12v-4a2 2 0 012-2 2 2 0 012 2v6H2z"/><path d="M6 19v2M18 19v2"/>',
  '楼梯及庭院工程': '<path d="M12 2.5l4.5 5.5h-3l3.5 4.5h-3l3.5 4.5H6.5l3.5-4.5h-3L10.5 8h-3z"/><path d="M12 17v4.5"/>',
  '其他及不可预见费用': '<path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><path d="M3 8l9 5 9-5"/><path d="M12 13v8"/>',
  '历史账（升级前）': '<path d="M4 19.5A2.5 2.5 0 016.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 014 19.5v-15A2.5 2.5 0 016.5 2z"/>',
}

/* 兜底：品牌小房子 */
const HOUSE = '<path d="M3 11l9-8 9 8"/><path d="M5 9.5V21h14V9.5"/><path d="M9.5 21v-6h5v6"/>'

const icon = computed(() => ICONS[props.name] || HOUSE)
</script>
