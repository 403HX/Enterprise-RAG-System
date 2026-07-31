<template>
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px">
      <h2>用户管理</h2>
    </div>
    <el-table :data="users" class="panel" style="padding: 12px">
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="username" label="用户名" />
      <el-table-column prop="email" label="邮箱" />
      <el-table-column label="管理员" width="120">
        <template #default="{ row }">
          <el-switch :model-value="row.is_admin" @change="(value) => updateAdmin(row, value)" />
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import http from "../api/http";

const users = ref([]);

async function loadUsers() {
  const { data } = await http.get("/users");
  users.value = data;
}

async function updateAdmin(row, value) {
  await http.put(`/users/${row.id}/admin`, { is_admin: value });
  ElMessage.success("用户权限已更新");
  await loadUsers();
}

onMounted(loadUsers);
</script>
