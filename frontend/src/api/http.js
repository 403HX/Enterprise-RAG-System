import axios from "axios";
import { ElMessage } from "element-plus";

const http = axios.create({
  baseURL: "http://127.0.0.1:8000/api",
});

function getErrorMessage(error) {
  const data = error?.response?.data;
  return data?.detail || data?.error?.message || "";
}

http.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

http.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    const detail = getErrorMessage(error);

    if (status === 401) {
      localStorage.removeItem("token");
      if (window.location.pathname !== "/login") {
        ElMessage.error(detail || "登录已失效，请重新登录");
        window.location.href = "/login";
      }
      return Promise.reject(error);
    }

    if (status === 403) {
      ElMessage.error(detail || "无权限执行该操作");
      return Promise.reject(error);
    }

    if (status === 429) {
      ElMessage.error(detail || "请求过于频繁，请稍后再试");
      return Promise.reject(error);
    }

    if (detail && status >= 400) {
      ElMessage.error(detail);
    }

    return Promise.reject(error);
  },
);

export default http;
