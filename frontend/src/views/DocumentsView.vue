<template>
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px">
      <div>
        <h2 style="margin: 0 0 6px">文档管理</h2>
        <div style="color: #666; font-size: 13px">
          <span v-if="processingCount > 0">当前有 {{ processingCount }} 个文档正在处理中，页面会自动刷新。</span>
          <span v-else>当前没有处理中任务。</span>
        </div>
      </div>
      <div style="display: flex; gap: 12px; align-items: center">
        <el-select v-model="kbId" placeholder="选择知识库" style="width: 220px" @change="loadDocuments">
          <el-option v-for="item in kbs" :key="item.id" :value="item.id" :label="item.name" />
        </el-select>
        <el-upload :show-file-list="false" :http-request="uploadFiles" multiple>
          <el-button type="primary">批量上传</el-button>
        </el-upload>
        <el-button @click="batchReparse" :disabled="selectedRows.length === 0">批量重解析</el-button>
        <el-button @click="loadDocuments">手动刷新</el-button>
      </div>
    </div>

    <el-table :data="documents" class="panel" style="padding: 12px" @selection-change="selectedRows = $event">
      <el-table-column type="selection" width="48" />
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="file_name" label="文件名" min-width="220" />
      <el-table-column label="状态" width="140">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="进度" width="120">
        <template #default="{ row }">
          <span>{{ statusProgress(row.status) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="任务来源" width="120">
        <template #default="{ row }">
          <el-tag :type="taskSourceTagType(row.task_source)">{{ taskSourceLabel(row.task_source) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="retry_count" label="重试次数" width="100" />
      <el-table-column prop="chunk_count" label="分块数" width="100" />
      <el-table-column prop="error_message" label="失败原因" min-width="220" />
      <el-table-column label="操作" width="260">
        <template #default="{ row }">
          <el-button size="small" @click="viewChunks(row)" :disabled="row.status !== 'done'">查看分块</el-button>
          <el-button size="small" @click="reparse(row)">重解析</el-button>
          <el-button size="small" type="danger" @click="removeDoc(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="chunkVisible" title="文档分块" width="900px">
      <el-table :data="chunks">
        <el-table-column prop="chunk_index" label="序号" width="80" />
        <el-table-column prop="chunk_text" label="内容" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import http from "../api/http";

const kbs = ref([]);
const documents = ref([]);
const kbId = ref();
const selectedRows = ref([]);
const chunkVisible = ref(false);
const chunks = ref([]);
const pollingTimer = ref(null);

const processingStatuses = new Set(["queued", "parsing", "embedding"]);

const processingCount = computed(() => documents.value.filter((item) => processingStatuses.has(item.status)).length);

function statusLabel(status) {
  const mapping = {
    queued: "排队中",
    parsing: "解析中",
    embedding: "向量化中",
    done: "已完成",
    failed: "失败",
  };
  return mapping[status] || status;
}

function statusTagType(status) {
  const mapping = {
    queued: "warning",
    parsing: "warning",
    embedding: "primary",
    done: "success",
    failed: "danger",
  };
  return mapping[status] || "info";
}

function statusProgress(status) {
  const mapping = {
    queued: "0%",
    parsing: "35%",
    embedding: "75%",
    done: "100%",
    failed: "-",
  };
  return mapping[status] || "-";
}

function taskSourceLabel(taskSource) {
  const mapping = {
    celery: "Celery",
    background: "Background",
  };
  return mapping[taskSource] || "-";
}

function taskSourceTagType(taskSource) {
  const mapping = {
    celery: "success",
    background: "info",
  };
  return mapping[taskSource] || "info";
}

function stopPolling() {
  if (pollingTimer.value) {
    clearInterval(pollingTimer.value);
    pollingTimer.value = null;
  }
}

function syncPolling() {
  if (processingCount.value > 0 && !pollingTimer.value) {
    pollingTimer.value = setInterval(() => {
      loadDocuments({ silent: true });
    }, 3000);
  } else if (processingCount.value === 0) {
    stopPolling();
  }
}

async function loadKbs() {
  const { data } = await http.get("/kbs");
  kbs.value = data;
  if (!kbId.value && data.length) kbId.value = data[0].id;
}

async function loadDocuments(options = {}) {
  const { silent = false } = options;
  const { data } = await http.get("/documents", { params: kbId.value ? { kb_id: kbId.value } : {} });
  documents.value = data;
  syncPolling();
  if (!silent && processingCount.value > 0) {
    ElMessage.info("检测到文档正在处理中，页面会自动轮询刷新。");
  }
}

async function uploadFiles(option) {
  if (!kbId.value) {
    ElMessage.warning("请先选择知识库");
    return;
  }
  const formData = new FormData();
  formData.append("kb_id", kbId.value);
  formData.append("files", option.file);
  const { fileList } = option;
  if (Array.isArray(fileList) && fileList.length > 1) {
    formData.delete("files");
    fileList.forEach((item) => formData.append("files", item));
  }
  await http.post("/documents/upload/batch", formData);
  ElMessage.success("已提交批量上传任务");
  await loadDocuments();
}

async function batchReparse() {
  await http.post(
    "/documents/reparse/batch",
    selectedRows.value.map((item) => item.id),
  );
  ElMessage.success("已提交批量重解析任务");
  await loadDocuments();
}

async function viewChunks(row) {
  const { data } = await http.get(`/documents/${row.id}/chunks`);
  chunks.value = data;
  chunkVisible.value = true;
}

async function reparse(row) {
  await http.post(`/documents/${row.id}/reparse`);
  ElMessage.success("已重新提交解析任务");
  await loadDocuments();
}

async function removeDoc(row) {
  await ElMessageBox.confirm(`确认删除文档《${row.file_name}》吗？`, "删除确认", { type: "warning" });
  await http.delete(`/documents/${row.id}`);
  ElMessage.success("删除成功");
  await loadDocuments();
}

onMounted(async () => {
  await loadKbs();
  await loadDocuments();
});

onBeforeUnmount(() => {
  stopPolling();
});
</script>
