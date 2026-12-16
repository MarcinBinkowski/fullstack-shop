import { useRouter } from "@tanstack/react-router";
import { toast } from "sonner";
import {
  postAllauthClientV1AuthLogin,
} from "@/api/generated/auth/authentication-account/authentication-account";
import type { LoginBody } from "@/api/generated/auth/schemas";
import { useMutation } from "@tanstack/react-query";
import { admitStaff, clearLocalSession, endServerSession } from "@/lib/auth-session";
import { useAuthStore } from "@/stores/authStore";

export const useAuth = () => {
  const router = useRouter();
  const status = useAuthStore((state) => state.status);
  const user = useAuthStore((state) => state.user);
  const accessDenied = useAuthStore((state) => state.accessDenied);

  const loginMutation = useMutation({
    mutationFn: async (credentials: LoginBody): Promise<void> => {
      useAuthStore.getState().dismissAccessDenied();
      await admitStaff(await postAllauthClientV1AuthLogin("browser", credentials));
    },
  });

  const logout = async (): Promise<void> => {
    try {
      await endServerSession();
    } catch {
      // Still signed in. The API client already showed why.
      return;
    }
    await router.navigate({ to: "/login" });
    clearLocalSession();
    toast.success("Logged out successfully");
  };

  return {
    status,
    user,
    accessDenied,
    isLoggingIn: loginMutation.isPending,
    login: loginMutation.mutate,
    logout,
  };
};
