<script setup>
import { onMounted, reactive } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";

import AppShell from "../components/AppShell.vue";
import EmptyState from "../components/EmptyState.vue";
import SectionCard from "../components/SectionCard.vue";
import { useDashboardStore } from "../stores/dashboard";
import { useInboxStore } from "../stores/inbox";
import { formatDateTime, statusTypeMap } from "../utils/format";

const router = useRouter();
const inboxStore = useInboxStore();
const dashboardStore = useDashboardStore();

const filterForm = reactive({
  keyword: "",
  item_type: null,
  status: null,
});

const itemTypes = ["bill", "delivery", "subscription", "document", "contract", "appointment", "todo", "notification", "other"];
const statuses = ["processing", "completed", "failed", "archived"];

const fetchItems = async (page = 1) => {
  await inboxStore.fetchItems({
    ...filterForm,
    page,
  });
};

const resetFilters = async () => {
  filterForm.keyword = "";
  filterForm.item_type = null;
  filterForm.status = null;
  await fetchItems(1);
};

const archiveItem = async (itemId) => {
  await inboxStore.archiveItem(itemId);
  ElMessage.success("条目已归档");
  await Promise.all([fetchItems(inboxStore.page), dashboardStore.fetchOverview()]);
};

const deleteItem = async (itemId) => {
  await ElMessageBox.confirm("删除后不可恢复，是否继续？", "删除条目", {
    confirmButtonText: "删除",
    cancelButtonText: "取消",
    type: "warning",
  });
  await inboxStore.deleteItem(itemId);
  ElMessage.success("条目已删除");
  await Promise.all([fetchItems(1), dashboardStore.fetchOverview()]);
};

onMounted(() => {
  fetchItems();
});
</script>

<template>
  <AppShell title="收件箱列表" subtitle="查看和筛选所有生活事务条目，适合作为 AI 结构化前后的数据管理页面。">
    <template #actions>
      <div style="display: flex; gap: 12px">
        <el-button @click="fetchItems(inboxStore.page)">刷新</el-button>
        <el-button type="primary" @click="router.push('/inbox/create')">新建条目</el-button>
      </div>
    </template>

    <SectionCard title="筛选条件" extra="支持关键字、类型和状态筛选">
      <el-form inline>
        <el-form-item label="关键字">
          <el-input v-model="filterForm.keyword" clearable placeholder="标题或原文内容" style="width: 220px" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="filterForm.item_type" clearable placeholder="全部类型" style="width: 180px">
            <el-option v-for="item in itemTypes" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filterForm.status" clearable placeholder="全部状态" style="width: 180px">
            <el-option v-for="item in statuses" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchItems(1)">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </SectionCard>

    <SectionCard title="收件箱条目" :extra="`共 ${inboxStore.total} 条`">
      <template v-if="inboxStore.items.length">
        <el-table v-loading="inboxStore.loading" :data="inboxStore.items">
          <el-table-column label="标题" min-width="220">
            <template #default="{ row }">
              <div>
                <el-link type="primary" @click="router.push(`/inbox/${row.id}`)">{{ row.title }}</el-link>
                <div class="muted" style="margin-top: 6px">{{ row.summary || row.raw_content.slice(0, 60) }}</div>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="类型" min-width="120" prop="item_type" />
          <el-table-column label="状态" min-width="120">
            <template #default="{ row }">
              <el-tag :type="statusTypeMap[row.status] || 'info'">{{ row.status }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="优先级" min-width="100" prop="priority" />
          <el-table-column label="截止时间" min-width="180">
            <template #default="{ row }">{{ formatDateTime(row.due_at) }}</template>
          </el-table-column>
          <el-table-column label="创建时间" min-width="180">
            <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="操作" min-width="220" fixed="right">
            <template #default="{ row }">
              <div style="display: flex; gap: 8px; flex-wrap: wrap">
                <el-button size="small" @click="router.push(`/inbox/${row.id}`)">详情</el-button>
                <el-button v-if="row.status !== 'archived'" size="small" type="warning" plain @click="archiveItem(row.id)">
                  归档
                </el-button>
                <el-button size="small" type="danger" plain @click="deleteItem(row.id)">删除</el-button>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <div style="display: flex; justify-content: flex-end; margin-top: 18px">
          <el-pagination
            :current-page="inboxStore.page"
            :page-size="inboxStore.pageSize"
            :total="inboxStore.total"
            background
            layout="prev, pager, next"
            @current-change="fetchItems"
          />
        </div>
      </template>

      <EmptyState
        v-else
        title="还没有匹配的收件箱条目"
        description="可以先创建一条生活事务信息，或者调整筛选条件重新查询。"
      >
        <el-button type="primary" @click="router.push('/inbox/create')">去新建</el-button>
      </EmptyState>
    </SectionCard>
  </AppShell>
</template>
