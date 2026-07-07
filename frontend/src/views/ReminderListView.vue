<script setup>
import { onMounted, reactive, ref } from "vue";
import { ElMessage } from "element-plus";

import apiClient from "../api/client";
import AppShell from "../components/AppShell.vue";
import EmptyState from "../components/EmptyState.vue";
import SectionCard from "../components/SectionCard.vue";
import { cleanParams } from "../utils/params";
import { useDashboardStore } from "../stores/dashboard";
import { formatDateTime, statusTypeMap } from "../utils/format";

const dashboardStore = useDashboardStore();
const loading = ref(false);
const reminders = ref([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(10);

const filters = reactive({
  status: null,
  remind_type: null,
  priority: null,
});

const fetchReminders = async (nextPage = page.value) => {
  loading.value = true;
  try {
    const response = await apiClient.get("/reminders", {
      params: cleanParams({
        ...filters,
        page: nextPage,
        page_size: pageSize.value,
      }),
    });
    reminders.value = response.data.data.items;
    total.value = response.data.data.total;
    page.value = response.data.data.page;
  } finally {
    loading.value = false;
  }
};

const markDone = async (id) => {
  await apiClient.put(`/reminders/${id}/done`);
  ElMessage.success("提醒已完成");
  await Promise.all([fetchReminders(page.value), dashboardStore.fetchOverview()]);
};

const ignoreItem = async (id) => {
  await apiClient.put(`/reminders/${id}/ignore`);
  ElMessage.success("提醒已忽略");
  await Promise.all([fetchReminders(page.value), dashboardStore.fetchOverview()]);
};

onMounted(() => {
  fetchReminders();
});
</script>

<template>
  <AppShell title="提醒事项" subtitle="集中查看账单到期、预约时间、证件续期等提醒，并快速完成或忽略。">
    <template #actions>
      <el-button :loading="loading" @click="fetchReminders(page)">刷新</el-button>
    </template>

    <SectionCard title="筛选条件" extra="按状态、提醒类型和优先级筛选">
      <el-form inline>
        <el-form-item label="状态">
          <el-select v-model="filters.status" clearable placeholder="全部状态" style="width: 160px">
            <el-option label="pending" value="pending" />
            <el-option label="done" value="done" />
            <el-option label="ignored" value="ignored" />
            <el-option label="expired" value="expired" />
          </el-select>
        </el-form-item>
        <el-form-item label="提醒类型">
          <el-select v-model="filters.remind_type" clearable placeholder="全部类型" style="width: 180px">
            <el-option label="bill" value="bill" />
            <el-option label="subscription" value="subscription" />
            <el-option label="delivery" value="delivery" />
            <el-option label="document" value="document" />
            <el-option label="appointment" value="appointment" />
            <el-option label="todo" value="todo" />
            <el-option label="other" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级">
          <el-select v-model="filters.priority" clearable placeholder="全部优先级" style="width: 160px">
            <el-option label="low" value="low" />
            <el-option label="medium" value="medium" />
            <el-option label="high" value="high" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchReminders(1)">查询</el-button>
        </el-form-item>
      </el-form>
    </SectionCard>

    <SectionCard title="提醒列表" :extra="`共 ${total} 条`">
      <template v-if="reminders.length">
        <el-table v-loading="loading" :data="reminders">
          <el-table-column label="标题" min-width="220" prop="title" />
          <el-table-column label="状态" min-width="120">
            <template #default="{ row }">
              <el-tag :type="statusTypeMap[row.status] || 'info'">{{ row.status }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="类型" min-width="120" prop="remind_type" />
          <el-table-column label="优先级" min-width="100" prop="priority" />
          <el-table-column label="提醒时间" min-width="180">
            <template #default="{ row }">{{ formatDateTime(row.remind_at || row.due_at) }}</template>
          </el-table-column>
          <el-table-column label="原因" min-width="240" prop="reason" show-overflow-tooltip />
          <el-table-column label="操作" min-width="180" fixed="right">
            <template #default="{ row }">
              <div style="display: flex; gap: 8px">
                <el-button v-if="row.status === 'pending'" size="small" type="success" plain @click="markDone(row.id)">
                  完成
                </el-button>
                <el-button v-if="row.status === 'pending'" size="small" plain @click="ignoreItem(row.id)">
                  忽略
                </el-button>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <div style="display: flex; justify-content: flex-end; margin-top: 18px">
          <el-pagination
            :current-page="page"
            :page-size="pageSize"
            :total="total"
            background
            layout="prev, pager, next"
            @current-change="fetchReminders"
          />
        </div>
      </template>
      <EmptyState v-else title="还没有提醒事项" description="等 AI 分析识别出 due_at 或 remind_at 后，这里会自动生成提醒。" />
    </SectionCard>
  </AppShell>
</template>
