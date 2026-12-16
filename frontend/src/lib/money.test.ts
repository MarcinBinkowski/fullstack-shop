import { describe, expect, it } from "vitest";
import { formatMoney } from "./money";

describe("formatMoney", () => {
  it("formats decimal strings and numbers as USD", () => {
    expect(formatMoney("15.00")).toBe("$15.00");
    expect(formatMoney(1234.5)).toBe("$1,234.50");
    expect(formatMoney("0.00")).toBe("$0.00");
  });

  it("returns N/A for missing or invalid values", () => {
    expect(formatMoney(null)).toBe("N/A");
    expect(formatMoney(undefined)).toBe("N/A");
    expect(formatMoney("")).toBe("N/A");
    expect(formatMoney("abc")).toBe("N/A");
  });
});
