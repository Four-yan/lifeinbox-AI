<script setup>
import { reactive, ref } from "vue";

import apiClient from "../api/client";
import AppShell from "../components/AppShell.vue";
import EmptyState from "../components/EmptyState.vue";
import SectionCard from "../components/SectionCard.vue";
import { formatDateTime } from "../utils/format";

const form = reactive({
  question: "",
  top_k: 5,
});

const loading = ref(false);
const answer = ref("");
const sources = ref([]);

const submit = async () => {
  loading.value = true;
  try {
    const response = await apiClient.post("/search/ask", form);
    answer.value = response.data.data.answer;
    sources.value = response.data.data.sources;
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <AppShell title="历史检索" subtitle="基于用户自己的事务数据进行 RAG 检索，而不是普通 AI Chat。">
    <SectionCard title="自然语言提问" extra="例如：我上个月有哪些订阅扣费？我的身份证什么时候到期？">
      <el-form label-position="top">
        <el-form-item label="问题">
          <el-input
            v-model="form.question"
            :rows="4"
            maxlength="500"
            placeholder="请输入你的问题，例如：这个月有哪些账单要付？"
            show-word-limit
            type="textarea"
          />
        </el-form-item>
        <el-form-item label="召回数量">
          <el-slider v-model="form.top_k" :max="10" :min="1" show-input />
        </el-form-item>
        <el-button :loading="loading" type="primary" @click="submit">开始检索</el-button>
      </el-form>
    </SectionCard>

    <SectionCard title="回答结果" extra="模型回答必须严格基于检索出的用户事务记录">
      <template v-if="answer">
        <div class="answer-box">{{ answer }}</div>
      </template>
      <EmptyState v-else title="还没有回答结果" description="输入一个自然语言问题后，这里会展示基于个人历史事务的回答。" />
    </SectionCard>

    <SectionCard title="引用来源" extra="用于证明回答来自哪些收件箱记录">
      <template v-if="sources.length">
        <el-table :data="sources">
          <el-table-column label="条目 ID" min-width="90" prop="item_id" />
          <el-table-column label="标题" min-width="220" prop="title" />
          <el-table-column label="摘要" min-width="280" prop="summary" show-overflow-tooltip />
          <el-table-column label="类型" min-width="120" prop="item_type" />
          <el-table-column label="截止时间" min-width="180">
            <template #default="{ row }">{{ formatDateTime(row.due_at) }}</template>
          </el-table-column>
          <el-table-column label="相似度" min-width="100">
            <template #default="{ row }">{{ Number(row.score).toFixed(2) }}</template>
          </el-table-column>
        </el-table>
      </template>
      <EmptyState v-else title="暂无引用来源" description="如果没有检索到相关历史事务，系统会在这里保持空状态。" />
    </SectionCard>
  </AppShell>
</template>

<style scoped>
.answer-box {
  padding: 18px;
  border-radius: 18px;
  background: rgba(47, 111, 237, 0.08);
  border: 1px solid rgba(47, 111, 237, 0.14);
  white-space: pre-wrap;
  line-height: 1.8;
}
</style>
