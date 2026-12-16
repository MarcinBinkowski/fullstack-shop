import {
  CatalogManufacturersCreateBody,
  CatalogManufacturersUpdateBody,
} from "@/api/generated/shop/catalog/catalog.zod";
import type { Manufacturer } from "@/api/generated/shop/schemas";
import { z } from "zod";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { FormLayout } from "@/components/common/FormLayout";
import { FormField } from "@/components/common/FormField";
import { SwitchField } from "@/components/common/SwitchField";
import { FormActions } from "@/components/common/FormActions";
import { isFieldRequired } from "@/utils/zod";

type ManufacturerCreateData = z.infer<typeof CatalogManufacturersCreateBody>;
type ManufacturerUpdateData = z.infer<typeof CatalogManufacturersUpdateBody>;
type ManufacturerFormData = ManufacturerCreateData | ManufacturerUpdateData;

interface ManufacturerFormProps {
  title: string;
  description: string;
  initialData?: Partial<Manufacturer>;
  onSubmit: (data: ManufacturerFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function ManufacturerForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: ManufacturerFormProps) {
  const schema = initialData?.id
    ? CatalogManufacturersUpdateBody
    : CatalogManufacturersCreateBody;

  const form = useForm<ManufacturerFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData ?? { is_active: true },
  });

  const handleSubmit = form.handleSubmit(async (data: ManufacturerFormData) => {
    await onSubmit(data);
  });

  return (
    <FormLayout
      title={title}
      description={description}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <FormField
          label="Name"
          id="name"
          placeholder="Enter manufacturer name"
          register={form.register("name")}
          error={form.formState.errors.name}
          disabled={isSubmitting}
          required={isFieldRequired(schema, "name")}
        />

        <FormField
          label="Description"
          id="description"
          placeholder="Enter manufacturer description"
          register={form.register("description")}
          error={form.formState.errors.description}
          disabled={isSubmitting}
          required={isFieldRequired(schema, "description")}
        />

        <FormField
          label="Website"
          id="website"
          type="url"
          placeholder="https://example.com"
          register={form.register("website")}
          error={form.formState.errors.website}
          disabled={isSubmitting}
          required={isFieldRequired(schema, "website")}
        />
        <p className="text-xs text-muted-foreground">
          Manufacturer website URL
        </p>

        <SwitchField
          id="is_active"
          label="Active"
          description="Products can be given this manufacturer."
          checked={form.watch("is_active") || false}
          onCheckedChange={(value) => form.setValue("is_active", value)}
          disabled={isSubmitting}
        />

        <FormActions
          isSubmitting={isSubmitting}
          submitButtonText={submitButtonText}
          onCancel={onCancel}
        />
      </form>
    </FormLayout>
  );
}
