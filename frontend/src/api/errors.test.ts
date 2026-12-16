import { AxiosError, AxiosHeaders, type AxiosResponse } from "axios";
import { describe, expect, it } from "vitest";
import { describeApiError, isConflict } from "./errors";

function failure(status: number, data: unknown): AxiosError {
  const config = { headers: new AxiosHeaders() };
  const response = {
    status,
    data,
    statusText: "",
    headers: {},
    config,
  } as AxiosResponse;
  return new AxiosError("failed", "ERR_BAD_REQUEST", config, null, response);
}

describe("describeApiError", () => {
  it("shows the server text when it is a string", () => {
    expect(describeApiError(failure(409, { detail: "Stock changed." }))).toBe(
      "Stock changed.",
    );
    expect(describeApiError(failure(422, { error: "Not allowed." }))).toBe(
      "Not allowed.",
    );
  });

  it("names the field that the server refused", () => {
    expect(describeApiError(failure(400, { sale_end: ["Too early."] }))).toBe(
      "Sale end: Too early.",
    );
    expect(describeApiError(failure(400, { category_id: ["Inactive."] }))).toBe(
      "Category: Inactive.",
    );
    expect(
      describeApiError(failure(400, { detail: { name: ["Required."] } })),
    ).toBe("Name: Required.");
    expect(describeApiError(failure(400, { sku: ["Already used."] }))).toBe(
      "SKU: Already used.",
    );
  });

  it("shows errors that belong to no field without a prefix", () => {
    expect(describeApiError(failure(400, ["This order was cancelled."]))).toBe(
      "This order was cancelled.",
    );
    expect(
      describeApiError(failure(400, { non_field_errors: ["Already exists."] })),
    ).toBe("Already exists.");
  });

  it("falls back to a general message", () => {
    expect(describeApiError(failure(400, {}))).toMatch(/check the form/);
  });

  it("maps other statuses to fixed messages", () => {
    expect(describeApiError(failure(403, { detail: "x" }))).toMatch(
      /permission/,
    );
    expect(describeApiError(failure(404, {}))).toMatch(/Not found/);
    expect(describeApiError(failure(429, {}))).toMatch(/Too many/);
    expect(describeApiError(failure(500, { detail: "Traceback" }))).not.toMatch(
      /Traceback/,
    );
  });

  it("handles network failures", () => {
    expect(describeApiError(new AxiosError("Network Error"))).toMatch(/server/);
  });
});

describe("isConflict", () => {
  it("detects 409 only", () => {
    expect(isConflict(failure(409, {}))).toBe(true);
    expect(isConflict(failure(400, {}))).toBe(false);
  });
});
