import { FormField } from "@/components/common/FormField";
import { FormActions } from "@/components/common/FormActions";
import { FormLayout } from "@/components/common/FormLayout";
import {
  AsyncPaginateSelect,
  type OptionType,
} from "@/components/common/AsyncPaginateSelect";
import { formatLabel } from "@/lib/labels";
import { z } from "zod";
import type { OrderProcessingNote } from "@/api/generated/shop/schemas";
import { useForm } from "react-hook-form";
import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { isFieldRequired } from "@/utils/zod";
import {
  CheckoutOrderNotesCreateBody,
  CheckoutOrderNotesUpdateBody,
} from "@/api/generated/shop/checkout/checkout.zod";
import { checkoutOrdersList } from "@/api/generated/shop/checkout/checkout";

export type OrderNoteCreateData = z.infer<typeof CheckoutOrderNotesCreateBody>;
export type OrderNoteUpdateData = z.infer<typeof CheckoutOrderNotesUpdateBody>;
export type OrderNoteFormData = OrderNoteCreateData | OrderNoteUpdateData;

interface OrderNoteFormProps {
  title: string;
  description: string;
  initialData?: OrderProcessingNote;
  onSubmit: (data: OrderNoteFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function OrderProcessingNoteForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: OrderNoteFormProps) {
  const isEditMode = !!initialData;
  const schema = isEditMode
    ? CheckoutOrderNotesUpdateBody
    : CheckoutOrderNotesCreateBody;

  const ordersFetcher = async ({
    search,
    page,
  }: {
    search: string;
    page: number;
  }) => {
    const response = await checkoutOrdersList({
      search: search.trim() || undefined,
      page,
      page_size: 20,
    });
    return response;
  };

  const form = useForm<OrderNoteFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData
      ? {
          order: initialData.order,
          note: initialData.note,
        }
      : undefined,
  });

  const [selectedOrder, setSelectedOrder] = useState<OptionType | null>(
    initialData
      ? { value: initialData.order, label: initialData.order_number }
      : null,
  );

  const handleSubmit = form.handleSubmit(async (data: OrderNoteFormData) => {
    await onSubmit(data);
  });

  return (
    <FormLayout
      title={title}
      description={description}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2">
            <label htmlFor="order" className="text-sm font-medium">
              Order{" "}
              {isFieldRequired(schema, "order") && (
                <span className="text-red-500">*</span>
              )}
            </label>
            <AsyncPaginateSelect
              value={selectedOrder}
              onChange={(option) => {
                setSelectedOrder(option);
                if (option) {
                  form.setValue("order", option.value, { shouldValidate: true });
                }
              }}
              isDisabled={isSubmitting}
              error={form.formState.errors.order?.message}
              placeholder="Select an order..."
              isMulti={false}
              fetcher={ordersFetcher}
              mapOption={(order) => ({
                value: order.id,
                label: `${order.order_number} - ${formatLabel(order.status)}`,
              })}
              defaultOptions
              instanceId="order-async-paginate"
            />
          </div>

          <FormField
            label="Note"
            id="note"
            multiline
            rows={4}
            register={form.register("note")}
            error={form.formState.errors.note}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "note")}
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
