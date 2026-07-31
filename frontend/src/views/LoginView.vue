<template>
  <div class="page-shell" style="display: grid; place-items: center">
    <div class="panel" style="width: 420px; padding: 32px">
      <h2 style="margin-top: 0">登录系统</h2>
      <el-form @submit.prevent="submit">
        <el-form-item label="用户名">
          <el-input v-model="form.username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password />
        </el-form-item>
        <el-button type="primary" style="width: 100%" @click="submit">登录</el-button>
      </el-form>
      <el-divider />
      <el-button style="width: 100%" @click="register">没有账号，注册一个</el-button>
    </div>
  </div>
</template>

<script setup>
import { reactive } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import http from "../api/http";

const router = useRouter();
const form = reactive({ username: "", password: "" });

async function submit() {
  const { data } = await http.post("/auth/login", form);
  localStorage.setItem("token", data.access_token);
  router.push("/chat");
}

async function register() {
  if (!form.username || !form.password) {
    ElMessage.warning("请先填写用户名和密码");
    return;
  }
  await http.post("/auth/register", { ...form, email: null });
  ElMessage.success("注册成功，请重新点击登录");
}
</script>
