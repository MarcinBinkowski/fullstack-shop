import { afterAll, describe, expect, it } from "vitest";
import {
  dateInputToIso,
  datetimeLocalToIso,
  isoToDateInput,
  isoToDatetimeLocal,
} from "./dates";

const ZONES = [
  "UTC",
  "America/New_York",
  "America/Los_Angeles",
  "Asia/Kolkata",
  "Pacific/Auckland",
  "Pacific/Kiritimati",
];
const originalZone = process.env.TZ;

afterAll(() => {
  if (originalZone === undefined) delete process.env.TZ;
  else process.env.TZ = originalZone;
});

describe.each(ZONES)("in time zone %s", (zone) => {
  it("keeps a datetime-local value through an ISO round trip", () => {
    process.env.TZ = zone;
    for (const value of [
      "2025-01-15T10:30",
      "2025-06-30T23:59",
      "2025-12-31T00:00",
      "2025-03-09T12:00",
    ]) {
      const iso = datetimeLocalToIso(value);
      expect(iso).not.toBeNull();
      expect(isoToDatetimeLocal(iso)).toBe(value);
    }
  });

  it("keeps a date input value through an ISO round trip", () => {
    process.env.TZ = zone;
    for (const value of ["2025-01-01", "2025-06-30", "2025-12-31"]) {
      expect(isoToDateInput(dateInputToIso(value))).toBe(value);
    }
  });

  it("does not shift a date-only string", () => {
    process.env.TZ = zone;
    expect(isoToDateInput("2025-03-01")).toBe("2025-03-01");
  });
});

describe("datetime-local conversion", () => {
  it("converts the local wall time to the matching UTC instant", () => {
    process.env.TZ = "America/New_York";
    expect(datetimeLocalToIso("2025-01-15T10:30")).toBe("2025-01-15T15:30:00.000Z");
    expect(isoToDatetimeLocal("2025-01-15T15:30:00Z")).toBe("2025-01-15T10:30");
  });

  it("returns empty values for empty or invalid input", () => {
    expect(isoToDatetimeLocal(null)).toBe("");
    expect(isoToDatetimeLocal("nope")).toBe("");
    expect(datetimeLocalToIso("")).toBeNull();
    expect(datetimeLocalToIso("garbage")).toBeNull();
    expect(dateInputToIso("")).toBeNull();
    expect(isoToDateInput(undefined)).toBe("");
  });
});
