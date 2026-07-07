<script setup>
import { reactive } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";

import { useAuthStore } from "../stores/auth";

const router = useRouter();
const authStore = useAuthStore();

const form = reactive({
  email: "",
  password: "",
});

const submit = async () => {
  try {
    await authStore.login(form);
    ElMessage.success("登录成功");
    router.push("/dashboard");
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || error.response?.data?.message || "登录失败");
  }
};
</script>

<template>
  <div class="auth-shell">
    <section class="auth-panel">
      <div class="auth-copy">
        <p class="auth-kicker">LifeInbox AI</p>
        <h1>登录你的生活事务智能收件箱</h1>
        <p>统一管理账单、快递、合同、预约和订阅，把分散通知整理成可提醒、可检索、可归档的个人事务台。</p>
      </div>

      <div class="auth-card card-panel">
        <h2>欢迎回来</h2>
        <p class="muted">输入账号后即可继续查看你的生活收件箱。</p>

        <el-form label-position="top" @submit.prevent="submit">
          <el-form-item label="邮箱">
            <el-input v-model="form.email" placeholder="name@example.com" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="form.password" placeholder="请输入密码" show-password type="password" />
          </el-form-item>
          <el-button :loading="authStore.loading" class="auth-button" type="primary" @click="submit">
            登录
          </el-button>
        </el-form>

        <div class="auth-footer">
          <span class="muted">还没有账号？</span>
          <router-link to="/register">去注册</router-link>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.auth-shell {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
}

.auth-panel {
  width: min(1080px, 100%);
  display: grid;
  grid-template-columns: 1.1fr 0.9fr;
  gap: 28px;
  align-items: center;
}

.auth-copy {
  padding: 20px 8px;
}

.auth-kicker {
  margin: 0 0 12px;
  color: #2f6fed;
  text-transform: uppercase;
  letter-spacing: 0.16em;
  font-size: 12px;
  font-weight: 700;
}

.auth-copy h1 {
  margin: 0 0 14px;
  font-size: 48px;
  line-height: 1.08;
}

.auth-copy p {
  margin: 0;
  color: #59708a;
  line-height: 1.8;
  max-width: 560px;
}

.auth-card {
  padding: 28px;
}

.auth-card h2 {
  margin: 0 0 6px;
}

.auth-button {
  width: 100%;
}

.auth-footer {
  margin-top: 18px;
  display: flex;
  gap: 8px;
  justify-content: center;
}

@media (max-width: 900px) {
  .auth-panel {
    grid-template-columns: 1fr;
  }

  .auth-copy h1 {
    font-size: 38px;
  }
}
</style>
