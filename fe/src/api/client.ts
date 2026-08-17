import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_URL ||
  import.meta.env.API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  "http://localhost:8081";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
    "ngrok-skip-browser-warning": "true",
  },
});

// Interceptor to attach X-Admin-Secret header automatically
apiClient.interceptors.request.use((config) => {
  const adminSecret = localStorage.getItem("admin_secret") || "admin123";
  if (adminSecret) {
    config.headers["X-Admin-Secret"] = adminSecret;
  }
  return config;
});
