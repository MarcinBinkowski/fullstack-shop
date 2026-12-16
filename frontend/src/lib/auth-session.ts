import axios from "axios";
import { deleteAllauthClientV1AuthSession, getAllauthClientV1AuthSession } from "@/api/generated/auth/authentication-current-session/authentication-current-session";
import type { AuthenticatedResponse } from "@/api/generated/auth/schemas";
import { profileProfilesMeRetrieve } from "@/api/generated/shop/profile/profile";
import { RoleEnum } from "@/api/generated/shop/schemas/roleEnum";
import { queryClient } from "@/lib/query-client";
import { useAuthStore } from "@/stores/authStore";

export const ADMIN_ROLE = RoleEnum.NUMBER_1;

const LEGACY_STORAGE_KEY = "auth-session";

export async function endServerSession(): Promise<void> {
  try {
    await deleteAllauthClientV1AuthSession("browser");
  } catch (error) {
    // The server answers 401 once the session is gone.
    if (!axios.isAxiosError(error) || error.response?.status !== 401) throw error;
  }
}

export function clearLocalSession(options?: { accessDenied?: boolean }): void {
  queryClient.clear();
  useAuthStore.getState().clearSession(options);
}

async function signOut(options?: { accessDenied?: boolean }): Promise<void> {
  try {
    await endServerSession();
  } finally {
    clearLocalSession(options);
  }
}

export async function admitStaff(session: AuthenticatedResponse): Promise<void> {
  if (!session.meta.is_authenticated) {
    useAuthStore.getState().clearSession();
    return;
  }

  const profile = await profileProfilesMeRetrieve();
  if (profile.role !== ADMIN_ROLE) {
    await signOut({ accessDenied: true });
    return;
  }
  useAuthStore.getState().setAdmin(session.data.user, profile);
}

export async function restoreSession(): Promise<void> {
  localStorage.removeItem(LEGACY_STORAGE_KEY);
  try {
    await admitStaff(await getAllauthClientV1AuthSession("browser"));
  } catch {
    useAuthStore.getState().clearSession();
  }
}
