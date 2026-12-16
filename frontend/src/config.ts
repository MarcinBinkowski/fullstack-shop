const DEV_API_URL = "http://localhost:8000";

export function resolveApiUrl(raw: string | undefined, isDev: boolean): string {
  const value = raw?.trim();

  if (!value) {
    if (isDev) return DEV_API_URL;
    throw new Error(
      "VITE_API_URL is not set. Production builds need the API base URL, for example https://api.example.com.",
    );
  }

  if (!isDev && !value.startsWith("https://")) {
    throw new Error(
      `VITE_API_URL must start with https:// in production builds, got "${value}".`,
    );
  }

  return value.replace(/\/+$/, "");
}

export const API_URL = resolveApiUrl(
  import.meta.env.VITE_API_URL,
  import.meta.env.DEV,
);
