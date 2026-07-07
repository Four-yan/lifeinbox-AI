<script setup>
import { reactive } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";

import { useAuthStore } from "../stores/auth";

const router = useRouter();
const authStore = useAuthStore();

const form = reactive({
  username: "",
  email: "",
  password: "",
});

const submit = async () => {
  try {
    await authStore.register(form);
    ElMessage.success("注册成功，请登录");
    router.push({
      path: "/login",
      query: { email: form.email },
    });
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || error.response?.data?.message || "注册失败");
  }
};
</script>

<template>
  <div class="auth-shell">
    <section class="auth-panel">
      <div class="auth-copy">
        <p class="auth-kicker">Portfolio Ready</p>
        <h1>创建你的 LifeInbox AI 账号</h1>
        <p>用一个轻量但完整的前端入口，把后端的 AI 分类、提醒生成、标签归档和历史检索能力真正展示出来。</p>
      </div>

      <div class="auth-card card-panel">
        <h2>注册账号</h2>
        <p class="muted">注册后即可体验个人生活事务收件箱。</p>

        <el-form label-position="top" @submit.prevent="submit">
          <el-form-item label="用户名">
            <el-input v-model="form.username" placeholder="请输入用户名" />
          </el-form-item>
          <el-form-item label="邮箱">
            <el-input v-model="form.email" placeholder="name@example.com" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="form.password" placeholder="至少 8 位密码" show-password type="password" />
          </el-form-item>
          <el-button :loading="authStore.loading" class="auth-button" type="primary" @click="submit">
            注册
          </el-button>
        </el-form>

        <div class="auth-footer">
          <span class="muted">已经有账号？</span>
          <router-link to="/login">去登录</router-link>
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
  color: #16a085;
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
