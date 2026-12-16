import * as SecureStore from "expo-secure-store";

import { queryClient } from "@/lib/queryClient";
import { useAuthStore, type SessionUser } from "@/stores/authStore";

const TOKEN_KEY = "session_token";
const USER_KEY = "user";

export async function restoreSession(): Promise<void> {
  let token: string | null = null;
  let user: SessionUser | null = null;
  try {
    token = await SecureStore.getItemAsync(TOKEN_KEY);
    const storedUser = await SecureStore.getItemAsync(USER_KEY);
    user = storedUser ? (JSON.parse(storedUser) as SessionUser) : null;
  } catch {
    token = null;
    user = null;
  }
  useAuthStore.setState({ token, user, isLoading: false });
}

export async function startSession(token: string, user: SessionUser): Promise<void> {
  queryClient.clear();
  await SecureStore.setItemAsync(TOKEN_KEY, token);
  await SecureStore.setItemAsync(USER_KEY, JSON.stringify(user));
  useAuthStore.setState({ token, user, isLoading: false });
}

/** Forget the customer and everything that was loaded for them. */
export async function endSession(): Promise<void> {
  useAuthStore.setState({ token: null, user: null, isLoading: false });
  await queryClient.cancelQueries();
  queryClient.clear();
  await SecureStore.deleteItemAsync(TOKEN_KEY);
  await SecureStore.deleteItemAsync(USER_KEY);
}
