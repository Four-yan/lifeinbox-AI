<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";

import AppShell from "../components/AppShell.vue";
import SectionCard from "../components/SectionCard.vue";
import { useDashboardStore } from "../stores/dashboard";
import { useInboxStore } from "../stores/inbox";

const router = useRouter();
const inboxStore = useInboxStore();
const dashboardStore = useDashboardStore();

const form = reactive({
  title: "",
  raw_content: "",
  source_type: "manual",
  priority: "medium",
});

const submitting = ref(false);

const submit = async () => {
  submitting.value = true;
  try {
    const item = await inboxStore.createItem(form);

    try {
      await inboxStore.enqueueAnalysis(item.id, { suppressErrorMessage: true });
    } catch (error) {
      const detail = error.response?.data?.detail || "";

      if (detail.includes("Async AI analysis is disabled")) {
        await ElMessageBox.alert(
          "条目已保存，但当前环境未启用异步 AI 分析。你可以先查看详情，或启动 Redis/Celery 后再重试。",
          "AI 异步分析未启用",
          {
            type: "warning",
            confirmButtonText: "查看条目详情",
          },
        );
        router.push(`/inbox/${item.id}`);
        return;
      }

      throw error;
    }

    await dashboardStore.fetchOverview();
    ElMessage.success("条目已创建，并已提交 AI 异步分析。");
    router.push(`/inbox/${item.id}`);
  } finally {
    submitting.value = false;
  }
};
</script>

<template>
  <AppShell
    title="新建收件箱条目"
    subtitle="录入一段生活通知、账单、快递或预约文本，系统会在保存后自动触发 AI 异步分析。"
  >
    <SectionCard title="条目信息" extra="当前 MVP 以文本录入为主，后续可在详情页继续上传附件。">
      <el-form label-position="top">
        <el-form-item label="标题">
          <el-input
            v-model="form.title"
            maxlength="255"
            placeholder="例如：招商银行信用卡 7 月账单"
            show-word-limit
          />
        </el-form-item>
        <el-form-item label="原始内容">
          <el-input
            v-model="form.raw_content"
            :rows="10"
            maxlength="5000"
            placeholder="粘贴账单提醒、快递通知、合同内容摘要、预约短信等原始文本"
            show-word-limit
            type="textarea"
          />
        </el-form-item>
        <div class="grid-three">
          <el-form-item label="来源类型">
            <el-select v-model="form.source_type">
              <el-option label="manual" value="manual" />
              <el-option label="upload" value="upload" />
              <el-option label="email" value="email" />
              <el-option label="api" value="api" />
            </el-select>
          </el-form-item>
          <el-form-item label="优先级">
            <el-select v-model="form.priority">
              <el-option label="low" value="low" />
              <el-option label="medium" value="medium" />
              <el-option label="high" value="high" />
            </el-select>
          </el-form-item>
        </div>
        <div style="display: flex; gap: 12px">
          <el-button :loading="submitting" type="primary" @click="submit">保存并触发 AI 分析</el-button>
          <el-button @click="router.push('/inbox')">取消</el-button>
        </div>
      </el-form>
    </SectionCard>
  </AppShell>
</template>
