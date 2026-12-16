import { describe, expect, it } from "vitest";
import { safeRedirect } from "./safe-redirect";

describe("safeRedirect", () => {
  it("accepts internal paths", () => {
    expect(safeRedirect("/dashboard")).toBe("/dashboard");
    expect(safeRedirect("/orders?page=2#top")).toBe("/orders?page=2#top");
    expect(safeRedirect("/")).toBe("/");
  });

  it("rejects external and protocol-relative targets", () => {
    expect(safeRedirect("//evil.example")).toBeUndefined();
    expect(safeRedirect("/\\evil.example")).toBeUndefined();
    expect(safeRedirect("https://evil.example")).toBeUndefined();
    expect(safeRedirect("javascript:alert(1)")).toBeUndefined();
    expect(safeRedirect("dashboard")).toBeUndefined();
  });

  it("rejects control characters that browsers strip", () => {
    expect(safeRedirect("/\t/evil.example")).toBeUndefined();
    expect(safeRedirect("/\n/evil.example")).toBeUndefined();
  });

  it("rejects non-strings", () => {
    expect(safeRedirect(undefined)).toBeUndefined();
    expect(safeRedirect(42)).toBeUndefined();
    expect(safeRedirect(["/a"])).toBeUndefined();
  });
});
