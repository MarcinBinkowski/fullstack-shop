import { FormField } from "@/components/common/FormField";
import { FormActions } from "@/components/common/FormActions";
import { FormLayout } from "@/components/common/FormLayout";
import { z } from "zod";
import type { Courier } from "@/api/generated/shop/schemas";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { isFieldRequired } from "@/utils/zod";
import {
  CheckoutCouriersCreateBody,
  CheckoutCouriersUpdateBody,
} from "@/api/generated/shop/checkout/checkout.zod";

export type CourierCreateData = z.infer<typeof CheckoutCouriersCreateBody>;
export type CourierUpdateData = z.infer<typeof CheckoutCouriersUpdateBody>;
export type CourierFormData = CourierCreateData | CourierUpdateData;

interface CourierFormProps {
  title: string;
  description: string;
  initialData?: Courier;
  onSubmit: (data: CourierFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function CourierForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: CourierFormProps) {
  const isEditMode = !!initialData;
  const schema = isEditMode
    ? CheckoutCouriersUpdateBody
    : CheckoutCouriersCreateBody;

  const form = useForm<CourierFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData ? { name: initialData.name } : undefined,
  });

  const handleSubmit = form.handleSubmit(async (data: CourierFormData) => {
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
            label="Name"
            id="name"
            register={form.register("name")}
            error={form.formState.errors.name}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "name")}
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
