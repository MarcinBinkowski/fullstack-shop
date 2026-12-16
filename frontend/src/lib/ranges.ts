function toNumber(value: unknown): number | undefined {
  if (value === undefined || value === null || value === "") return undefined;
  const number = Number(value);
  return Number.isFinite(number) ? number : undefined;
}

/** Reads a `[min, max]` table filter. An empty side means no limit. */
export function toRange(value: unknown): { min?: number; max?: number } {
  if (!Array.isArray(value)) return {};
  return { min: toNumber(value[0]), max: toNumber(value[1]) };
}
