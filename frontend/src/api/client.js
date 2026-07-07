import axios from "axios";
import { ElMessage } from "element-plus";

let isRedirecting = false;

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1",
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("lifeinbox-token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => {
    isRedirecting = false;
    return response;
  },
  (error) => {
    const status = error.response?.status;
    const message = error.response?.data?.message || error.response?.data?.detail || error.message || "Request failed";

    if (!error.config?.suppressErrorMessage) {
      ElMessage.error(message);
    }

    if (status === 401) {
      localStorage.removeItem("lifeinbox-token");
      if (!isRedirecting && window.location.pathname !== "/login") {
        isRedirecting = true;
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  },
);

export default apiClient;
