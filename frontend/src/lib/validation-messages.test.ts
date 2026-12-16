import { beforeAll, describe, expect, it } from "vitest";
import {
  CatalogProductsCreateBody,
  CatalogSuppliersCreateBody,
} from "@/api/generated/shop/catalog/catalog.zod";
import { GeographicCountriesCreateBody } from "@/api/generated/shop/geographic/geographic.zod";
import { installValidationMessages } from "./validation-messages";

beforeAll(installValidationMessages);

const product = {
  name: "Ball",
  slug: "ball",
  description: "Round",
  price: "5.00",
  original_price: "6.00",
  sku: "B-1",
  category_id: 1,
};

function messageFor(change: Record<string, unknown>): string | undefined {
  const result = CatalogProductsCreateBody.safeParse({ ...product, ...change });
  return result.error?.issues[0]?.message;
}

describe("form validation messages", () => {
  it("accepts a valid product", () => {
    expect(messageFor({})).toBeUndefined();
  });

  it("explains what is wrong in plain words", () => {
    expect(messageFor({ name: "" })).toBe("This field is required.");
    expect(messageFor({ category_id: undefined })).toBe("This field is required.");
    expect(messageFor({ stock_quantity: Number.NaN })).toBe("Enter a number.");
    expect(messageFor({ stock_quantity: -1 })).toBe("Enter 0 or more.");
    expect(messageFor({ price: "5.001" })).toMatch(/2 decimal places/);
    expect(messageFor({ sku: "x".repeat(500) })).toMatch(/^Use at most \d+ characters\.$/);
  });

  it("explains the formats that the server asks for", () => {
    const supplier = (change: Record<string, string>) =>
      CatalogSuppliersCreateBody.safeParse({ name: "Supplier", ...change }).error
        ?.issues[0]?.message;
    expect(supplier({ phone: "" })).toBeUndefined();
    expect(supplier({ phone: "1234" })).toMatch(/^Enter a phone number/);
    expect(supplier({ contact_email: "abc" })).toBe("Enter a valid email address.");
    expect(messageFor({ slug: "a b" })).toMatch(/^Use only letters/);
    const country = GeographicCountriesCreateBody.safeParse({ code: "p1", name: "Poland" });
    expect(country.error?.issues[0]?.message).toMatch(/two capital letters/);
  });
});
