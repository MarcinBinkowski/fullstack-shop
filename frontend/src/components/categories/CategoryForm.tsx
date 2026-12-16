import {
  CatalogCategoriesCreateBody,
  CatalogCategoriesUpdateBody,
} from "@/api/generated/shop/catalog/catalog.zod";
import type { Category } from "@/api/generated/shop/schemas";
import { z } from "zod";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { FormLayout } from "@/components/common/FormLayout";
import { FormField } from "@/components/common/FormField";
import { CheckboxField } from "@/components/common/CheckboxField";
import { SlugField } from "@/components/common/SlugField";
import { FormActions } from "@/components/common/FormActions";
import { isFieldRequired } from "@/utils/zod";

type CategoryCreateData = z.infer<typeof CatalogCategoriesCreateBody>;
type CategoryUpdateData = z.infer<typeof CatalogCategoriesUpdateBody>;
type CategoryFormData = CategoryCreateData | CategoryUpdateData;

interface CategoryFormProps {
  title: string;
  description: string;
  initialData?: Partial<Category>;
  onSubmit: (data: CategoryFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function CategoryForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: CategoryFormProps) {
  const schema = initialData?.id
    ? CatalogCategoriesUpdateBody
    : CatalogCategoriesCreateBody;

  const form = useForm<CategoryFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData ?? { is_active: true },
  });

  const handleSubmit = form.handleSubmit(async (data: CategoryFormData) => {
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
          placeholder="Enter category name"
          register={form.register("name")}
          error={form.formState.errors.name}
          disabled={isSubmitting}
          required={isFieldRequired(schema, "name")}
        />

        <SlugField
          register={form.register("slug")}
          sourceValue={form.watch("name")}
          onGenerate={(slug) => {
            form.setValue("slug", slug);
            void form.trigger("slug");
          }}
          error={form.formState.errors.slug}
          disabled={isSubmitting}
          required
        />

        <FormField
          label="Description"
          id="description"
          placeholder="Enter category description (optional)"
          register={form.register("description")}
          error={form.formState.errors.description}
          disabled={isSubmitting}
          required={isFieldRequired(schema, "description")}
        />

        <CheckboxField
          id="is_active"
          label="Active"
          checked={form.watch("is_active") || false}
          onCheckedChange={(value) => form.setValue("is_active", value)}
          description="Customers see this category in the list. Its products keep their own visibility."
          error={form.formState.errors.is_active}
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
