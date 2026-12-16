import { z } from "zod";

export function isFieldRequired<T extends z.ZodObject>(
  schema: T,
  fieldName: keyof z.infer<T>,
): boolean {
  const field = schema.shape[fieldName as string];

  if (!field) return false;

  return !(
    field instanceof z.ZodOptional ||
    field instanceof z.ZodNullable ||
    field instanceof z.ZodNull
  );
}
