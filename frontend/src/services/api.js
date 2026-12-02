import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "/api";

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 25000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("fm_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      const hasToken = Boolean(localStorage.getItem("fm_token"));
      if (hasToken && !window.location.pathname.includes("/login")) {
        localStorage.removeItem("fm_token");
      }
    }
    return Promise.reject(error);
  }
);

export function getApiErrorMessage(err, fallback = "Something went wrong. Please try again.") {
  return (
    err?.response?.data?.detail ||
    err?.response?.data?.message ||
    err?.message ||
    fallback
  );
}
