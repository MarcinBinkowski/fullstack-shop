import { useCallback, useState } from "react";
import { isConflict } from "@/api/errors";

/**
 * A 409 means the record changed on the server while the form was open.
 * The API client shows the server's message; this reloads the record and
 * remounts the form (via `formKey`) so it starts from the fresh data.
 */
export function useReloadOnConflict(refetch: () => Promise<unknown>) {
  const [formKey, setFormKey] = useState(0);

  const reloadOnConflict = useCallback(
    async (error: unknown): Promise<void> => {
      if (!isConflict(error)) return;
      await refetch();
      setFormKey((key) => key + 1);
    },
    [refetch],
  );

  return { formKey, reloadOnConflict };
}
