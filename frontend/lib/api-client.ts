import axios from "axios";

export const TOKEN_STORAGE_KEY = "placement_access_token";

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 20000,
});

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = window.localStorage.getItem(TOKEN_STORAGE_KEY);
    if (token) {
      config.headers = config.headers ?? {};
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export function apiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((item) => item?.msg ?? "Invalid request").join(" ");
    }
    if (error.code === "ERR_NETWORK") {
      return "The API is not reachable. Start the FastAPI server on port 8000.";
    }
    return error.message;
  }
  if (error instanceof Error) return error.message;
  return "Unexpected error";
}

export function getWsBaseUrl(): string {
  return API_BASE_URL.replace(/^http:/i, "ws:").replace(/^https:/i, "wss:");
}
