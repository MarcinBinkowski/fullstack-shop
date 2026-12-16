import { usePostAllauthClientV1AuthLogin } from "@/api/generated/auth/authentication-account/authentication-account";
import { useDeleteAllauthClientV1AuthSession } from "@/api/generated/auth/authentication-current-session/authentication-current-session";
import { readApiError } from "@/lib/apiError";
import { endSession, startSession } from "@/lib/session";
import { useAuthStore } from "@/stores/authStore";

const CLIENT = "app";

interface Credentials {
  email: string;
  password: string;
}

export interface UseAuthResult {
  isLoading: boolean;
  isAuthenticated: boolean;
  userEmail: string | null;
  login: (credentials: Credentials) => void;
  logout: () => void;
  isLoggingIn: boolean;
  isLoggingOut: boolean;
  loginError: string | null;
}

function describeLoginError(error: unknown): string {
  return readApiError(error, "").status === undefined
    ? "The shop cannot be reached. Please check your connection."
    : "Login failed. Please check your email and password, or try again later.";
}

export function useAuth(): UseAuthResult {
  const { isLoading, token, user } = useAuthStore();

  const loginMutation = usePostAllauthClientV1AuthLogin({
    mutation: {
      onSuccess: async ({ data, meta }) => {
        if (meta.session_token) {
          await startSession(meta.session_token, {
            id: data.user.id ?? null,
            email: data.user.email ?? null,
          });
        }
      },
    },
  });

  // The server answers 401 when the session is gone, which is also a finished logout.
  const logoutMutation = useDeleteAllauthClientV1AuthSession({
    mutation: { onSettled: endSession },
  });

  return {
    isLoading,
    isAuthenticated: token !== null,
    userEmail: user?.email ?? null,
    login: (credentials) =>
      loginMutation.mutate({ client: CLIENT, data: credentials }),
    logout: () => logoutMutation.mutate({ client: CLIENT }),
    isLoggingIn: loginMutation.isPending,
    isLoggingOut: logoutMutation.isPending,
    loginError: loginMutation.error ? describeLoginError(loginMutation.error) : null,
  };
}
