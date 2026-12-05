import axios from "axios";

const client = axios.create({ baseURL: "/api", timeout: 15000 });

export const TOKEN_KEY = "fy_access";
export const REFRESH_KEY = "fy_refresh";

client.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

client.interceptors.response.use(
  (resp) => resp,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(REFRESH_KEY);
      if (!location.pathname.startsWith("/login")) {
        location.href = `/login?next=${encodeURIComponent(location.pathname)}`;
      }
    }
    return Promise.reject(error);
  }
);

export function errMsg(error, fallback = "操作失败，请稍后重试") {
  const data = error?.response?.data;
  if (!data) return fallback;
  if (typeof data === "string") return fallback;
  if (data.detail) return data.detail;
  const first = Object.values(data)[0];
  if (Array.isArray(first)) return first[0];
  if (typeof first === "string") return first;
  return fallback;
}

export default client;