import { createRouter, createWebHistory } from "vue-router";

import MainLayout from "../layouts/MainLayout.vue";
import DashboardView from "../views/DashboardView.vue";
import LoginView from "../views/LoginView.vue";
import InboxCreateView from "../views/InboxCreateView.vue";
import InboxDetailView from "../views/InboxDetailView.vue";
import InboxListView from "../views/InboxListView.vue";
import RegisterView from "../views/RegisterView.vue";
import ReminderListView from "../views/ReminderListView.vue";
import SearchView from "../views/SearchView.vue";
import SettingsView from "../views/SettingsView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/dashboard" },
    { path: "/login", name: "login", component: LoginView, meta: { public: true } },
    { path: "/register", name: "register", component: RegisterView, meta: { public: true } },
    {
      path: "/",
      component: MainLayout,
      children: [
        { path: "dashboard", name: "dashboard", component: DashboardView },
        { path: "inbox", name: "inbox", component: InboxListView },
        { path: "inbox/create", name: "inbox-create", component: InboxCreateView },
        { path: "inbox/:id", name: "inbox-detail", component: InboxDetailView, props: true },
        { path: "reminders", name: "reminders", component: ReminderListView },
        { path: "search", name: "search", component: SearchView },
        { path: "settings", name: "settings", component: SettingsView },
      ],
    },
  ],
});

router.beforeEach((to) => {
  const token = localStorage.getItem("lifeinbox-token");
  if (!to.meta.public && !token) {
    return "/login";
  }
  if ((to.path === "/login" || to.path === "/register") && token) {
    return "/dashboard";
  }
  return true;
});

export default router;
