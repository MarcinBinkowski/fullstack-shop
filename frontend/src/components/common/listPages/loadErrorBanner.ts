/** Table props that show a failed load above the rows, so filters stay usable. */
export function loadErrorBanner(isError: boolean) {
  return isError
    ? {
        color: "error" as const,
        children: "Failed to load data. Change the filters or reload the page.",
      }
    : undefined;
}
