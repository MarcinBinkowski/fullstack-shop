/** The API sends amounts as decimal strings. Sums are done in whole cents. */
export type Amount = string | number | null | undefined;

export function toCents(amount: Amount): number {
  return Math.round(Number(amount ?? 0) * 100);
}

export function fromCents(cents: number): string {
  return (cents / 100).toFixed(2);
}

export function formatMoney(amount: Amount): string {
  const cents = toCents(amount);
  return `${cents < 0 ? "-" : ""}$${fromCents(Math.abs(cents))}`;
}
