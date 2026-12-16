const CONTROL_CHARACTERS = /[\u0000-\u001f\u007f]/;

export function safeRedirect(value: unknown): string | undefined {
  if (typeof value !== "string") return undefined;
  if (!value.startsWith("/")) return undefined;
  if (value.startsWith("//") || value.startsWith("/\\")) return undefined;
  if (CONTROL_CHARACTERS.test(value)) return undefined;
  return value;
}
