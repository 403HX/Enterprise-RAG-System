<template>
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px">
      <h2>日志中心</h2>
      <div style="display: flex; gap: 12px">
        <el-radio-group v-model="tab" @change="changeTab">
          <el-radio-button label="retrieval">检索日志</el-radio-button>
          <el-radio-button label="generation">生成日志</el-radio-button>
        </el-radio-group>
        <el-button @click="loadLogs">刷新</el-button>
      </div>
    </div>

    <el-table v-if="tab === 'retrieval'" :data="rows" class="panel" style="padding: 12px">
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="kb_id" label="知识库" width="100" />
      <el-table-column prop="query_text" label="问题" min-width="220" />
      <el-table-column label="缓存命中" width="100">
        <template #default="{ row }">
          <el-tag :type="row.cache_hit ? 'success' : 'info'">{{ row.cache_hit ? "是" : "否" }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="vector_hits" label="向量命中" width="100" />
      <el-table-column prop="keyword_hits" label="关键词命中" width="110" />
      <el-table-column prop="final_hits" label="最终片段" width="100" />
      <el-table-column prop="latency_ms" label="耗时(ms)" width="100" />
      <el-table-column prop="error_message" label="错误信息" min-width="220" />
      <el-table-column prop="created_at" label="时间" width="180" />
    </el-table>

    <el-table v-else :data="rows" class="panel" style="padding: 12px">
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="kb_id" label="知识库" width="100" />
      <el-table-column prop="question_text" label="问题" min-width="220" />
      <el-table-column prop="model_name" label="模型" width="180" />
      <el-table-column label="缓存命中" width="100">
        <template #default="{ row }">
          <el-tag :type="row.cache_hit ? 'success' : 'info'">{{ row.cache_hit ? "是" : "否" }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="latency_ms" label="耗时(ms)" width="100" />
      <el-table-column prop="error_message" label="错误信息" min-width="220" />
      <el-table-column prop="created_at" label="时间" width="180" />
    </el-table>

    <div style="display: flex; justify-content: flex-end; margin-top: 16px">
      <el-pagination
        background
        layout="prev, pager, next, total"
        :current-page="page"
        :page-size="pageSize"
        :total="total"
        @current-change="changePage"
      />
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import http from "../api/http";

const tab = ref("retrieval");
const rows = ref([]);
const page = ref(1);
const pageSize = ref(10);
const total = ref(0);

function statusLabel(status) {
  if (status === "success") return "成功";
  if (status === "failed") return "失败";
  if (status === "rate_limited") return "限流拒绝";
  return status || "未知";
}

function statusTagType(status) {
  if (status === "success") return "success";
  if (status === "rate_limited") return "warning";
  if (status === "failed") return "danger";
  return "info";
}

async function loadLogs() {
  const endpoint = tab.value === "retrieval" ? "/logs/retrievals" : "/logs/generations";
  const { data } = await http.get(endpoint, {
    params: {
      page: page.value,
      page_size: pageSize.value,
    },
  });
  rows.value = data.items;
  total.value = data.total;
}

async function changePage(nextPage) {
  page.value = nextPage;
  await loadLogs();
}

async function changeTab() {
  page.value = 1;
  await loadLogs();
}

onMounted(loadLogs);
</script>
