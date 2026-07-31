import { createRouter, createWebHistory } from "vue-router";
import LayoutView from "../views/LayoutView.vue";
import LoginView from "../views/LoginView.vue";
import ChatView from "../views/ChatView.vue";
import DocumentsView from "../views/DocumentsView.vue";
import KbView from "../views/KbView.vue";
import LogsView from "../views/LogsView.vue";
import SettingsView from "../views/SettingsView.vue";
import UsersView from "../views/UsersView.vue";
import MonitorView from "../views/MonitorView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", component: LoginView },
    {
      path: "/",
      component: LayoutView,
      children: [
        { path: "", redirect: "/chat" },
        { path: "/chat", component: ChatView },
        { path: "/documents", component: DocumentsView },
        { path: "/kbs", component: KbView },
        { path: "/logs", component: LogsView },
        { path: "/monitor", component: MonitorView },
        { path: "/settings", component: SettingsView },
        { path: "/users", component: UsersView },
      ],
    },
  ],
});

router.beforeEach((to) => {
  const token = localStorage.getItem("token");
  if (to.path !== "/login" && !token) return "/login";
  if (to.path === "/login" && token) return "/chat";
  return true;
});

export default router;
