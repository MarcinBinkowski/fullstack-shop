import { FormField } from "@/components/common/FormField";
import { FormLayout } from "@/components/common/FormLayout";
import {
  AsyncPaginateSelect,
  type OptionType,
} from "@/components/common/AsyncPaginateSelect";
import { FormActions } from "@/components/common/FormActions";
import { z } from "zod";
import type { ShippingMethod } from "@/api/generated/shop/schemas";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { isFieldRequired } from "@/utils/zod";
import {
  CheckoutShippingMethodsCreateBody,
  CheckoutShippingMethodsUpdateBody,
} from "@/api/generated/shop/checkout/checkout.zod";
import {
  checkoutCouriersList,
  useCheckoutCouriersRetrieve,
} from "@/api/generated/shop/checkout/checkout";
import { useState } from "react";

export type ShippingMethodCreateData = z.infer<
  typeof CheckoutShippingMethodsCreateBody
>;
export type ShippingMethodUpdateData = z.infer<
  typeof CheckoutShippingMethodsUpdateBody
>;
export type ShippingMethodFormData =
  | ShippingMethodCreateData
  | ShippingMethodUpdateData;

interface ShippingMethodFormProps {
  title: string;
  description: string;
  initialData?: ShippingMethod;
  onSubmit: (data: ShippingMethodFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function ShippingMethodForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: ShippingMethodFormProps) {
  const isEditMode = !!initialData;
  const schema = isEditMode
    ? CheckoutShippingMethodsUpdateBody
    : CheckoutShippingMethodsCreateBody;

  const { data: initialCourier } = useCheckoutCouriersRetrieve(
    initialData?.courier ?? 0,
    { query: { enabled: isEditMode } },
  );
  const [pickedCourier, setPickedCourier] = useState<OptionType | null | undefined>(
    undefined,
  );
  const selectedCourier =
    pickedCourier !== undefined
      ? pickedCourier
      : initialCourier
        ? { value: initialCourier.id, label: initialCourier.name }
        : null;

  const couriersFetcher = ({
    search,
    page,
  }: {
    search: string;
    page: number;
  }) =>
    checkoutCouriersList({
      search: search.trim() || undefined,
      page,
      page_size: 20,
    });

  const form = useForm<ShippingMethodFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData
      ? {
          name: initialData.name,
          price: initialData.price,
          courier: initialData.courier,
        }
      : undefined,
  });

  const handleSubmit = form.handleSubmit(
    async (data: ShippingMethodFormData) => {
      await onSubmit(data);
    },
  );

  return (
    <FormLayout
      title={title}
      description={description}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            label="Name"
            id="name"
            register={form.register("name")}
            error={form.formState.errors.name}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "name")}
          />

          <FormField
            label="Price"
            id="price"
            register={form.register("price", {
              setValueAs: (v) => (v == null ? "" : String(v)),
            })}
            error={form.formState.errors.price}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "price")}
          />

          <div className="space-y-2">
            <label htmlFor="courier" className="text-sm font-medium">
              Courier{" "}
              {isFieldRequired(schema, "courier") && (
                <span className="text-red-500">*</span>
              )}
            </label>
            <AsyncPaginateSelect
              value={selectedCourier}
              onChange={(option) => {
                setPickedCourier(option);
                if (option) {
                  form.setValue("courier", option.value, { shouldValidate: true });
                }
              }}
              isDisabled={isSubmitting}
              error={form.formState.errors.courier?.message}
              placeholder="Select a courier..."
              fetcher={couriersFetcher}
              mapOption={(courier) => ({
                value: courier.id,
                label: courier.name,
              })}
              defaultOptions
              instanceId="courier-async-paginate"
            />
          </div>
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
