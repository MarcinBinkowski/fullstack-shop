const usd = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

export function formatMoney(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") return "N/A";
  const amount = Number(value);
  return Number.isFinite(amount) ? usd.format(amount) : "N/A";
}
