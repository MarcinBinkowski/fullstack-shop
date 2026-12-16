"use client";

import {
  type MRT_ColumnDef,
  type MRT_RowData,
  MaterialReactTable,
} from "material-react-table";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";
import { useServerSideTable } from "@/hooks/useServerSideTable";
import { countOf, itemsOf, type ListQuery } from "@/types/api";
import { restrictColumnFilters } from "@/components/common/listPageHelpers/restrictColumnFilters";
import { loadErrorBanner } from "./loadErrorBanner";

interface CrudListPageProps<T extends MRT_RowData, Q extends object> {
  title: string;
  columns: MRT_ColumnDef<T>[];
  useData: (params: Q) => ListQuery<T>;
  onAdd?: () => void;
  onEdit: (row: T) => void;
  /** Answers false when the user decided not to delete. */
  onDelete?: (row: T) => Promise<boolean>;
  enablePagination?: boolean;
}

export function CrudListPage<T extends MRT_RowData, Q extends object>({
  title,
  columns,
  useData,
  onAdd,
  onEdit,
  onDelete,
  enablePagination = true,
}: CrudListPageProps<T, Q>) {
  const {
    tableState,
    apiParams,
    onPaginationChange,
    onSortingChange,
    onColumnFiltersChange,
    onGlobalFilterChange,
    leaveEmptyPage,
  } = useServerSideTable<Q>({ enablePagination });

  const { data: rawData, isLoading, isError, refetch } = useData(apiParams);

  const data = itemsOf(rawData);
  const rowCount = enablePagination ? countOf(rawData) : data.length;

  const loadFailed = isError && rawData === undefined;

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">{title}</h1>
        {onAdd && (
          <Button onClick={onAdd}>
            <Plus className="mr-2 h-4 w-4" />
            Add
          </Button>
        )}
      </div>
      <MaterialReactTable<T>
        columns={restrictColumnFilters(columns)}
        data={data}
        state={{
          ...tableState,
          isLoading,
          showProgressBars: isLoading,
          showAlertBanner: loadFailed,
        }}
        muiToolbarAlertBannerProps={loadErrorBanner(loadFailed)}
        manualPagination={enablePagination}
        manualSorting={true}
        manualFiltering={true}
        enablePagination={enablePagination}
        enableSorting={true}
        enableColumnFilters={true}
        enableGlobalFilter={true}
        rowCount={rowCount}
        onPaginationChange={onPaginationChange}
        onSortingChange={onSortingChange}
        onColumnFiltersChange={onColumnFiltersChange}
        onGlobalFilterChange={onGlobalFilterChange}
        enableRowActions
        initialState={{ columnPinning: { right: ["mrt-row-actions"] } }}
        enableColumnPinning
        positionActionsColumn="last"
        renderRowActions={({ row }) => (
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={() => onEdit(row.original)}
            >
              Edit
            </Button>
            {onDelete && (
              <Button
                size="sm"
                variant="destructive"
                onClick={async () => {
                  try {
                    const deleted = await onDelete(row.original);
                    if (deleted && !leaveEmptyPage(data.length - 1)) {
                      await refetch();
                    }
                  } catch {
                    // The API client already showed the failure.
                  }
                }}
              >
                Delete
              </Button>
            )}
          </div>
        )}
      />
    </div>
  );
}
