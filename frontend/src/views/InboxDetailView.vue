<script setup>
import { computed, onMounted, reactive, watch } from "vue";
import { useRoute } from "vue-router";
import { ElMessage } from "element-plus";

import apiClient from "../api/client";
import AppShell from "../components/AppShell.vue";
import EmptyState from "../components/EmptyState.vue";
import SectionCard from "../components/SectionCard.vue";
import { useDashboardStore } from "../stores/dashboard";
import { useInboxStore } from "../stores/inbox";
import { formatDateTime, formatFileSize, statusTypeMap } from "../utils/format";

const route = useRoute();
const inboxStore = useInboxStore();
const dashboardStore = useDashboardStore();

const itemId = computed(() => Number(route.params.id));
const item = computed(() => inboxStore.currentItem);
const aiResult = computed(() => inboxStore.aiResult);

const tags = reactive({
  all: [],
  selected: [],
  newName: "",
});
const reminderState = reactive({
  all: [],
});
const attachmentUploading = reactive({
  value: false,
});

const fetchTags = async () => {
  const response = await apiClient.get("/tags");
  tags.all = response.data.data;
};

const fetchReminders = async () => {
  const response = await apiClient.get("/reminders", { params: { page: 1, page_size: 100 } });
  reminderState.all = response.data.data.items.filter((entry) => entry.item_id === itemId.value);
};

const loadDetail = async () => {
  inboxStore.clearDetailState();
  await Promise.all([
    inboxStore.fetchItemDetail(itemId.value),
    inboxStore.fetchAIResult(itemId.value),
    inboxStore.fetchAttachments(itemId.value),
    inboxStore.fetchJobs(itemId.value),
    fetchTags(),
    fetchReminders(),
  ]);
  tags.selected = [];
};

const triggerAnalyze = async () => {
  await inboxStore.enqueueAnalysis(itemId.value);
  ElMessage.success("已重新提交 AI 分析任务");
  await loadDetail();
};

const attachTags = async () => {
  if (!tags.selected.length) {
    return;
  }
  await apiClient.post(`/inbox/items/${itemId.value}/tags`, { tag_ids: tags.selected });
  ElMessage.success("标签已绑定");
  await Promise.all([inboxStore.fetchItemDetail(itemId.value), fetchTags(), dashboardStore.fetchOverview()]);
  tags.selected = [];
};

const createAndAttachTag = async () => {
  if (!tags.newName.trim()) {
    return;
  }
  const created = await apiClient.post("/tags", { name: tags.newName.trim(), color: "#2f6fed" });
  await apiClient.post(`/inbox/items/${itemId.value}/tags`, { tag_ids: [created.data.data.id] });
  tags.newName = "";
  ElMessage.success("新标签已创建并绑定");
  await Promise.all([inboxStore.fetchItemDetail(itemId.value), fetchTags(), dashboardStore.fetchOverview()]);
};

const removeTag = async (tagId) => {
  await apiClient.delete(`/inbox/items/${itemId.value}/tags/${tagId}`);
  ElMessage.success("标签已移除");
  await Promise.all([inboxStore.fetchItemDetail(itemId.value), fetchTags(), dashboardStore.fetchOverview()]);
};

const markReminderDone = async (reminderId) => {
  await apiClient.put(`/reminders/${reminderId}/done`);
  ElMessage.success("提醒已标记完成");
  await Promise.all([fetchReminders(), dashboardStore.fetchOverview()]);
};

const ignoreReminder = async (reminderId) => {
  await apiClient.put(`/reminders/${reminderId}/ignore`);
  ElMessage.success("提醒已忽略");
  await Promise.all([fetchReminders(), dashboardStore.fetchOverview()]);
};

const uploadAttachment = async (options) => {
  attachmentUploading.value = true;
  try {
    await inboxStore.uploadAttachment(itemId.value, options.file);
    ElMessage.success("附件上传成功");
    await inboxStore.fetchAttachments(itemId.value);
    options.onSuccess?.();
  } catch (error) {
    options.onError?.(error);
  } finally {
    attachmentUploading.value = false;
  }
};

const removeAttachment = async (attachmentId) => {
  await inboxStore.deleteAttachment(attachmentId);
  ElMessage.success("附件已删除");
  await inboxStore.fetchAttachments(itemId.value);
};

watch(itemId, () => {
  loadDetail();
});

onMounted(() => {
  loadDetail();
});
</script>

<template>
  <AppShell
    :title="item?.title || '条目详情'"
    subtitle="查看原始内容、AI 分析结果、标签、提醒和附件，是整个项目最能体现后端能力的单条目工作台。"
  >
    <template #actions>
      <div style="display: flex; gap: 12px; flex-wrap: wrap">
        <el-button @click="loadDetail">刷新</el-button>
        <el-button type="primary" @click="triggerAnalyze">重新触发 AI 分析</el-button>
      </div>
    </template>

    <div v-if="item" class="section-stack">
      <div class="grid-two">
        <SectionCard title="基础信息" extra="收件箱条目的原始数据与状态">
          <el-descriptions :column="1" border>
            <el-descriptions-item label="标题">{{ item.title }}</el-descriptions-item>
            <el-descriptions-item label="来源">{{ item.source_type }}</el-descriptions-item>
            <el-descriptions-item label="类型">{{ item.item_type || "-" }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="statusTypeMap[item.status] || 'info'">{{ item.status }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="优先级">{{ item.priority }}</el-descriptions-item>
            <el-descriptions-item label="截止时间">{{ formatDateTime(item.due_at) }}</el-descriptions-item>
            <el-descriptions-item label="摘要">{{ item.summary || "-" }}</el-descriptions-item>
          </el-descriptions>
        </SectionCard>

        <SectionCard title="原始内容" extra="用户录入的原文，后端 AI 会基于它进行结构化分析">
          <div class="raw-content">{{ item.raw_content }}</div>
        </SectionCard>
      </div>

      <SectionCard title="AI 分析结果" extra="结构化 JSON、摘要、标签、风险与实体抽取">
        <template v-if="aiResult">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="Provider">{{ aiResult.provider }}</el-descriptions-item>
            <el-descriptions-item label="Model">{{ aiResult.model_name }}</el-descriptions-item>
            <el-descriptions-item label="分类">{{ aiResult.item_type }}</el-descriptions-item>
            <el-descriptions-item label="优先级">{{ aiResult.priority }}</el-descriptions-item>
            <el-descriptions-item label="风险等级">{{ aiResult.risk_level }}</el-descriptions-item>
            <el-descriptions-item label="风险原因">{{ aiResult.risk_reason || "-" }}</el-descriptions-item>
            <el-descriptions-item label="摘要" :span="2">{{ aiResult.summary }}</el-descriptions-item>
          </el-descriptions>
          <el-tabs>
            <el-tab-pane label="抽取字段">
              <pre class="json-block">{{ JSON.stringify(aiResult.entities_json, null, 2) }}</pre>
            </el-tab-pane>
            <el-tab-pane label="解析结果">
              <pre class="json-block">{{ JSON.stringify(aiResult.parsed_result, null, 2) }}</pre>
            </el-tab-pane>
            <el-tab-pane label="原始返回">
              <pre class="json-block">{{ aiResult.raw_response }}</pre>
            </el-tab-pane>
          </el-tabs>
        </template>
        <EmptyState v-else title="还没有 AI 结果" description="这个条目可能仍在 processing，或者尚未成功完成分析。" />
      </SectionCard>

      <div class="grid-two">
        <SectionCard title="标签管理" extra="展示 AI 同步的标签，也支持手动绑定已有标签">
          <div class="chip-list">
            <el-tag v-for="tag in item.tags" :key="tag.id" closable effect="plain" @close="removeTag(tag.id)">
              {{ tag.name }}
            </el-tag>
          </div>
          <div class="tag-actions">
            <el-select v-model="tags.selected" collapse-tags filterable multiple placeholder="选择已有标签">
              <el-option v-for="tag in tags.all" :key="tag.id" :label="tag.name" :value="tag.id" />
            </el-select>
            <el-button type="primary" @click="attachTags">绑定标签</el-button>
          </div>
          <div class="tag-actions">
            <el-input v-model="tags.newName" placeholder="快速创建标签，例如：证件、医疗、信用卡" />
            <el-button @click="createAndAttachTag">创建并绑定</el-button>
          </div>
        </SectionCard>

        <SectionCard title="AI 任务状态" extra="用于展示异步分析链路是否已完成">
          <template v-if="inboxStore.aiJobs.length">
            <el-timeline>
              <el-timeline-item v-for="job in inboxStore.aiJobs" :key="job.id" :timestamp="formatDateTime(job.created_at)">
                <div class="job-row">
                  <strong>{{ job.job_type }}</strong>
                  <el-tag :type="statusTypeMap[job.status] || 'info'">{{ job.status }}</el-tag>
                </div>
                <div class="muted">task_id: {{ job.task_id || "-" }}</div>
                <div v-if="job.error_message" class="muted">错误：{{ job.error_message }}</div>
              </el-timeline-item>
            </el-timeline>
          </template>
          <EmptyState v-else title="暂无任务记录" description="创建条目后触发分析，这里会出现 analyze 任务记录。" />
        </SectionCard>
      </div>

      <div class="grid-two">
        <SectionCard title="提醒事项" extra="AI 根据 due_at / remind_at 自动生成，支持快速处理">
          <template v-if="reminderState.all.length">
            <el-table :data="reminderState.all" size="small">
              <el-table-column label="标题" min-width="160" prop="title" />
              <el-table-column label="状态" min-width="100" prop="status" />
              <el-table-column label="提醒时间" min-width="180">
                <template #default="{ row }">{{ formatDateTime(row.remind_at || row.due_at) }}</template>
              </el-table-column>
              <el-table-column label="操作" min-width="170">
                <template #default="{ row }">
                  <div style="display: flex; gap: 8px">
                    <el-button size="small" type="success" plain @click="markReminderDone(row.id)">完成</el-button>
                    <el-button size="small" plain @click="ignoreReminder(row.id)">忽略</el-button>
                  </div>
                </template>
              </el-table-column>
            </el-table>
          </template>
          <EmptyState v-else title="这个条目还没有提醒" description="如果 AI 识别到到期时间，系统会自动生成提醒事项。" />
        </SectionCard>

        <SectionCard title="附件列表" extra="支持上传 PDF、图片和 TXT 文件，便于后续解析">
          <el-upload :http-request="uploadAttachment" :show-file-list="false" accept=".pdf,.png,.jpg,.jpeg,.txt">
            <el-button :loading="attachmentUploading.value" type="primary" plain>上传附件</el-button>
          </el-upload>

          <template v-if="inboxStore.attachments.length">
            <el-table :data="inboxStore.attachments" size="small">
              <el-table-column label="文件名" min-width="200" prop="original_filename" />
              <el-table-column label="类型" min-width="100" prop="file_type" />
              <el-table-column label="大小" min-width="100">
                <template #default="{ row }">{{ formatFileSize(row.file_size) }}</template>
              </el-table-column>
              <el-table-column label="解析状态" min-width="120" prop="parse_status" />
              <el-table-column label="操作" min-width="120">
                <template #default="{ row }">
                  <el-button size="small" type="danger" plain @click="removeAttachment(row.id)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </template>
          <EmptyState v-else title="还没有附件" description="可以上传账单 PDF、快递截图、合同文件或证件照片。" />
        </SectionCard>
      </div>
    </div>
  </AppShell>
</template>

<style scoped>
.raw-content {
  white-space: pre-wrap;
  line-height: 1.7;
  color: #304960;
}

.json-block {
  margin: 0;
  padding: 16px;
  border-radius: 16px;
  background: #0f2138;
  color: #eaf2ff;
  overflow: auto;
  font-size: 13px;
  line-height: 1.6;
}

.tag-actions {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 12px;
}

.job-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-bottom: 6px;
}

@media (max-width: 768px) {
  .tag-actions {
    grid-template-columns: 1fr;
  }
}
</style>
