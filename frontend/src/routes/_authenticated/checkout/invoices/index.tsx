import { createFileRoute } from "@tanstack/react-router";
import { GenericReadOnlyListPage } from "@/components/common/listPages";
import {
  useCheckoutInvoicesList,
  checkoutInvoicesDownloadByOrderRetrieve,
} from "@/api/generated/shop/checkout/checkout";
import type { Invoice } from "@/api/generated/shop/schemas";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { downloadBlob } from "@/lib/download";

import { createDateColumn } from "@/components/common/listPageHelpers/columnHelpers";
import type { MRT_ColumnDef } from "material-react-table";

const columns: MRT_ColumnDef<Invoice>[] = [
  {
    accessorKey: "invoice_number",
    header: "Invoice #",
    Cell: ({ cell }) => (
      <span className="font-mono font-medium">{cell.getValue<string>()}</span>
    ),
  },
  {
    accessorKey: "order__order_number",
    header: "Order",
    Cell: ({ row }) => (
      <span className="font-mono">{row.original.order_number}</span>
    ),
  },
  createDateColumn("created_at", "Created"),
];

export const Route = createFileRoute("/_authenticated/checkout/invoices/")({
  component: InvoicesPage,
});

function InvoicesPage() {
  const downloadInvoiceMutation = useMutation({
    mutationFn: (invoice: Invoice) =>
      checkoutInvoicesDownloadByOrderRetrieve({ order_id: invoice.order }),
    onSuccess: (blob, invoice) => {
      downloadBlob(blob, `invoice_${invoice.order_number}.pdf`);
      toast.success(`Invoice downloaded for order ${invoice.order_number}`);
    },
  });

  return (
    <GenericReadOnlyListPage
      title="Invoices"
      columns={columns}
      useData={useCheckoutInvoicesList}
      customRowActions={(row: Invoice) => [
        {
          label: "Download",
          variant: "outline" as const,
          onClick: () => {
            downloadInvoiceMutation.mutate(row);
          },
        },
      ]}
    />
  );
}
