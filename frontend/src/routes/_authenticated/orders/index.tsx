import { useMemo } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import type { MRT_ColumnDef } from "material-react-table";
import { useCheckoutOrdersList } from "@/api/generated/shop/checkout/checkout";
import type { Order } from "@/api/generated/shop/schemas";
import { OrderStatusEnum } from "@/api/generated/shop/schemas/orderStatusEnum";
import { GenericReadOnlyListPage } from "@/components/common/listPages";
import {
  createDateColumn,
  createStatusColumn,
  createPriceColumn,
} from "@/components/common/listPageHelpers/columnHelpers";

function OrdersPage() {
  const navigate = useNavigate();

  const columns = useMemo<MRT_ColumnDef<Order>[]>(
    () => [
      { accessorKey: "id", header: "ID" },
      { accessorKey: "order_number", header: "Order Number" },
      {
        ...createStatusColumn("status", "Status"),
        enableColumnFilter: true,
        filterVariant: "select",
        filterSelectOptions: Object.values(OrderStatusEnum),
      },
      { accessorKey: "buyer_name", header: "Buyer", enableSorting: false },
      { accessorKey: "buyer_email", header: "Email" },
      createPriceColumn("subtotal", "Subtotal"),
      createPriceColumn("total", "Total"),
      createDateColumn("placed_at", "Placed"),
    ],
    [],
  );

  return (
    <GenericReadOnlyListPage
      title="Orders"
      columns={columns}
      useData={useCheckoutOrdersList}
      customRowActions={(row) => [
        {
          label: "View",
          onClick: () => navigate({ to: "/orders/$orderId", params: { orderId: String(row.id) } }),
          variant: "outline",
        },
      ]}
    />
  );
}

export const Route = createFileRoute("/_authenticated/orders/")({
  component: OrdersPage,
});
