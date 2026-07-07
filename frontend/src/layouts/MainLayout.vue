<script setup>
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessageBox } from "element-plus";

import { useAuthStore } from "../stores/auth";
import { useDashboardStore } from "../stores/dashboard";

const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();
const dashboardStore = useDashboardStore();

const menuItems = [
  { index: "/dashboard", label: "首页看板" },
  { index: "/inbox", label: "收件箱" },
  { index: "/inbox/create", label: "新建条目" },
  { index: "/reminders", label: "提醒事项" },
  { index: "/search", label: "历史检索" },
  { index: "/settings", label: "设置" },
];

const activeMenu = computed(() => {
  if (route.path.startsWith("/inbox/create")) {
    return "/inbox/create";
  }
  if (route.path.startsWith("/inbox/")) {
    return "/inbox";
  }
  return route.path;
});

const handleSelect = (path) => {
  router.push(path);
};

const logout = async () => {
  try {
    await ElMessageBox.confirm("确认退出当前账号吗？", "退出登录", {
      confirmButtonText: "退出",
      cancelButtonText: "取消",
      type: "warning",
    });
    authStore.logout();
    dashboardStore.clear();
    router.push("/login");
  } catch {
    return;
  }
};
</script>

<template>
  <div class="layout-shell">
    <aside class="layout-aside">
      <div class="brand-panel">
        <p class="brand-kicker">LifeInbox AI</p>
        <h1>生活事务智能收件箱</h1>
        <p>把账单、快递、合同、预约和订阅统一收进一个可提醒、可检索、可归档的事务中心。</p>
      </div>

      <el-menu :default-active="activeMenu" class="side-menu" @select="handleSelect">
        <el-menu-item v-for="item in menuItems" :key="item.index" :index="item.index">
          {{ item.label }}
        </el-menu-item>
      </el-menu>
    </aside>

    <div class="layout-main">
      <header class="layout-header">
        <div>
          <div class="header-label">Portfolio MVP</div>
          <div class="header-title">个人 AI 生活事务面板</div>
        </div>

        <div class="header-user">
          <div>
            <div class="header-username">{{ authStore.currentUser?.username || "User" }}</div>
            <div class="header-email">{{ authStore.currentUser?.email || "未登录" }}</div>
          </div>
          <el-button plain @click="logout">退出登录</el-button>
        </div>
      </header>

      <main class="layout-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<style scoped>
.layout-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
}

.layout-aside {
  padding: 24px 18px;
  border-right: 1px solid rgba(23, 50, 77, 0.08);
  background: rgba(10, 36, 99, 0.92);
  color: #f4f8fc;
  display: grid;
  align-content: start;
  gap: 24px;
}

.brand-panel {
  padding: 18px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.08);
}

.brand-panel h1 {
  margin: 10px 0 12px;
  font-size: 26px;
  line-height: 1.15;
}

.brand-panel p {
  margin: 0;
  color: rgba(244, 248, 252, 0.78);
  line-height: 1.6;
}

.brand-kicker {
  margin: 0;
  text-transform: uppercase;
  letter-spacing: 0.14em;
  font-size: 12px;
  color: #9fc0ff;
}

:deep(.side-menu) {
  border-right: none;
  background: transparent;
}

:deep(.side-menu .el-menu-item) {
  color: rgba(244, 248, 252, 0.88);
  border-radius: 14px;
  margin-bottom: 8px;
}

:deep(.side-menu .el-menu-item.is-active) {
  background: rgba(255, 255, 255, 0.12);
  color: #ffffff;
}

:deep(.side-menu .el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.08);
  color: #ffffff;
}

.layout-main {
  display: grid;
  grid-template-rows: auto 1fr;
  min-width: 0;
}

.layout-header {
  padding: 20px 28px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid rgba(23, 50, 77, 0.08);
  background: rgba(255, 255, 255, 0.58);
  backdrop-filter: blur(12px);
}

.header-label {
  color: #5d7690;
  font-size: 12px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  margin-bottom: 6px;
}

.header-title {
  font-size: 22px;
  font-weight: 700;
}

.header-user {
  display: flex;
  align-items: center;
  gap: 14px;
  text-align: right;
}

.header-username {
  font-weight: 700;
}

.header-email {
  color: #5d7690;
  font-size: 14px;
}

.layout-content {
  padding: 28px;
}

@media (max-width: 1024px) {
  .layout-shell {
    grid-template-columns: 1fr;
  }

  .layout-aside {
    border-right: none;
    border-bottom: 1px solid rgba(23, 50, 77, 0.08);
  }
}

@media (max-width: 768px) {
  .layout-header {
    padding: 18px;
    flex-direction: column;
    align-items: stretch;
  }

  .header-user {
    justify-content: space-between;
    text-align: left;
  }

  .layout-content {
    padding: 18px;
  }
}
</style>
