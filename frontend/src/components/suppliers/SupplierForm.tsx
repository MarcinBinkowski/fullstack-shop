import { FormField } from "@/components/common/FormField";
import { FormActions } from "@/components/common/FormActions";
import { FormLayout } from "@/components/common/FormLayout";
import { z } from "zod";
import type { Supplier } from "@/api/generated/shop/schemas";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { isFieldRequired } from "@/utils/zod";
import {
  CatalogSuppliersCreateBody,
  CatalogSuppliersUpdateBody,
} from "@/api/generated/shop/catalog/catalog.zod";

export type SupplierCreateData = z.infer<typeof CatalogSuppliersCreateBody>;
export type SupplierUpdateData = z.infer<typeof CatalogSuppliersUpdateBody>;
export type SupplierFormData = SupplierCreateData | SupplierUpdateData;

interface SupplierFormProps {
  title: string;
  description: string;
  initialData?: Supplier;
  onSubmit: (data: SupplierFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function SupplierForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: SupplierFormProps) {
  const isEditMode = !!initialData;
  const schema = isEditMode
    ? CatalogSuppliersUpdateBody
    : CatalogSuppliersCreateBody;

  const form = useForm<SupplierFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData
      ? {
          name: initialData.name,
          contact_email: initialData.contact_email,
          phone: initialData.phone,
        }
      : undefined,
  });

  const handleSubmit = form.handleSubmit(async (data: SupplierFormData) => {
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

          <FormField
            label="Contact Email"
            id="contact_email"
            type="email"
            register={form.register("contact_email")}
            error={form.formState.errors.contact_email}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "contact_email")}
          />

          <FormField
            label="Phone"
            id="phone"
            register={form.register("phone")}
            error={form.formState.errors.phone}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "phone")}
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
