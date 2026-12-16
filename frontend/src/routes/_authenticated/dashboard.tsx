import { useMutation } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import {
  DollarSign,
  Package,
  Receipt,
  ShoppingCart,
  type LucideIcon,
} from "lucide-react";
import { type ReactNode, useState } from "react";
import {
  checkoutOrdersExportCsvRetrieve,
  useCheckoutDashboardRetrieve,
} from "@/api/generated/shop/checkout/checkout";
import type { DashboardStats, Order } from "@/api/generated/shop/schemas";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { downloadBlob } from "@/lib/download";
import { formatLabel } from "@/lib/labels";
import { formatMoney } from "@/lib/money";

type Period = "24h" | "7d" | "30d" | "lifetime";

const PERIODS: { key: Period; label: string }[] = [
  { key: "24h", label: "Last 24h" },
  { key: "7d", label: "Last 7 days" },
  { key: "30d", label: "Last 30 days" },
  { key: "lifetime", label: "Lifetime" },
];

interface Row {
  name: string;
  count: number;
  note?: string;
  share?: string;
}

function percent(part: number, total: number): string {
  return total > 0 ? `${Math.round((part / total) * 100)}%` : "0%";
}

function StatCard({
  title,
  value,
  icon: Icon,
}: {
  title: string;
  value: string;
  icon: LucideIcon;
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
        <Icon className="h-4 w-4 text-muted-foreground" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
      </CardContent>
    </Card>
  );
}

function SmallCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}

function RankingCard({ title, rows }: { title: string; rows: Row[] }) {
  return (
    <SmallCard title={title}>
      {rows.length === 0 && (
        <div className="text-sm text-muted-foreground">No data</div>
      )}
      <div className="space-y-2">
        {rows.map(({ name, count, note, share }, rank) => (
          <div key={rank} className="flex items-center justify-between">
            <div className="truncate pr-2">
              <div className="truncate">{name}</div>
              {note && <div className="text-xs text-muted-foreground">{note}</div>}
            </div>
            <div className="flex items-center gap-2">
              <Badge variant="secondary">{count}</Badge>
              {share && (
                <span className="text-xs text-muted-foreground">{share}</span>
              )}
            </div>
          </div>
        ))}
      </div>
    </SmallCard>
  );
}

function RecentOrder({ order }: { order: Order }) {
  return (
    <Link
      to="/orders/$orderId"
      params={{ orderId: String(order.id) }}
      className="flex items-center justify-between p-4 border rounded-lg hover:bg-muted/50"
    >
      <div>
        <p className="font-mono font-medium">{order.order_number}</p>
        <p className="text-xs text-muted-foreground">
          {new Date(order.placed_at ?? order.created_at).toLocaleString()}
        </p>
        <p className="text-xs text-muted-foreground mt-1">
          {order.buyer_name || order.buyer_email}
        </p>
      </div>
      <div className="flex items-center gap-4">
        <span className="font-medium">{formatMoney(order.total)}</span>
        <Badge variant={order.status === "delivered" ? "default" : "outline"}>
          {formatLabel(order.status)}
        </Badge>
      </div>
    </Link>
  );
}

function DashboardContent({ stats }: { stats: DashboardStats }) {
  const { shipping_methods: methods, products, coupon_usage: coupons } = stats;

  return (
    <>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard title="Revenue" value={formatMoney(stats.revenue)} icon={DollarSign} />
        <StatCard
          title="Orders"
          value={String(stats.orders_count)}
          icon={ShoppingCart}
        />
        <StatCard title="Items Sold" value={String(stats.items_sold)} icon={Package} />
        <StatCard title="Avg. Order" value={formatMoney(stats.avg_order)} icon={Receipt} />
        <RankingCard
          title="Shipping Methods"
          rows={methods.entries.slice(0, 5).map(({ name, count }) => ({
            name,
            count,
            share: percent(count, methods.total),
          }))}
        />
        <RankingCard
          title="Top Products"
          rows={products.entries.slice(0, 3).map(({ name, qty, revenue }) => ({
            name,
            count: qty,
            note: formatMoney(revenue),
            share: percent(qty, products.totalQty),
          }))}
        />
        <RankingCard
          title="Top Manufacturers"
          rows={stats.manufacturers
            .slice(0, 3)
            .map(({ name, qty }) => ({ name, count: qty }))}
        />
        <RankingCard
          title="Top Tags"
          rows={stats.tags.slice(0, 5).map(({ name, qty }) => ({ name, count: qty }))}
        />
        <SmallCard title="Coupon Usage">
          <div className="flex items-center justify-between">
            <span className="text-sm text-muted-foreground">Orders with coupon</span>
            <span className="text-sm">
              {coupons.used} / {coupons.total}
            </span>
          </div>
        </SmallCard>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Orders</CardTitle>
          <CardDescription>Latest orders from your customers</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {stats.recent_orders.map((order) => (
              <RecentOrder key={order.id} order={order} />
            ))}
            {stats.recent_orders.length === 0 && (
              <div className="text-sm text-muted-foreground">No orders yet.</div>
            )}
          </div>
        </CardContent>
      </Card>
    </>
  );
}

function DashboardPage() {
  const [period, setPeriod] = useState<Period>("7d");
  const { data: stats, isLoading, refetch } = useCheckoutDashboardRetrieve({ period });
  const exportMutation = useMutation({
    mutationFn: () => checkoutOrdersExportCsvRetrieve({ period }),
    onSuccess: (blob) => downloadBlob(blob, `orders_${period}.csv`),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-600">Store overview based on paid orders.</p>
        <div className="mt-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            {PERIODS.map(({ key, label }) => (
              <Button
                key={key}
                size="sm"
                variant={period === key ? "secondary" : "outline"}
                onClick={() => setPeriod(key)}
              >
                {label}
              </Button>
            ))}
          </div>
          <Button
            size="sm"
            variant="outline"
            onClick={() => exportMutation.mutate()}
            disabled={exportMutation.isPending}
          >
            Download CSV (all orders for period)
          </Button>
        </div>
      </div>

      {isLoading && <RecordLoading label="dashboard" />}
      {!isLoading && !stats && <RecordLoadError label="dashboard" onRetry={refetch} />}
      {stats && <DashboardContent stats={stats} />}
    </div>
  );
}

export const Route = createFileRoute("/_authenticated/dashboard")({
  component: DashboardPage,
});
