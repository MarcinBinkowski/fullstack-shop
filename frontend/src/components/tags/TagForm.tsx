import {
  CatalogTagsCreateBody,
  CatalogTagsUpdateBody,
} from "@/api/generated/shop/catalog/catalog.zod";
import type { Tag } from "@/api/generated/shop/schemas";
import { z } from "zod";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { FormLayout } from "@/components/common/FormLayout";
import { FormField } from "@/components/common/FormField";
import { SlugField } from "@/components/common/SlugField";
import { FormActions } from "@/components/common/FormActions";
import { isFieldRequired } from "@/utils/zod";

type TagCreateData = z.infer<typeof CatalogTagsCreateBody>;
type TagUpdateData = z.infer<typeof CatalogTagsUpdateBody>;
type TagFormData = TagCreateData | TagUpdateData;

interface TagFormProps {
  title: string;
  description: string;
  initialData?: Partial<Tag>;
  onSubmit: (data: TagFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function TagForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: TagFormProps) {
  const schema = initialData?.id
    ? CatalogTagsUpdateBody
    : CatalogTagsCreateBody;

  const form = useForm<TagFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData,
  });

  const handleSubmit = form.handleSubmit(async (data: TagFormData) => {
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
          placeholder="Enter tag name"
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

        <FormActions
          isSubmitting={isSubmitting}
          submitButtonText={submitButtonText}
          onCancel={onCancel}
        />
      </form>
    </FormLayout>
  );
}
