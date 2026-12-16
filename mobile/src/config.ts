const DEVELOPMENT_API_URL = "http://localhost:8000";

function readApiUrl(): string {
  const url = process.env.EXPO_PUBLIC_API_URL ?? (__DEV__ ? DEVELOPMENT_API_URL : "");
  if (!__DEV__ && !url.startsWith("https://")) {
    throw new Error("Release builds need EXPO_PUBLIC_API_URL with an https:// address.");
  }
  return url.replace(/\/+$/, "");
}

export const API_URL = readApiUrl();
export const STRIPE_PUBLISHABLE_KEY =
  process.env.EXPO_PUBLIC_STRIPE_PUBLISHABLE_KEY ?? "";
export const URL_SCHEME = "reactnativeshop";
