<script setup>
import { ElMessage } from "element-plus";
import { useRouter } from "vue-router";

import apiClient from "../api/client";
import AppShell from "../components/AppShell.vue";
import SectionCard from "../components/SectionCard.vue";
import { useAuthStore } from "../stores/auth";

const authStore = useAuthStore();
const router = useRouter();
const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

const rebuildIndex = async () => {
  const response = await apiClient.post("/search/rebuild-index");
  ElMessage.success(`重建完成，已索引 ${response.data.data.indexed_count} 条记录`);
};

const logout = () => {
  authStore.logout();
  router.push("/login");
};
</script>

<template>
  <AppShell title="设置" subtitle="展示当前账号、接口环境和向量索引维护能力，补齐作品集中的运维感。">
    <div class="grid-two">
      <SectionCard title="账号信息" extra="来自 /auth/me">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="用户名">{{ authStore.currentUser?.username || "-" }}</el-descriptions-item>
          <el-descriptions-item label="邮箱">{{ authStore.currentUser?.email || "-" }}</el-descriptions-item>
          <el-descriptions-item label="角色">{{ authStore.currentUser?.role || "-" }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ authStore.currentUser?.is_active ? "启用" : "禁用" }}</el-descriptions-item>
        </el-descriptions>
      </SectionCard>

      <SectionCard title="系统信息" extra="当前前端环境变量与维护动作">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="API Base URL">
            <span class="mono">{{ apiBaseUrl }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="向量索引">
            <el-button type="primary" plain @click="rebuildIndex">重建我的索引</el-button>
          </el-descriptions-item>
          <el-descriptions-item label="退出登录">
            <el-button type="danger" plain @click="logout">退出当前账号</el-button>
          </el-descriptions-item>
        </el-descriptions>
      </SectionCard>
    </div>
  </AppShell>
</template>
