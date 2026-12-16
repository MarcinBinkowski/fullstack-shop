import { create } from "zustand";

export interface SessionUser {
  id: number | string | null;
  email: string | null;
}

interface AuthState {
  isLoading: boolean;
  token: string | null;
  user: SessionUser | null;
}

export const useAuthStore = create<AuthState>(() => ({
  isLoading: true,
  token: null,
  user: null,
}));
