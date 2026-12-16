import { DateTimeField } from "@/components/common/DateTimeField";
import { FormField } from "@/components/common/FormField";
import { FormActions } from "@/components/common/FormActions";
import { FormLayout } from "@/components/common/FormLayout";
import { z } from "zod";
import type { Shipment } from "@/api/generated/shop/schemas";
import { useForm } from "react-hook-form";
import { changedFields } from "@/lib/changed-fields";
import { zodResolver } from "@hookform/resolvers/zod";
import { isFieldRequired } from "@/utils/zod";
import { CheckoutShipmentsUpdateBody } from "@/api/generated/shop/checkout/checkout.zod";

export type ShipmentUpdateData = z.infer<typeof CheckoutShipmentsUpdateBody>;

interface ShipmentFormProps {
  title: string;
  description: string;
  initialData: Shipment;
  onSubmit: (data: Partial<ShipmentUpdateData>) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function ShipmentForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: ShipmentFormProps) {
  const form = useForm<ShipmentUpdateData>({
    resolver: zodResolver(CheckoutShipmentsUpdateBody),
    defaultValues: {
      shipped_at: initialData.shipped_at ?? null,
      delivered_at: initialData.delivered_at ?? null,
      shipping_address: initialData.shipping_address,
    },
  });

  const { dirtyFields } = form.formState;
  const handleSubmit = form.handleSubmit(async (data: ShipmentUpdateData) => {
    await onSubmit(changedFields(data, dirtyFields));
  });

  return (
    <FormLayout
      title={title}
      description={description}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2">
            <label className="text-sm font-medium">Order</label>
            <div className="text-sm text-muted-foreground p-2 bg-muted rounded">
              {initialData.order_number}
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-sm font-medium">Shipping Method</label>
            <div className="text-sm text-muted-foreground p-2 bg-muted rounded">
              {initialData.shipping_method || "N/A"}
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-sm font-medium">Courier</label>
            <div className="text-sm text-muted-foreground p-2 bg-muted rounded">
              {initialData.courier || "N/A"}
            </div>
          </div>

          <DateTimeField
            control={form.control}
            name="shipped_at"
            id="shipped_at"
            label="Shipped At"
            disabled={isSubmitting}
            required={isFieldRequired(CheckoutShipmentsUpdateBody, "shipped_at")}
            nullable
          />

          <DateTimeField
            control={form.control}
            name="delivered_at"
            id="delivered_at"
            label="Delivered At"
            disabled={isSubmitting}
            required={isFieldRequired(CheckoutShipmentsUpdateBody, "delivered_at")}
            nullable
          />

          <FormField
            label="Shipping Address"
            id="shipping_address"
            multiline
            rows={4}
            register={form.register("shipping_address")}
            error={form.formState.errors.shipping_address}
            disabled={isSubmitting}
            required={isFieldRequired(
              CheckoutShipmentsUpdateBody,
              "shipping_address",
            )}
          />
        </div>

        <FormActions
          isSubmitting={isSubmitting}
          submitButtonText={submitButtonText}
          onCancel={onCancel}
        />
      </form>
    </FormLayout>
  );
}
