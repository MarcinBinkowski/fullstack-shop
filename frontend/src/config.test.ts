import { describe, expect, it } from "vitest";
import { resolveApiUrl } from "./config";

describe("resolveApiUrl", () => {
  it("falls back to the dev default only in development", () => {
    expect(resolveApiUrl(undefined, true)).toBe("http://localhost:8000");
    expect(() => resolveApiUrl(undefined, false)).toThrow(/VITE_API_URL/);
    expect(() => resolveApiUrl("  ", false)).toThrow(/VITE_API_URL/);
  });

  it("requires https in production", () => {
    expect(() => resolveApiUrl("http://api.example.com", false)).toThrow(
      /https/,
    );
    expect(resolveApiUrl("https://api.example.com", false)).toBe(
      "https://api.example.com",
    );
  });

  it("trims trailing slashes and whitespace", () => {
    expect(resolveApiUrl(" https://api.example.com// ", false)).toBe(
      "https://api.example.com",
    );
  });
});
