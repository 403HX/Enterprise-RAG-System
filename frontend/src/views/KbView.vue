<template>
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px">
      <h2>知识库管理</h2>
      <el-button type="primary" @click="createKb">新建知识库</el-button>
    </div>
    <el-table :data="kbs" class="panel" style="padding: 12px">
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="description" label="描述" />
      <el-table-column label="操作" width="220">
        <template #default="{ row }">
          <el-button size="small" @click="openGrantDialog(row)">授权</el-button>
          <el-button size="small" type="danger" @click="removeKb(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="grantVisible" title="知识库授权" width="720px">
      <div style="display: flex; gap: 12px; align-items: center; margin-bottom: 16px">
        <el-select v-model="grantForm.user_id" placeholder="选择用户" style="width: 220px">
          <el-option v-for="user in users" :key="user.id" :value="user.id" :label="user.username" />
        </el-select>
        <el-switch v-model="grantForm.can_read" />
        <span>可读</span>
        <el-switch v-model="grantForm.can_write" />
        <span>可写</span>
        <el-button type="primary" @click="grantPermission">新增授权</el-button>
      </div>

      <el-table :data="permissions">
        <el-table-column prop="user_id" label="用户 ID" width="100" />
        <el-table-column label="用户名">
          <template #default="{ row }">{{ userNameMap[row.user_id] || row.user_id }}</template>
        </el-table-column>
        <el-table-column prop="can_read" label="可读" width="90">
          <template #default="{ row }">{{ row.can_read ? "是" : "否" }}</template>
        </el-table-column>
        <el-table-column prop="can_write" label="可写" width="90">
          <template #default="{ row }">{{ row.can_write ? "是" : "否" }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button size="small" type="danger" @click="removePermission(row)">移除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import http from "../api/http";

const kbs = ref([]);
const users = ref([]);
const permissions = ref([]);
const selectedKbId = ref(null);
const grantVisible = ref(false);
const grantForm = reactive({
  user_id: null,
  can_read: true,
  can_write: false,
});

const userNameMap = computed(() =>
  Object.fromEntries(users.value.map((item) => [item.id, item.username])),
);

async function load() {
  const { data } = await http.get("/kbs");
  kbs.value = data;
}

async function loadUsers() {
  try {
    const { data } = await http.get("/users");
    users.value = data;
  } catch {
    users.value = [];
  }
}

async function createKb() {
  const result = await ElMessageBox.prompt("输入知识库名称", "新建知识库");
  await http.post("/kbs", { name: result.value, description: "" });
  await load();
}

async function removeKb(row) {
  await ElMessageBox.confirm(`确认删除知识库《${row.name}》吗？这会删除关联文档和会话。`, "删除确认", {
    type: "warning",
  });
  await http.delete(`/kbs/${row.id}`);
  ElMessage.success("删除成功");
  await load();
}

async function openGrantDialog(row) {
  selectedKbId.value = row.id;
  grantVisible.value = true;
  await loadUsers();
  await loadPermissions();
}

async function loadPermissions() {
  const { data } = await http.get(`/kbs/${selectedKbId.value}/permissions`);
  permissions.value = data;
}

async function grantPermission() {
  await http.post(`/kbs/${selectedKbId.value}/permissions`, grantForm);
  ElMessage.success("授权成功");
  grantForm.user_id = null;
  grantForm.can_read = true;
  grantForm.can_write = false;
  await loadPermissions();
}

async function removePermission(row) {
  await http.delete(`/kbs/${selectedKbId.value}/permissions/${row.id}`);
  ElMessage.success("授权已移除");
  await loadPermissions();
}

onMounted(async () => {
  await load();
  await loadUsers();
});
</script>
