import { describe, expect, it } from "vitest";
import { changedFields } from "./changed-fields";

describe("changedFields", () => {
  it("leaves out fields the user did not edit", () => {
    const data = { shipped_at: null, shipping_address: "New Street" };
    expect(changedFields(data, { shipping_address: true })).toEqual({
      shipping_address: "New Street",
    });
  });

  it("keeps a field that was cleared on purpose", () => {
    const data: { shipped_at: string | null } = { shipped_at: null };
    expect(changedFields(data, { shipped_at: true })).toEqual({ shipped_at: null });
  });
});
