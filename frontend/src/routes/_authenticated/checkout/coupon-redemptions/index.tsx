import { createFileRoute } from "@tanstack/react-router";
import type { MRT_ColumnDef } from "material-react-table";
import { GenericReadOnlyListPage } from "@/components/common/listPages";
import { useCheckoutCouponRedemptionsList } from "@/api/generated/shop/checkout/checkout";
import type { CouponRedemption } from "@/api/generated/shop/schemas";
import { useMemo } from "react";
import {
  createDateColumn,
  createPriceColumn,
} from "@/components/common/listPageHelpers/columnHelpers";

function CouponRedemptionsPage() {
  const columns = useMemo<MRT_ColumnDef<CouponRedemption>[]>(
    () => [
      { accessorKey: "id", header: "ID" },
      {
        accessorKey: "coupon__code",
        header: "Code",
        Cell: ({ row }) => row.original.coupon?.code || "-",
      },
      {
        accessorKey: "coupon__name",
        header: "Coupon",
        Cell: ({ row }) => row.original.coupon?.name || "-",
      },
      createPriceColumn("discount_amount", "Discount"),
      createPriceColumn("original_total", "Original"),
      createPriceColumn("final_total", "Final"),
      createDateColumn("created_at", "Created"),
    ],
    [],
  );

  return (
    <GenericReadOnlyListPage
      title="Coupon Redemptions"
      columns={columns}
      useData={useCheckoutCouponRedemptionsList}
    />
  );
}

export const Route = createFileRoute(
  "/_authenticated/checkout/coupon-redemptions/",
)({
  component: CouponRedemptionsPage,
});
