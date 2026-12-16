/** Turns a stored value such as `refund_failed` into "Refund failed". */
export function formatLabel(value: string): string {
  const text = value.replace(/_/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}
