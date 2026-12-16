import { useMemo } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import {
  type MRT_ColumnDef,
  type MRT_SortingState,
  MaterialReactTable,
} from "material-react-table";
import type { ProductList } from "@/api/generated/shop/schemas";
import {
  useCatalogProductsList,
  useCatalogProductsDestroy,
} from "@/api/generated/shop/catalog/catalog";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";
import { useServerSideTable } from "@/hooks/useServerSideTable";
import { countOf, itemsOf } from "@/types/api";
import { toRange } from "@/lib/ranges";
import { loadErrorBanner } from "@/components/common/listPages/loadErrorBanner";
import {
  createDateColumn,
  createBooleanColumn,
  createPriceColumn,
  createTruncatedTextColumn,
  createPercentageColumn,
  createImageColumn,
  createRelationColumn,
} from "@/components/common/listPageHelpers/columnHelpers";
import { toast } from "sonner";

const SORT_KEYS: Record<string, string> = {
  current_price: "effective_price",
  category: "category__name",
  manufacturer: "manufacturer__name",
};

const buildSortParam = (sorting: MRT_SortingState): string | undefined =>
  sorting.length
    ? sorting
        .map((s) => `${s.desc ? "-" : ""}${SORT_KEYS[s.id] ?? s.id}`)
        .join(",")
    : undefined;


function ProductsPage() {
  const navigate = useNavigate();
  const deleteMutation = useCatalogProductsDestroy({
    mutation: {
      onSuccess: (result: unknown) => {
        if (typeof result === "object" && result !== null && "message" in result) {
          toast.info("Product has been hidden from the catalog because it has orders.");
        } else {
          toast.success("Product has been deleted successfully.");
          if (leaveEmptyPage(data.length - 1)) return;
        }
        void refetch();
      },
    },
  });

  const {
    tableState,
    apiParams,
    onPaginationChange,
    onSortingChange,
    onColumnFiltersChange,
    onGlobalFilterChange,
    leaveEmptyPage,
  } = useServerSideTable({
    enablePagination: true,
    buildSortParam,
    customParamBuilder: (params) => {
      const out: Record<string, unknown> = { ...params };

      const LIKE_MAP: Record<string, string> = {
        category: "category__name__icontains",
        manufacturer: "manufacturer__name__icontains",
        name: "name__icontains",
        sku: "sku__icontains",
        short_description: "short_description__icontains",
      };
      for (const [src, dst] of Object.entries(LIKE_MAP)) {
        if (out[src] != null && out[src] !== "") {
          out[dst] = out[src];
          delete out[src];
        }
      }

      (["original_price", "current_price"] as const).forEach((key) => {
        if (out[key] !== undefined) {
          const { min, max } = toRange(out[key]);
          if (min !== undefined) out[`${key}__gte`] = min;
          if (max !== undefined) out[`${key}__lte`] = max;
          delete out[key];
        }
      });

      return out;
    },
  });

  const { data: rawData, isLoading, isError, refetch } = useCatalogProductsList(apiParams);

  const data = itemsOf(rawData);
  const rowCount = countOf(rawData);
  const loadFailed = isError && rawData === undefined;

  const columns = useMemo<MRT_ColumnDef<ProductList>[]>(() => [
    { accessorKey: "id", header: "ID", enableColumnFilter: true, filterVariant: "text" },
    { accessorKey: "name", header: "Name", enableColumnFilter: true, filterVariant: "text" },
    { ...createImageColumn("primary_image", "Image", { alt: "Product" }), enableColumnFilter: false, enableSorting: false },
    { accessorKey: "sku", header: "SKU", enableColumnFilter: true, filterVariant: "text" },
    { ...createTruncatedTextColumn("short_description", "Short Description", { maxLength: 150 }), enableColumnFilter: true, enableSorting: false, filterVariant: "text" },
    { ...createPriceColumn("original_price", "Regular Price"), enableColumnFilter: true, filterVariant: "range", filterFn: "between", muiFilterTextFieldProps: { type: "number" } },
    { ...createPriceColumn("current_price", "Current Price"), enableColumnFilter: true, filterVariant: "range", filterFn: "between", muiFilterTextFieldProps: { type: "number" } },
    { ...createPercentageColumn("discount_percentage", "Discount %"), enableColumnFilter: false, enableSorting: false },
    { accessorKey: "stock_quantity", header: "Stock", enableColumnFilter: true, filterVariant: "text" },
    {
      ...createBooleanColumn("is_visible", "Visible"),
      enableColumnFilter: true,
      filterVariant: "select",
      filterSelectOptions: [
        { label: "All", value: "" },
        { label: "Yes", value: "true" },
        { label: "No", value: "false" },
      ],
    },
    {
      ...createRelationColumn("category", "Category", { nameField: "name", emptyText: "Uncategorized" }),
      enableColumnFilter: true,
      filterVariant: "text",
      filterFn: (row, _, filterValue) =>
        (row.original.category?.name || "Uncategorized")
          .toLowerCase()
          .includes(String(filterValue).toLowerCase()),
    },
    {
      ...createRelationColumn("manufacturer", "Manufacturer", { nameField: "name", emptyText: "No Manufacturer" }),
      enableColumnFilter: true,
      filterVariant: "text",
    },
    { ...createDateColumn("created_at", "Created"), enableColumnFilter: false },
  ], []);

  const handleDelete = (row: ProductList) => {
    if (confirm(`Delete product "${row.name}"?`)) {
      deleteMutation.mutate({ id: row.id });
    }
  };

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Products</h1>
        <Button onClick={() => navigate({ to: "/catalog/products/new" })}>
          <Plus className="mr-2 h-4 w-4" />
          Add
        </Button>
      </div>

      <MaterialReactTable
        columns={columns}
        data={data}
        state={{
          ...tableState,
          isLoading,
          showProgressBars: isLoading,
          showAlertBanner: loadFailed,
        }}
        muiToolbarAlertBannerProps={loadErrorBanner(loadFailed)}
        manualPagination
        manualSorting
        manualFiltering
        enablePagination
        enableSorting
        enableColumnFilters
        enableGlobalFilter
        globalFilterFn="contains"
        rowCount={rowCount}
        onPaginationChange={onPaginationChange}
        onSortingChange={onSortingChange}
        onColumnFiltersChange={onColumnFiltersChange}
        onGlobalFilterChange={onGlobalFilterChange}
        enableRowActions
        initialState={{ columnPinning: { right: ["mrt-row-actions"] } }}
        enableColumnPinning
        positionActionsColumn="last"
        getRowId={(row) => String(row.id)}
        renderRowActions={({ row }) => (
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={() => navigate({ to: `/catalog/products/${row.original.id}/edit` })}
            >
              Edit
            </Button>
            <Button
              size="sm"
              variant="destructive"
              onClick={() => handleDelete(row.original)}
            >
              Delete
            </Button>
          </div>
        )}
      />
    </div>
  );
}

export const Route = createFileRoute("/_authenticated/catalog/products/")({
  component: ProductsPage,
});