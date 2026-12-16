import type { MRT_ColumnDef, MRT_RowData } from "material-react-table";

/**
 * The backend only filters on a fixed set of query parameters, so a column
 * filter is kept only when the page asked for it with `enableColumnFilter: true`
 * (or when it is the `id` column).
 */
export function restrictColumnFilters<T extends MRT_RowData>(
  columns: MRT_ColumnDef<T>[],
): MRT_ColumnDef<T>[] {
  return columns.map((column) => {
    if (column.accessorKey === "id") {
      return { ...column, enableColumnFilter: true, filterVariant: "text" };
    }
    return { ...column, enableColumnFilter: column.enableColumnFilter === true };
  });
}
