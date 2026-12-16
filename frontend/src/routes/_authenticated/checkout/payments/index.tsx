import { createFileRoute } from "@tanstack/react-router";
import type { MRT_ColumnDef } from "material-react-table";
import { GenericReadOnlyListPage } from "@/components/common/listPages";
import { useCheckoutPaymentsList } from "@/api/generated/shop/checkout/checkout";
import type { Payment } from "@/api/generated/shop/schemas";
import { useMemo } from "react";
import {
  createDateColumn,
  createPriceColumn,
  createStatusColumn,
} from "@/components/common/listPageHelpers/columnHelpers";

function PaymentsPage() {
  const columns = useMemo<MRT_ColumnDef<Payment>[]>(
    () => [
      { accessorKey: "id", header: "ID" },
      createPriceColumn("amount", "Amount"),
      createStatusColumn("status", "Status"),
      { accessorKey: "stripe_payment_intent_id", header: "Intent" },
      { accessorKey: "description", header: "Description" },
      createDateColumn("created_at", "Created"),
    ],
    [],
  );

  return (
    <GenericReadOnlyListPage
      title="Payments"
      columns={columns}
      useData={useCheckoutPaymentsList}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/payments/")({
  component: PaymentsPage,
});
