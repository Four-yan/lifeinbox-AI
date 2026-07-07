<script setup>
import { computed, onMounted } from "vue";
import { useRouter } from "vue-router";

import AppShell from "../components/AppShell.vue";
import EmptyState from "../components/EmptyState.vue";
import SectionCard from "../components/SectionCard.vue";
import SimpleBarChart from "../components/SimpleBarChart.vue";
import { useDashboardStore } from "../stores/dashboard";
import { formatDateTime, statusTypeMap } from "../utils/format";

const router = useRouter();
const dashboardStore = useDashboardStore();

const overview = computed(() => dashboardStore.overview);
const metrics = computed(() => overview.value?.metrics || {});

const metricCards = computed(() => [
  { label: "收件箱总数", value: metrics.value.total_items || 0, tone: "primary" },
  { label: "待处理", value: metrics.value.processing_items || 0, tone: "warning" },
  { label: "已完成", value: metrics.value.completed_items || 0, tone: "success" },
  { label: "已归档", value: metrics.value.archived_items || 0, tone: "default" },
  { label: "7 天内提醒", value: metrics.value.upcoming_reminders || 0, tone: "danger" },
  { label: "高优先级事项", value: metrics.value.high_priority_items || 0, tone: "danger" },
]);

onMounted(() => {
  dashboardStore.fetchOverview();
});
</script>

<template>
  <AppShell
    title="首页看板"
    subtitle="统一查看生活事务处理进度、提醒风险和 AI 分析结果，是整个作品集演示的入口页。"
  >
    <template #actions>
      <el-button :loading="dashboardStore.loading" @click="dashboardStore.fetchOverview()">刷新看板</el-button>
    </template>

    <div class="metric-grid">
      <article v-for="card in metricCards" :key="card.label" class="metric-card card-panel" :data-tone="card.tone">
        <span>{{ card.label }}</span>
        <strong>{{ card.value }}</strong>
      </article>
    </div>

    <div v-if="overview" class="section-stack">
      <div class="grid-two">
        <SectionCard title="事项类型分布" extra="基于 inbox_items.item_type 统计">
          <SimpleBarChart :items="overview.type_distribution" color="#2f6fed" label-key="item_type" value-key="count" />
        </SectionCard>

        <SectionCard title="状态分布" extra="处理、完成、失败与归档状态一览">
          <SimpleBarChart :items="overview.status_distribution" color="#16a085" label-key="status" value-key="count" />
        </SectionCard>
      </div>

      <div class="grid-two">
        <SectionCard title="最近 30 天新增趋势" extra="帮助展示用户近期事务活跃度">
          <SimpleBarChart :items="overview.daily_trend" color="#f39c12" label-key="date" value-key="count" />
        </SectionCard>

        <SectionCard title="标签 Top 10" extra="高频生活分类标签">
          <template v-if="overview.top_tags.length">
            <div class="top-tag-list">
              <div v-for="tag in overview.top_tags" :key="tag.id" class="top-tag-row">
                <div class="top-tag-meta">
                  <el-tag :color="tag.color" effect="plain">{{ tag.name }}</el-tag>
                  <span class="muted">{{ tag.count }} 条</span>
                </div>
                <div class="top-tag-bar">
                  <span :style="{ width: `${Math.max(12, tag.count * 16)}px`, background: tag.color }"></span>
                </div>
              </div>
            </div>
          </template>
          <EmptyState v-else title="还没有标签统计" description="等 AI 结果同步标签后，这里会展示最常见的生活事务标签。" />
        </SectionCard>
      </div>

      <div class="grid-two">
        <SectionCard title="未来 7 天提醒" extra="需要尽快处理的到期事项">
          <template v-if="overview.upcoming_reminders.length">
            <el-table :data="overview.upcoming_reminders" size="small">
              <el-table-column label="标题" min-width="180" prop="title" />
              <el-table-column label="类型" min-width="120" prop="remind_type" />
              <el-table-column label="优先级" min-width="100" prop="priority" />
              <el-table-column label="提醒时间" min-width="180">
                <template #default="{ row }">{{ formatDateTime(row.remind_at || row.due_at) }}</template>
              </el-table-column>
            </el-table>
          </template>
          <EmptyState v-else title="近期没有提醒" description="AI 尚未识别到需要在未来 7 天提醒的事项。" />
        </SectionCard>

        <SectionCard title="提醒类型分布" extra="用于观察账单、订阅、证件等提醒占比">
          <SimpleBarChart
            :items="overview.reminder_type_distribution"
            color="#d35454"
            label-key="remind_type"
            value-key="count"
          />
        </SectionCard>
      </div>

      <div class="grid-two">
        <SectionCard title="最近 10 条收件箱记录" extra="最新进入系统的生活事务条目">
          <template v-if="overview.recent_items.length">
            <el-table :data="overview.recent_items" size="small">
              <el-table-column label="标题" min-width="180">
                <template #default="{ row }">
                  <el-link type="primary" @click="router.push(`/inbox/${row.id}`)">{{ row.title }}</el-link>
                </template>
              </el-table-column>
              <el-table-column label="类型" min-width="120" prop="item_type" />
              <el-table-column label="状态" min-width="110">
                <template #default="{ row }">
                  <el-tag :type="statusTypeMap[row.status] || 'info'">{{ row.status }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="创建时间" min-width="180">
                <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
              </el-table-column>
            </el-table>
          </template>
          <EmptyState v-else title="还没有收件箱记录" description="从新建条目页录入一条账单、快递或预约信息开始。" />
        </SectionCard>

        <SectionCard title="高优先级事项" extra="需要尽快关注的事项列表">
          <template v-if="overview.high_priority_items.length">
            <el-table :data="overview.high_priority_items" size="small">
              <el-table-column label="标题" min-width="180" prop="title" />
              <el-table-column label="状态" min-width="110" prop="status" />
              <el-table-column label="截止时间" min-width="180">
                <template #default="{ row }">{{ formatDateTime(row.due_at) }}</template>
              </el-table-column>
            </el-table>
          </template>
          <EmptyState v-else title="暂无高优先级事项" description="当 AI 将事项判断为 high 时，这里会自动出现。" />
        </SectionCard>
      </div>

      <SectionCard title="最近 10 条 AI 分析结果" extra="展示 AI 对事务的结构化理解结果">
        <template v-if="overview.recent_ai_results.length">
          <el-table :data="overview.recent_ai_results" size="small">
            <el-table-column label="条目 ID" min-width="90" prop="item_id" />
            <el-table-column label="分类" min-width="120" prop="item_type" />
            <el-table-column label="优先级" min-width="100" prop="priority" />
            <el-table-column label="风险等级" min-width="110" prop="risk_level" />
            <el-table-column label="摘要" min-width="280" prop="summary" show-overflow-tooltip />
            <el-table-column label="分析时间" min-width="180">
              <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
            </el-table-column>
          </el-table>
        </template>
        <EmptyState v-else title="还没有 AI 分析结果" description="创建条目并触发异步分析后，这里会滚动展示最新分析记录。" />
      </SectionCard>
    </div>

    <EmptyState
      v-else-if="!dashboardStore.loading"
      title="看板还没有数据"
      description="可以先创建一条收件箱记录，再回到这里查看概览统计。"
    >
      <el-button type="primary" @click="router.push('/inbox/create')">去新建条目</el-button>
    </EmptyState>
  </AppShell>
</template>

<style scoped>
.metric-grid {
  display: grid;
  gap: 16px;
  grid-template-columns: repeat(6, minmax(0, 1fr));
}

.metric-card {
  padding: 18px;
}

.metric-card span {
  display: block;
  color: #5d7690;
  margin-bottom: 10px;
}

.metric-card strong {
  font-size: 34px;
  line-height: 1;
}

.metric-card[data-tone="primary"] {
  background: linear-gradient(180deg, rgba(47, 111, 237, 0.12), rgba(255, 255, 255, 0.92));
}

.metric-card[data-tone="success"] {
  background: linear-gradient(180deg, rgba(22, 160, 133, 0.12), rgba(255, 255, 255, 0.92));
}

.metric-card[data-tone="warning"] {
  background: linear-gradient(180deg, rgba(243, 156, 18, 0.12), rgba(255, 255, 255, 0.92));
}

.metric-card[data-tone="danger"] {
  background: linear-gradient(180deg, rgba(211, 84, 84, 0.12), rgba(255, 255, 255, 0.92));
}

.top-tag-list {
  display: grid;
  gap: 12px;
}

.top-tag-row {
  display: grid;
  gap: 8px;
}

.top-tag-meta {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.top-tag-bar {
  height: 10px;
  border-radius: 999px;
  background: rgba(23, 50, 77, 0.08);
  overflow: hidden;
}

.top-tag-bar span {
  display: block;
  height: 100%;
  border-radius: inherit;
}

@media (max-width: 1360px) {
  .metric-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .metric-grid {
    grid-template-columns: 1fr;
  }
}
</style>
