import { DateTimeField } from "@/components/common/DateTimeField";
import { FormField } from "@/components/common/FormField";
import { FormActions } from "@/components/common/FormActions";
import {
  CheckoutCouponsCreateBody,
  CheckoutCouponsUpdateBody,
} from "@/api/generated/shop/checkout/checkout.zod";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { FormLayout } from "@/components/common/FormLayout";
import type { Coupon } from "@/api/generated/shop/schemas";
import { z } from "zod";
import { isFieldRequired } from "@/utils/zod";

type CouponCreateData = z.infer<typeof CheckoutCouponsCreateBody>;
type CouponUpdateData = z.infer<typeof CheckoutCouponsUpdateBody>;
type CouponFormData = CouponCreateData | CouponUpdateData;

interface CouponFormProps {
  title: string;
  description: string;
  initialData?: Coupon;
  onSubmit: (data: CouponFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function CouponForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: CouponFormProps) {
  const isEditMode = !!initialData;
  const schema = isEditMode
    ? CheckoutCouponsUpdateBody
    : CheckoutCouponsCreateBody;

  const form = useForm<CouponFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData
      ? {
          code: initialData.code,
          name: initialData.name,
          description: initialData.description || "",
          discount_amount: initialData.discount_amount,
          max_uses: initialData.max_uses ?? null,
          max_uses_per_user: initialData.max_uses_per_user,
          valid_from: initialData.valid_from,
          valid_until: initialData.valid_until,
        }
      : { valid_from: "", valid_until: "" },
  });

  const handleSubmit = form.handleSubmit(async (data: CouponFormData) => {
    await onSubmit(data);
  });

  return (
    <FormLayout
      title={title}
      description={description}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            label="Code"
            id="code"
            register={form.register("code")}
            error={form.formState.errors.code}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "code")}
          />

          <FormField
            label="Name"
            id="name"
            register={form.register("name")}
            error={form.formState.errors.name}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "name")}
          />
        </div>

        <FormField
          label="Description"
          id="description"
          register={form.register("description")}
          error={form.formState.errors.description}
          disabled={isSubmitting}
          multiline
          rows={3}
          required={isFieldRequired(schema, "description")}
        />

        <FormField
          label="Discount Amount"
          id="discount_amount"
          register={form.register("discount_amount")}
          error={form.formState.errors.discount_amount}
          disabled={isSubmitting}
          required={isFieldRequired(schema, "discount_amount")}
        />

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            label="Max Uses"
            id="max_uses"
            type="number"
            register={form.register("max_uses", {
              setValueAs: (value) => (value === "" || value === null ? null : Number(value)),
            })}
            error={form.formState.errors.max_uses}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "max_uses")}
          />

          <FormField
            label="Max Uses Per User"
            id="max_uses_per_user"
            type="number"
            register={form.register("max_uses_per_user", {
              setValueAs: (value) => (value === "" || value === null ? undefined : Number(value)),
            })}
            error={form.formState.errors.max_uses_per_user}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "max_uses_per_user")}
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <DateTimeField
            control={form.control}
            name="valid_from"
            id="valid_from"
            label="Valid From"
            disabled={isSubmitting}
            required={isFieldRequired(schema, "valid_from")}
          />

          <DateTimeField
            control={form.control}
            name="valid_until"
            id="valid_until"
            label="Valid Until"
            disabled={isSubmitting}
            required={isFieldRequired(schema, "valid_until")}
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
