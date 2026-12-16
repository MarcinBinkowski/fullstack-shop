import { useMutation } from "@tanstack/react-query";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { ArrowLeft, Download } from "lucide-react";
import {
  checkoutInvoicesDownloadByOrderRetrieve,
  useCheckoutOrderNotesList,
  useCheckoutOrdersRetrieve,
} from "@/api/generated/shop/checkout/checkout";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { CancelOrderDialog } from "@/components/orders/CancelOrderDialog";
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

export const Route = createFileRoute("/_authenticated/orders/$orderId/")({
  component: OrderDetailPage,
});

function OrderDetailPage() {
  const { orderId } = Route.useParams();
  const navigate = useNavigate();
  const {
    data: order,
    isLoading,
    refetch,
  } = useCheckoutOrdersRetrieve(Number(orderId));

  const { data: notes, isError: notesFailed } = useCheckoutOrderNotesList({
    order: Number(orderId),
    page_size: 100,
    ordering: "-created_at",
  });

  const invoiceMutation = useMutation({
    mutationFn: (id: number) =>
      checkoutInvoicesDownloadByOrderRetrieve({ order_id: id }),
    onSuccess: (blob) =>
      downloadBlob(blob, `invoice_${order?.order_number ?? orderId}.pdf`),
  });

  if (isLoading) return <RecordLoading label="order" />;
  if (!order) return <RecordLoadError label="order" onRetry={refetch} />;

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Order #{order.order_number}</h1>
          <p className="text-muted-foreground">Order details and information</p>
        </div>
        <div className="flex gap-2">
          <Button onClick={() => navigate({ to: "/orders" })} variant="outline">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Orders
          </Button>
          <Button onClick={() => invoiceMutation.mutate(order.id)}
            disabled={invoiceMutation.isPending}>
            <Download className="mr-2 h-4 w-4" />
            Download Invoice
          </Button>
          {order.status === "confirmed" && (
            <CancelOrderDialog
              orderId={order.id}
              orderNumber={order.order_number}
              onSettled={refetch}
            />
          )}
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Order Summary</CardTitle>
          <CardDescription>Basic order information</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Status
              </label>
              <div className="text-lg font-semibold">{formatLabel(order.status)}</div>
            </div>
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Placed
              </label>
              <div className="text-lg">
                {new Date(order.placed_at ?? order.created_at).toLocaleString()}
              </div>
            </div>
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Subtotal
              </label>
              <div className="text-lg font-semibold">{formatMoney(order.subtotal)}</div>
            </div>
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Total
              </label>
              <div className="text-lg font-bold text-green-600">
                {formatMoney(order.total)}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {order.items && order.items.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Order Items</CardTitle>
            <CardDescription>Products in this order</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {order.items.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between p-4 border rounded-lg"
                >
                  <div className="flex items-center space-x-4">
                    <div className="w-16 h-16 bg-gray-100 rounded-lg flex items-center justify-center">
                      {item.product?.primary_image ? (
                        <img
                          src={item.product.primary_image}
                          alt={item.product_name}
                          className="w-full h-full object-cover rounded-lg"
                        />
                      ) : (
                        <span className="text-gray-400">No image</span>
                      )}
                    </div>
                    <div>
                      <div className="font-semibold">
                        {item.product_name}
                      </div>
                      <div className="text-sm text-muted-foreground">
                        SKU: {item.product_sku} · Quantity: {item.quantity}
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="font-semibold">{formatMoney(item.unit_price)}</div>
                    <div className="text-sm text-muted-foreground">
                      Total: {formatMoney(item.total_price)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Shipping Information</CardTitle>
          <CardDescription>Delivery details and method</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Shipping Address
              </label>
              <div className="mt-2 p-3 bg-gray-50 rounded-lg">
                <div className="font-medium">{order.buyer_name}</div>
                <div>{order.shipping_address.full_address}</div>
                <div className="text-sm text-muted-foreground">
                  {[order.buyer_email, order.buyer_phone].filter(Boolean).join(" · ")}
                </div>
              </div>
            </div>
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Shipping Method
              </label>
              <div className="mt-2 p-3 bg-gray-50 rounded-lg">
                <div className="font-medium">{order.shipping_method.name}</div>
                <div className="text-sm text-muted-foreground">
                  Cost: {formatMoney(order.shipping_cost)}
                </div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Additional Information</CardTitle>
          <CardDescription>Coupons, discounts, and notes</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Applied Coupon
              </label>
              <div className="mt-2 p-3 bg-gray-50 rounded-lg">
                {order.applied_coupon ? (
                  <div>
                    <div className="font-medium">
                      {order.applied_coupon.code}
                    </div>
                    <div className="text-sm text-muted-foreground">
                      Discount: {formatMoney(order.coupon_discount)}
                    </div>
                  </div>
                ) : (
                  <div className="text-muted-foreground">No coupon applied</div>
                )}
              </div>
            </div>
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Staff Notes
              </label>
              <div className="mt-2 p-3 bg-gray-50 rounded-lg space-y-3">
                {notesFailed && (
                  <div className="text-red-600">Failed to load notes</div>
                )}
                {notes?.count === 0 && (
                  <div className="text-muted-foreground">No notes</div>
                )}
                {notes?.results.map((note) => (
                  <div key={note.id}>
                    <div className="whitespace-pre-wrap">{note.note}</div>
                    <div className="text-sm text-muted-foreground">
                      {[
                        note.staff_member_name,
                        new Date(note.created_at).toLocaleString(),
                      ]
                        .filter(Boolean)
                        .join(" · ")}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
