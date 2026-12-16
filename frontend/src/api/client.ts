import axios, { type AxiosError, type AxiosRequestConfig } from "axios";
import { toast } from "sonner";
import { API_URL } from "@/config";
import { queryClient } from "@/lib/query-client";
import { useAuthStore } from "@/stores/authStore";
import { describeApiError } from "./errors";

const AUTH_PATH_PREFIX = "/_allauth/";

export const apiClient = axios.create({
  baseURL: API_URL,
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
});

function readCsrfToken(): string | null {
  for (const cookie of document.cookie.split(";")) {
    const separator = cookie.indexOf("=");
    if (cookie.slice(0, separator).trim() === "csrftoken") {
      return decodeURIComponent(cookie.slice(separator + 1).trim());
    }
  }
  return null;
}

apiClient.interceptors.request.use((config) => {
  const token = readCsrfToken();
  if (token) config.headers.set("X-CSRFToken", token);
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (!axios.isAxiosError(error) || axios.isCancel(error)) {
      return Promise.reject(error);
    }

    if (error.response?.status === 401) {
      handleUnauthorized(error);
    } else {
      const message = describeApiError(error);
      toast.error(message, { id: message });
    }
    return Promise.reject(error);
  },
);

function handleUnauthorized(error: AxiosError): void {
  const isAuthRequest = error.config?.url?.startsWith(AUTH_PATH_PREFIX) ?? false;
  if (isAuthRequest) return;

  const { status, clearSession } = useAuthStore.getState();
  if (status === "anonymous") return;
  clearSession();
  queryClient.clear();
}

export function request<T>(config: AxiosRequestConfig): Promise<T> {
  return apiClient<T>(config).then(({ data }) => data);
}

export type ErrorType<E> = AxiosError<E>;
export type BodyType<BodyData> = BodyData;
