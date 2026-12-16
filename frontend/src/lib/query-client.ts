import { QueryClient } from "@tanstack/react-query";
import axios from "axios";

const MAX_RETRIES = 2;

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 0,
      gcTime: 0,
      retry: (failureCount, error) => {
        const status = axios.isAxiosError(error) ? error.response?.status : null;
        if (status !== null && status !== undefined && status < 500) return false;
        return failureCount < MAX_RETRIES;
      },
    },
  },
});
