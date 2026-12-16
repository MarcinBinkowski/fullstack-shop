/**
 * Keep only the fields the user edited, so saving a form that was open for a while
 * does not undo what a colleague changed in the meantime.
 */
export function changedFields<T extends object>(
  data: T,
  dirtyFields: Partial<Record<keyof T, unknown>>,
): Partial<T> {
  return Object.fromEntries(
    Object.entries(data).filter(([name]) => dirtyFields[name as keyof T]),
  ) as Partial<T>;
}
