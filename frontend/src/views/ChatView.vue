<template>
  <div style="display: grid; grid-template-columns: 320px 320px 1fr; gap: 20px">
    <div class="panel" style="padding: 20px">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px">
        <h3 style="margin: 0">会话列表</h3>
        <el-button size="small" @click="startNewSession">新会话</el-button>
      </div>
      <div v-if="sessions.length === 0" style="color: #6b7280">暂无会话</div>
      <div
        v-for="item in sessions"
        :key="item.id"
        style="padding: 12px; border-radius: 12px; margin-bottom: 10px; background: #f3f6fb"
      >
        <div style="display: flex; justify-content: space-between; gap: 8px">
          <div style="font-weight: 600; cursor: pointer; flex: 1" @click="selectSession(item)">
            {{ item.title || `会话 ${item.id}` }}
          </div>
          <el-dropdown trigger="click">
            <el-button size="small">操作</el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="renameSession(item)">重命名</el-dropdown-item>
                <el-dropdown-item @click="clearSession(item)">清空</el-dropdown-item>
                <el-dropdown-item @click="deleteSession(item)">删除</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
        <div style="font-size: 12px; color: #6b7280; margin-top: 4px">#{{ item.id }}</div>
        <div v-if="item.summary" style="font-size: 12px; color: #6b7280; margin-top: 4px">
          {{ item.summary }}
        </div>
      </div>
    </div>

    <div class="panel" style="padding: 20px">
      <h3 style="margin-top: 0">提问设置</h3>
      <el-select v-model="kbId" placeholder="选择知识库" style="width: 100%; margin-bottom: 12px" @change="onKbChange">
        <el-option v-for="item in kbs" :key="item.id" :value="item.id" :label="item.name" />
      </el-select>
      <el-input v-model="question" type="textarea" :rows="6" placeholder="请输入你的问题" />
      <el-button type="primary" :loading="streaming" style="margin-top: 12px; width: 100%" @click="ask">
        开始问答
      </el-button>
    </div>

    <div class="panel" style="padding: 20px">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px">
        <h3 style="margin: 0">问答记录</h3>
        <div style="display: flex; gap: 8px">
          <el-tag v-if="retrievalCacheHit" type="warning">检索缓存命中</el-tag>
          <el-tag v-if="answerCacheHit" type="success">回答来自缓存</el-tag>
          <el-tag v-else-if="answer" type="info">回答实时生成</el-tag>
        </div>
      </div>

      <div v-if="messages.length" style="margin-bottom: 20px">
        <div
          v-for="item in messages"
          :key="item.id"
          :style="{
            marginBottom: '12px',
            padding: '12px',
            borderRadius: '12px',
            background: item.role === 'user' ? '#eef4ff' : '#f8fafc'
          }"
        >
          <div style="font-weight: 700; margin-bottom: 6px">{{ item.role === "user" ? "用户" : "助手" }}</div>
          <div style="white-space: pre-wrap; line-height: 1.7">{{ item.content }}</div>
        </div>
      </div>

      <div style="white-space: pre-wrap; line-height: 1.7; margin-bottom: 20px">{{ answer }}</div>

      <h4>引用片段</h4>
      <el-card v-for="(item, index) in references" :key="index" style="margin-bottom: 12px">
        <template #header>
          <div style="display: flex; justify-content: space-between">
            <span>{{ item.file_name || `文档 ${item.document_id}` }}</span>
            <span>chunk {{ item.chunk_index }}</span>
          </div>
        </template>
        <div style="white-space: pre-wrap">{{ item.content }}</div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import http from "../api/http";

const kbs = ref([]);
const kbId = ref();
const question = ref("");
const answer = ref("回答会显示在这里");
const references = ref([]);
const sessions = ref([]);
const currentSessionId = ref();
const messages = ref([]);
const streaming = ref(false);
const retrievalCacheHit = ref(false);
const answerCacheHit = ref(false);

async function loadKbs() {
  const { data } = await http.get("/kbs");
  kbs.value = data;
  if (!kbId.value && data.length) kbId.value = data[0].id;
}

async function loadSessions() {
  const { data } = await http.get("/chat/sessions", { params: kbId.value ? { kb_id: kbId.value } : {} });
  sessions.value = data;
}

async function loadMessages(sessionId) {
  const { data } = await http.get(`/chat/sessions/${sessionId}/messages`);
  messages.value = data;
  const latestAssistant = [...data].reverse().find((item) => item.role === "assistant");
  references.value = Array.isArray(latestAssistant?.references_json) ? latestAssistant.references_json : [];
}

async function ask() {
  if (streaming.value) return;
  if (!kbId.value || !question.value.trim()) {
    ElMessage.warning("请选择知识库并输入问题");
    return;
  }

  const token = localStorage.getItem("token");
  streaming.value = true;
  answer.value = "";
  references.value = [];
  retrievalCacheHit.value = false;
  answerCacheHit.value = false;

  try {
    const response = await fetch("http://127.0.0.1:8000/api/chat/ask/stream", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        kb_id: kbId.value,
        question: question.value,
        session_id: currentSessionId.value || null,
      }),
    });

    if (!response.ok) {
      let detail = "流式请求失败";
      try {
        const body = await response.json();
        detail = body.detail || detail;
      } catch {}
      throw new Error(detail);
    }

    if (!response.body) {
      throw new Error("流式响应体为空");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      while (buffer.includes("\n\n")) {
        const index = buffer.indexOf("\n\n");
        const rawEvent = buffer.slice(0, index);
        buffer = buffer.slice(index + 2);
        handleSseEvent(rawEvent);
      }
    }

    question.value = "";
    await loadSessions();
    if (currentSessionId.value) {
      await loadMessages(currentSessionId.value);
    }
  } catch (error) {
    ElMessage.error(error.message || "问答失败");
  } finally {
    streaming.value = false;
  }
}

function handleSseEvent(rawEvent) {
  const lines = rawEvent.split("\n");
  const eventLine = lines.find((line) => line.startsWith("event:"));
  const dataLine = lines.find((line) => line.startsWith("data:"));
  if (!eventLine || !dataLine) return;

  const event = eventLine.replace("event:", "").trim();
  const payload = JSON.parse(dataLine.replace("data:", "").trim());

  if (event === "meta") {
    currentSessionId.value = payload.session_id;
    references.value = payload.references || [];
    retrievalCacheHit.value = !!payload.retrieval_cache_hit;
    messages.value = [];
    return;
  }

  if (event === "delta") {
    answer.value += payload.content || "";
    return;
  }

  if (event === "done") {
    answer.value = payload.answer || answer.value;
    answerCacheHit.value = !!payload.cache_hit;
    return;
  }

  if (event === "error") {
    throw new Error(payload.message || "流式生成失败");
  }
}

async function selectSession(item) {
  currentSessionId.value = item.id;
  answer.value = "";
  answerCacheHit.value = false;
  retrievalCacheHit.value = false;
  await loadMessages(item.id);
}

async function startNewSession() {
  if (!kbId.value) {
    ElMessage.warning("请先选择知识库");
    return;
  }
  const { data } = await http.post("/chat/sessions", { kb_id: kbId.value, title: "新会话" });
  currentSessionId.value = data.id;
  messages.value = [];
  references.value = [];
  answer.value = "回答会显示在这里";
  answerCacheHit.value = false;
  retrievalCacheHit.value = false;
  await loadSessions();
}

async function renameSession(item) {
  const result = await ElMessageBox.prompt("输入新的会话标题", "重命名会话", {
    inputValue: item.title || "",
  });
  await http.put(`/chat/sessions/${item.id}`, { title: result.value });
  ElMessage.success("会话标题已更新");
  await loadSessions();
}

async function clearSession(item) {
  await ElMessageBox.confirm("确认清空当前会话的消息记录吗？", "清空确认", { type: "warning" });
  await http.post(`/chat/sessions/${item.id}/clear`);
  if (currentSessionId.value === item.id) {
    messages.value = [];
    references.value = [];
    answer.value = "回答会显示在这里";
    answerCacheHit.value = false;
    retrievalCacheHit.value = false;
  }
  ElMessage.success("会话已清空");
  await loadSessions();
}

async function deleteSession(item) {
  await ElMessageBox.confirm("确认删除当前会话吗？", "删除确认", { type: "warning" });
  await http.delete(`/chat/sessions/${item.id}`);
  if (currentSessionId.value === item.id) {
    currentSessionId.value = null;
    messages.value = [];
    references.value = [];
    answer.value = "回答会显示在这里";
    answerCacheHit.value = false;
    retrievalCacheHit.value = false;
  }
  ElMessage.success("会话已删除");
  await loadSessions();
}

async function onKbChange() {
  currentSessionId.value = null;
  messages.value = [];
  references.value = [];
  answer.value = "回答会显示在这里";
  answerCacheHit.value = false;
  retrievalCacheHit.value = false;
  await loadSessions();
}

onMounted(async () => {
  await loadKbs();
  await loadSessions();
});
</script>
