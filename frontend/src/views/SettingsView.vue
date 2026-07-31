<template>
  <div style="display: grid; gap: 20px">
    <div class="panel" style="padding: 20px">
      <h2 style="margin-top: 0">系统配置</h2>
      <el-form label-width="180px">
        <el-form-item label="检索返回 Top K">
          <el-input-number v-model="retrieval.top_k" :min="1" :max="20" />
        </el-form-item>
        <el-form-item label="分块长度">
          <el-input-number v-model="retrieval.chunk_size" :min="100" :max="4000" />
        </el-form-item>
        <el-form-item label="分块重叠长度">
          <el-input-number v-model="retrieval.chunk_overlap" :min="0" :max="1000" />
        </el-form-item>
        <el-form-item label="启用 Reranker">
          <el-switch v-model="retrieval.use_reranker" />
        </el-form-item>
        <el-form-item label="Reranker 候选数">
          <el-input-number
            v-model="retrieval.rerank_candidate_count"
            :min="1"
            :max="100"
            :disabled="!retrieval.use_reranker"
          />
        </el-form-item>
        <el-form-item label="启用检索缓存">
          <el-switch v-model="retrieval.use_retrieval_cache" />
        </el-form-item>
        <el-form-item label="检索缓存 TTL(秒)">
          <el-input-number
            v-model="retrieval.retrieval_cache_ttl_seconds"
            :min="30"
            :max="86400"
            :disabled="!retrieval.use_retrieval_cache"
          />
        </el-form-item>
        <el-form-item label="启用问答缓存">
          <el-switch v-model="retrieval.use_answer_cache" />
        </el-form-item>
        <el-form-item label="问答缓存 TTL(秒)">
          <el-input-number
            v-model="retrieval.answer_cache_ttl_seconds"
            :min="30"
            :max="86400"
            :disabled="!retrieval.use_answer_cache"
          />
        </el-form-item>
        <el-form-item label="启用接口限流">
          <el-switch v-model="retrieval.use_rate_limit" />
        </el-form-item>
        <el-form-item label="登录限流次数">
          <el-input-number
            v-model="retrieval.login_rate_limit"
            :min="1"
            :max="1000"
            :disabled="!retrieval.use_rate_limit"
          />
        </el-form-item>
        <el-form-item label="登录限流窗口(秒)">
          <el-input-number
            v-model="retrieval.login_rate_limit_window_seconds"
            :min="1"
            :max="86400"
            :disabled="!retrieval.use_rate_limit"
          />
        </el-form-item>
        <el-form-item label="问答限流次数">
          <el-input-number
            v-model="retrieval.chat_rate_limit"
            :min="1"
            :max="1000"
            :disabled="!retrieval.use_rate_limit"
          />
        </el-form-item>
        <el-form-item label="问答限流窗口(秒)">
          <el-input-number
            v-model="retrieval.chat_rate_limit_window_seconds"
            :min="1"
            :max="86400"
            :disabled="!retrieval.use_rate_limit"
          />
        </el-form-item>
        <el-form-item label="摘要触发消息数">
          <el-input-number v-model="prompt.summary_trigger_messages" :min="4" :max="100" />
        </el-form-item>
        <el-form-item label="保留最近消息数">
          <el-input-number v-model="prompt.summary_keep_recent" :min="2" :max="30" />
        </el-form-item>
        <el-form-item label="系统 Prompt">
          <el-input v-model="prompt.system_prompt" type="textarea" :rows="5" />
        </el-form-item>
      </el-form>
      <el-button type="primary" @click="saveSettings">保存配置</el-button>
    </div>

    <div class="panel" style="padding: 20px">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px">
        <h2 style="margin: 0">模型配置</h2>
        <el-button type="primary" @click="openCreateDialog">新增模型</el-button>
      </div>

      <el-table :data="models">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="model_type" label="类型" width="100" />
        <el-table-column prop="provider" label="提供方" width="140" />
        <el-table-column prop="model_name" label="模型名称" min-width="180" />
        <el-table-column prop="base_url" label="Base URL" min-width="220" />
        <el-table-column label="启用" width="90">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? "是" : "否" }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="默认" width="90">
          <template #default="{ row }">
            <el-tag :type="row.is_default ? 'warning' : 'info'">{{ row.is_default ? "是" : "否" }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" @click="editModel(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="removeModel(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑模型' : '新增模型'" width="640px">
      <el-form label-width="120px">
        <el-form-item label="模型类型">
          <el-select v-model="modelForm.model_type" :disabled="!!editingId">
            <el-option label="chat" value="chat" />
            <el-option label="embedding" value="embedding" />
          </el-select>
        </el-form-item>
        <el-form-item label="提供方">
          <el-input v-model="modelForm.provider" />
        </el-form-item>
        <el-form-item label="模型名称">
          <el-input v-model="modelForm.model_name" />
        </el-form-item>
        <el-form-item label="Base URL">
          <el-input v-model="modelForm.base_url" />
        </el-form-item>
        <el-form-item label="API Key">
          <el-input v-model="modelForm.api_key" type="password" show-password />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="modelForm.is_active" />
        </el-form-item>
        <el-form-item label="设为默认">
          <el-switch v-model="modelForm.is_default" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveModel">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import http from "../api/http";

const retrieval = reactive({
  top_k: 6,
  chunk_size: 500,
  chunk_overlap: 100,
  use_reranker: true,
  rerank_candidate_count: 12,
  use_retrieval_cache: true,
  retrieval_cache_ttl_seconds: 900,
  use_answer_cache: true,
  answer_cache_ttl_seconds: 1800,
  use_rate_limit: true,
  login_rate_limit: 10,
  login_rate_limit_window_seconds: 60,
  chat_rate_limit: 20,
  chat_rate_limit_window_seconds: 60,
});

const prompt = reactive({
  system_prompt: "",
  summary_trigger_messages: 12,
  summary_keep_recent: 6,
});

const models = ref([]);
const dialogVisible = ref(false);
const editingId = ref(null);
const modelForm = reactive({
  model_type: "chat",
  provider: "",
  model_name: "",
  base_url: "",
  api_key: "",
  is_active: true,
  is_default: false,
});

async function loadSettings() {
  const { data } = await http.get("/settings");
  Object.assign(retrieval, data.retrieval);
  Object.assign(prompt, data.prompt);
}

async function loadModels() {
  const { data } = await http.get("/settings/models");
  models.value = data;
}

async function saveSettings() {
  await http.put("/settings/retrieval", retrieval);
  await http.put("/settings/prompt", prompt);
  ElMessage.success("配置已保存");
}

function openCreateDialog() {
  editingId.value = null;
  Object.assign(modelForm, {
    model_type: "chat",
    provider: "",
    model_name: "",
    base_url: "",
    api_key: "",
    is_active: true,
    is_default: false,
  });
  dialogVisible.value = true;
}

function editModel(row) {
  editingId.value = row.id;
  Object.assign(modelForm, {
    model_type: row.model_type,
    provider: row.provider,
    model_name: row.model_name,
    base_url: row.base_url || "",
    api_key: row.api_key || "",
    is_active: row.is_active,
    is_default: row.is_default,
  });
  dialogVisible.value = true;
}

async function saveModel() {
  if (editingId.value) {
    await http.put(`/settings/models/${editingId.value}`, modelForm);
  } else {
    await http.post("/settings/models", modelForm);
  }
  dialogVisible.value = false;
  ElMessage.success("模型配置已保存");
  await loadModels();
}

async function removeModel(row) {
  await ElMessageBox.confirm(`确认删除模型“${row.model_name}”吗？`, "删除确认", {
    type: "warning",
  });
  await http.delete(`/settings/models/${row.id}`);
  ElMessage.success("模型已删除");
  await loadModels();
}

onMounted(async () => {
  await loadSettings();
  await loadModels();
});
</script>
