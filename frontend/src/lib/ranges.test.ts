import { describe, expect, it } from "vitest";
import { toRange } from "./ranges";

describe("toRange", () => {
  it("reads both limits", () => {
    expect(toRange(["5", "10.5"])).toEqual({ min: 5, max: 10.5 });
    expect(toRange(["0", "0"])).toEqual({ min: 0, max: 0 });
  });

  it("treats an empty side as no limit", () => {
    expect(toRange(["50", ""])).toEqual({ min: 50, max: undefined });
    expect(toRange([undefined, "20"])).toEqual({ min: undefined, max: 20 });
  });

  it("ignores text that is not a number", () => {
    expect(toRange(["abc", null])).toEqual({ min: undefined, max: undefined });
    expect(toRange(undefined)).toEqual({});
  });
});
