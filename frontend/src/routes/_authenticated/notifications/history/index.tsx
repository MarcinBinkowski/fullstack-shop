import { formatLabel } from "@/lib/labels";
import { createFileRoute } from "@tanstack/react-router";
import { GenericReadOnlyListPage } from "@/components/common/listPages/GenericReadOnlyListPage";
import { useCatalogNotificationsHistoryList } from "@/api/generated/shop/notifications/notifications";
import type { NotificationHistory } from "@/api/generated/shop/schemas";
import { Badge } from "@/components/ui/badge";
import type { MRT_ColumnDef } from "material-react-table";

const columns: MRT_ColumnDef<NotificationHistory>[] = [
  {
    accessorKey: "created_at",
    header: "Created",
    Cell: ({ row }) => (
      <span className="font-medium">
        {new Date(row.original.created_at).toLocaleDateString()}
      </span>
    ),
  },
  {
    accessorKey: "notification_type",
    header: "Type",
    Cell: ({ cell }) => {
      const type = cell.getValue<string>();
      const variant =
        type === "stock_available"
          ? "default"
          : type === "price_drop"
            ? "secondary"
            : "outline";
      return <Badge variant={variant}>{formatLabel(type)}</Badge>;
    },
  },
  {
    accessorKey: "product__name",
    header: "Product",
    Cell: ({ row }) => (
      <span className="font-medium">{row.original.product_name || "-"}</span>
    ),
  },
  {
    accessorKey: "title",
    header: "Title",
    Cell: ({ cell }) => (
      <span className="font-medium">{cell.getValue<string>()}</span>
    ),
  },
  {
    accessorKey: "body",
    header: "Message",
    enableSorting: false,
    Cell: ({ cell }) => {
      const body = cell.getValue<string>();
      return body ? (
        <span title={body}>
          {body.length > 60 ? `${body.substring(0, 60)}...` : body}
        </span>
      ) : (
        "-"
      );
    },
  },
];

export const Route = createFileRoute("/_authenticated/notifications/history/")({
  component: NotificationHistoryPage,
});

function NotificationHistoryPage() {
  return (
    <GenericReadOnlyListPage
      title="Notification History"
      columns={columns}
      useData={useCatalogNotificationsHistoryList}
    />
  );
}
