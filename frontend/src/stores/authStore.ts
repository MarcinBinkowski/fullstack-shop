import { create } from "zustand";
import type { User } from "@/api/generated/auth/schemas";
import type { Profile } from "@/api/generated/shop/schemas/profile";

export type AuthStatus = "loading" | "anonymous" | "admin";

interface AuthState {
  status: AuthStatus;
  user: User | null;
  profile: Profile | null;
  accessDenied: boolean;
  setAdmin: (user: User, profile: Profile) => void;
  clearSession: (options?: { accessDenied?: boolean }) => void;
  dismissAccessDenied: () => void;
}

export const useAuthStore = create<AuthState>()((set) => ({
  status: "loading",
  user: null,
  profile: null,
  accessDenied: false,
  setAdmin: (user, profile) =>
    set({ status: "admin", user, profile, accessDenied: false }),
  clearSession: (options) =>
    set({
      status: "anonymous",
      user: null,
      profile: null,
      accessDenied: options?.accessDenied ?? false,
    }),
  dismissAccessDenied: () => set({ accessDenied: false }),
}));
