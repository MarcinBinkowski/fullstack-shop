import axios, {
  type AxiosError,
  type AxiosInstance,
  type AxiosRequestConfig,
} from "axios";

import { API_URL } from "@/config";
import { endSession } from "@/lib/session";
import { useAuthStore } from "@/stores/authStore";

const TOKEN_HEADER = "X-Session-Token";
const REQUEST_TIMEOUT_MS = 30_000;

/** Send a request as the signed-in customer, and sign out when the session ended. */
function createClient(): AxiosInstance {
  const client = axios.create({ baseURL: API_URL, timeout: REQUEST_TIMEOUT_MS });

  client.interceptors.request.use((config) => {
    const { token } = useAuthStore.getState();
    if (token) {
      config.headers.set(TOKEN_HEADER, token);
    }
    return config;
  });

  client.interceptors.response.use(undefined, async (error: AxiosError) => {
    const status = error.response?.status;
    const usedToken = error.config?.headers.get(TOKEN_HEADER);
    // A late answer to a request of an earlier session must not end the current one.
    const isCurrent = !!usedToken && usedToken === useAuthStore.getState().token;
    if ((status === 401 || status === 410) && isCurrent) {
      await endSession();
    }
    return Promise.reject(error);
  });
  return client;
}

const client = createClient();

export async function send<T>(config: AxiosRequestConfig): Promise<T> {
  const { data } = await client.request<T>(config);
  return data;
}
