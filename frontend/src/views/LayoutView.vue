<template>
  <div class="page-shell">
    <el-container class="panel" style="overflow: hidden; min-height: calc(100vh - 48px)">
      <el-aside width="220px" style="background: #12213f; color: #fff; padding: 24px">
        <div style="font-size: 22px; font-weight: 700; margin-bottom: 24px">Enterprise RAG</div>
        <el-menu
          router
          background-color="#12213f"
          text-color="#d6def0"
          active-text-color="#ffffff"
          :default-active="$route.path"
        >
          <el-menu-item index="/chat">问答</el-menu-item>
          <el-menu-item index="/documents">文档</el-menu-item>
          <el-menu-item index="/kbs">知识库</el-menu-item>
          <el-menu-item index="/logs">日志</el-menu-item>
          <el-menu-item index="/monitor">监控</el-menu-item>
          <el-menu-item index="/settings">配置</el-menu-item>
          <el-menu-item index="/users">用户</el-menu-item>
        </el-menu>
        <el-button style="margin-top: 24px" @click="logout">退出登录</el-button>
      </el-aside>
      <el-main style="padding: 24px">
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { useRouter } from "vue-router";

const router = useRouter();

function logout() {
  localStorage.removeItem("token");
  router.push("/login");
}
</script>
