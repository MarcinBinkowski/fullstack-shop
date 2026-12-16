"use client";

import {
  MaterialReactTable,
  type MRT_ColumnDef,
  type MRT_RowData,
  type MRT_TableOptions,
} from "material-react-table";
import { RowActions } from "@/components/common/listPageHelpers/RowActions";
import { restrictColumnFilters } from "@/components/common/listPageHelpers/restrictColumnFilters";
import { useServerSideTable } from "@/hooks/useServerSideTable";
import { countOf, itemsOf, type ListQuery } from "@/types/api";
import { loadErrorBanner } from "./loadErrorBanner";

export interface GenericReadOnlyListPageProps<
  T extends MRT_RowData,
  Q extends object,
> {
  title: string;
  description?: string;
  columns: MRT_ColumnDef<T>[];

  useData: (params: Q) => ListQuery<T>;

  enablePagination?: boolean;

  customRowActions?: (row: T) => Array<{
    label: string;
    onClick: (row: T) => void;
    variant?: "default" | "destructive" | "outline";
  }>;

  enableSorting?: boolean;
  enableColumnFilters?: boolean;
  enableGlobalFilter?: boolean;
}

export function GenericReadOnlyListPage<T extends MRT_RowData, Q extends object>({
  title,
  description,
  columns,
  useData,
  enablePagination = true,
  customRowActions,
  enableSorting = true,
  enableColumnFilters = true,
  enableGlobalFilter = true,
}: GenericReadOnlyListPageProps<T, Q>) {
  const {
    tableState,
    apiParams,
    onPaginationChange,
    onSortingChange,
    onColumnFiltersChange,
    onGlobalFilterChange,
  } = useServerSideTable<Q>({
    enablePagination,
  });

  const { data, isLoading, isError } = useData(apiParams);

  const items = itemsOf(data);
  const rowCount = enablePagination ? countOf(data) : items.length;

  const loadFailed = isError && data === undefined;

  const baseTableProps: Partial<MRT_TableOptions<T>> = {
    columns: restrictColumnFilters(columns),
    data: items,
    state: {
      ...tableState,
      isLoading,
      showProgressBars: isLoading,
      showAlertBanner: loadFailed,
    },
    muiToolbarAlertBannerProps: loadErrorBanner(loadFailed),
    manualFiltering: true,
    manualSorting: true,
    enableSorting,
    enableColumnFilters,
    enableGlobalFilter,
    enableRowActions: !!customRowActions,
    renderRowActions: ({ row }) => {
      if (!customRowActions) return null;
      const actions = customRowActions(row.original);
      return <RowActions row={row} actions={actions} />;
    },
    positionActionsColumn: "last",
    enableColumnPinning: true,
    initialState: { columnPinning: { right: ["mrt-row-actions"] } },
    muiTableProps: { sx: { tableLayout: "fixed" } },
    onSortingChange,
    onColumnFiltersChange,
    onGlobalFilterChange,
  };

  const paginationProps: Partial<MRT_TableOptions<T>> = enablePagination
    ? {
        manualPagination: true,
        enablePagination: true,
        onPaginationChange,
        rowCount,
      }
    : { enablePagination: false };

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">{title}</h1>
          {description && (
            <p className="text-muted-foreground">{description}</p>
          )}
        </div>
      </div>

      <MaterialReactTable<T>
        {...(baseTableProps as MRT_TableOptions<T>)}
        {...(paginationProps as MRT_TableOptions<T>)}
      />
    </div>
  );
}
