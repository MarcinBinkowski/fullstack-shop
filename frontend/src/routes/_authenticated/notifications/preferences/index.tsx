import { createFileRoute } from "@tanstack/react-router";
import type { MRT_ColumnDef } from "material-react-table";
import { useCatalogNotificationsPreferencesList } from "@/api/generated/shop/notifications/notifications";
import type { NotificationPreference } from "@/api/generated/shop/schemas";
import {
  createBooleanColumn,
  createDateColumn,
} from "@/components/common/listPageHelpers/columnHelpers";
import { GenericReadOnlyListPage } from "@/components/common/listPages";

const columns: MRT_ColumnDef<NotificationPreference>[] = [
  { accessorKey: "user_email", header: "Customer" },
  createBooleanColumn("stock_alerts_enabled", "Stock Alerts"),
  createBooleanColumn("price_drop_alerts_enabled", "Price Drop Alerts"),
  createDateColumn("created_at", "Created"),
  createDateColumn("updated_at", "Last Updated"),
];

function NotificationPreferencesPage() {
  return (
    <GenericReadOnlyListPage
      title="Notification Preferences"
      columns={columns}
      useData={useCatalogNotificationsPreferencesList}
      enableSorting={false}
      enableColumnFilters={false}
      enableGlobalFilter={false}
    />
  );
}

export const Route = createFileRoute(
  "/_authenticated/notifications/preferences/",
)({
  component: NotificationPreferencesPage,
});
