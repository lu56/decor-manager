<template>
  <div class="renovation-timeline">
    <el-empty v-if="!timeline || timeline.length === 0" description="暂无装修记录" :image-size="60" />

    <template v-else>
      <div class="timeline-stats">共 {{ timeline.length }} 天记录</div>

      <!-- 表格模式 -->
      <div v-if="mode === 'table'" class="timeline-table">
        <div v-for="day in timeline" :key="day.date" class="timeline-day">
          <div class="day-header">
            <span class="day-date">{{ day.date }}</span>
            <div class="day-badges">
              <span v-if="safeNumber(day.event_count) > 0" class="badge">📋 {{ day.event_count }}</span>
              <span v-if="safeNumber(day.img_count) > 0" class="badge">📷 {{ day.img_count }}</span>
              <span v-if="safeNumber(day.exp_amount) > 0" class="badge">💰 ¥{{ formatMoney(safeNumber(day.exp_amount)).replace('¥', '') }}</span>
              <span v-if="safeNumber(day.issue_count) > 0" class="badge">⚠️ {{ day.issue_count }}</span>
            </div>
          </div>
          <div v-if="day.event_titles && day.event_titles.length > 0" class="day-events">
            <div v-for="(t, i) in day.event_titles" :key="i" class="event-item">{{ t }}</div>
          </div>
        </div>
      </div>

      <!-- 日记模式（竖直时间线） -->
      <div v-else class="diary-timeline">
        <div v-for="day in timeline" :key="day.date" class="diary-day">
          <div class="diary-date-col">
            <div class="diary-date">{{ day.date }}</div>
            <div class="diary-badges">
              <span v-if="safeNumber(day.event_count) > 0" class="badge">📋 {{ day.event_count }} 事件</span>
              <span v-if="safeNumber(day.img_count) > 0" class="badge">📷 {{ day.img_count }} 张</span>
              <span v-if="safeNumber(day.exp_amount) > 0" class="badge">💰 ¥{{ Number(safeNumber(day.exp_amount)).toLocaleString() }}</span>
              <span v-if="safeNumber(day.issue_count) > 0" class="badge">⚠️ {{ day.issue_count }} 问题</span>
            </div>
          </div>
          <div class="diary-line-col">
            <div class="diary-dot"></div>
          </div>
          <div class="diary-content-col">
            <div v-if="day.event_titles && day.event_titles.length > 0" class="diary-titles">
              <div v-for="(t, i) in day.event_titles" :key="i" class="diary-title-item">{{ t }}</div>
            </div>
            <div v-else class="diary-no-event">无事件记录</div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { safeNumber, formatMoney } from '@/utils/format'

defineProps({
  timeline: { type: Array, default: () => [] },
  mode: { type: String, default: 'table' },
  projectId: { type: [String, Number], default: null },
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.renovation-timeline {
  .timeline-stats {
    font-size: $font-size-sm;
    color: $color-text-secondary;
    margin-bottom: $spacing-3;
  }

  .badge {
    display: inline-block;
    font-size: $font-size-xs;
    background: $color-bg;
    padding: 2px 8px;
    border-radius: 12px;
    color: $color-text-secondary;
  }

  /* 表格模式 */
  .timeline-table {
    .timeline-day {
      padding: $spacing-3 0;
      border-bottom: 1px solid $color-border;

      &:last-child {
        border-bottom: none;
      }

      .day-header {
        display: flex;
        align-items: center;
        gap: $spacing-2;
        flex-wrap: wrap;

        .day-date {
          font-weight: 600;
          font-size: $font-size-sm;
        }

        .day-badges {
          display: flex;
          gap: $spacing-1;
          flex-wrap: wrap;
        }
      }

      .day-events {
        margin-top: $spacing-1;
        padding-left: $spacing-2;

        .event-item {
          font-size: $font-size-sm;
          color: $color-text;
          padding: 2px 0;
        }
      }
    }
  }

  /* 日记模式 */
  .diary-timeline {
    max-height: 400px;
    overflow-y: auto;

    .diary-day {
      display: flex;
      gap: $spacing-3;
      padding: $spacing-3 0;
      border-bottom: 1px solid $color-border;

      &:last-child {
        border-bottom: none;
      }

      .diary-date-col {
        flex-shrink: 0;
        width: 100px;
        text-align: right;

        .diary-date {
          font-weight: 600;
          font-size: $font-size-sm;
        }

        .diary-badges {
          display: flex;
          flex-direction: column;
          gap: 2px;
          margin-top: 4px;
        }
      }

      .diary-line-col {
        width: 2px;
        background: $color-border;
        position: relative;
        flex-shrink: 0;

        .diary-dot {
          position: absolute;
          top: 6px;
          left: -5px;
          width: 12px;
          height: 12px;
          border-radius: 50%;
          background: $color-primary;
          border: 2px solid #fff;
          box-shadow: 0 0 0 1px $color-border;
        }
      }

      .diary-content-col {
        flex: 1;
        min-width: 0;

        .diary-titles {
          .diary-title-item {
            font-size: $font-size-sm;
            color: $color-text;
            padding: 2px 0;
          }
        }

        .diary-no-event {
          font-size: $font-size-sm;
          color: $color-text-secondary;
        }
      }
    }
  }

  @include respond-to(mobile) {
    .diary-timeline {
      max-height: none;

      .diary-date-col {
        width: 80px;
      }
    }
  }
}
</style>
