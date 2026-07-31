<template>
  <div style="display: grid; gap: 20px">
    <div class="panel" style="padding: 20px">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px">
        <h2 style="margin: 0">系统监控</h2>
        <el-button @click="loadAll">刷新</el-button>
      </div>
      <el-alert
        :title="health.status === 'ok' ? '系统状态正常' : '系统状态降级'"
        :type="health.status === 'ok' ? 'success' : 'warning'"
        show-icon
      />
      <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 16px">
        <el-card v-for="item in health.dependencies" :key="item.name">
          <div style="font-weight: 700; margin-bottom: 8px">{{ item.name }}</div>
          <el-tag :type="item.status === 'ok' ? 'success' : 'danger'">{{ item.status }}</el-tag>
          <div style="margin-top: 8px; color: #6b7280; word-break: break-all">{{ item.detail }}</div>
        </el-card>
      </div>
    </div>

    <div class="panel" style="padding: 20px">
      <h2 style="margin-top: 0">核心指标</h2>
      <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px">
        <el-card v-for="item in metricCards" :key="item.label">
          <div style="font-size: 13px; color: #6b7280">{{ item.label }}</div>
          <div style="font-size: 28px; font-weight: 700; margin-top: 8px">{{ item.value }}</div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive } from "vue";
import http from "../api/http";

const health = reactive({
  status: "unknown",
  app: "",
  env: "",
  dependencies: [],
});

const metrics = reactive({
  knowledge_bases: 0,
  documents: 0,
  queued_documents: 0,
  failed_documents: 0,
  document_retry_total: 0,
  document_chunks: 0,
  chat_sessions: 0,
  chat_messages: 0,
  retrieval_logs: 0,
  generation_logs: 0,
  failed_generations: 0,
  generation_last_24h: 0,
  avg_generation_latency_ms: 0,
  retrieval_cache_hits: 0,
  retrieval_cache_writes: 0,
  answer_cache_hits: 0,
  answer_cache_writes: 0,
  login_rate_limit_hits: 0,
  chat_rate_limit_hits: 0,
  active_model_configs: 0,
});

const metricCards = computed(() => [
  { label: "知识库数量", value: metrics.knowledge_bases },
  { label: "文档数量", value: metrics.documents },
  { label: "处理中文档", value: metrics.queued_documents },
  { label: "失败文档数", value: metrics.failed_documents },
  { label: "文档重试总数", value: metrics.document_retry_total },
  { label: "分块数量", value: metrics.document_chunks },
  { label: "会话数量", value: metrics.chat_sessions },
  { label: "消息数量", value: metrics.chat_messages },
  { label: "检索日志", value: metrics.retrieval_logs },
  { label: "生成日志", value: metrics.generation_logs },
  { label: "失败生成数", value: metrics.failed_generations },
  { label: "24小时生成量", value: metrics.generation_last_24h },
  { label: "平均生成耗时(ms)", value: metrics.avg_generation_latency_ms },
  { label: "检索缓存命中", value: metrics.retrieval_cache_hits },
  { label: "检索缓存写入", value: metrics.retrieval_cache_writes },
  { label: "问答缓存命中", value: metrics.answer_cache_hits },
  { label: "问答缓存写入", value: metrics.answer_cache_writes },
  { label: "登录限流命中", value: metrics.login_rate_limit_hits },
  { label: "问答限流命中", value: metrics.chat_rate_limit_hits },
  { label: "启用模型数", value: metrics.active_model_configs },
]);

async function loadAll() {
  const [{ data: healthData }, { data: metricsData }] = await Promise.all([
    http.get("/health"),
    http.get("/health/metrics"),
  ]);
  Object.assign(health, healthData);
  Object.assign(metrics, metricsData);
}

onMounted(loadAll);
</script>
