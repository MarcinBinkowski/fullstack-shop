import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { DateTimeField } from "@/components/common/DateTimeField";
import { FormField } from "@/components/common/FormField";
import { FormSelect } from "@/components/common/FormSelect";
import { FormSubmitButton } from "@/components/common/FormSubmitButton";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMemo, useState } from "react";
import type { ProductDetail } from "@/api/generated/shop/schemas";
import { SwitchField } from "@/components/common/SwitchField";
import { SlugField } from "@/components/common/SlugField";
import { ProductImageUpload } from "./ProductImageUpload";
import {
  useCatalogCategoriesList,
  useCatalogManufacturersList,
  catalogTagsList,
} from "@/api/generated/shop/catalog/catalog";
import {
  CatalogProductsCreateBody,
  CatalogProductsPartialUpdateBody,
} from "@/api/generated/shop/catalog/catalog.zod";
import { z } from "zod";
import {
  AsyncPaginateSelect,
  type OptionType,
} from "@/components/common/AsyncPaginateSelect";

type ProductCreateData = z.infer<typeof CatalogProductsCreateBody>;
type ProductUpdateData = z.infer<typeof CatalogProductsPartialUpdateBody>;
type ProductFormData = ProductCreateData | ProductUpdateData;

interface ProductFormProps {
  initialData?: Partial<ProductDetail>;
  onSubmit: (data: ProductFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function ProductForm({
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting: externalIsSubmitting,
  onCancel,
}: ProductFormProps) {
  const schema = useMemo(
    () =>
      initialData?.id
        ? CatalogProductsPartialUpdateBody
        : CatalogProductsCreateBody,
    [initialData?.id],
  );

  const {
    register,
    handleSubmit,
    formState: { errors, dirtyFields, isSubmitting: hookIsSubmitting },
    setValue,
    watch,
    control,
    trigger,
  } = useForm<ProductFormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      name: initialData?.name ?? "",
      slug: initialData?.slug ?? "",
      description: initialData?.description ?? "",
      short_description: initialData?.short_description ?? "",
      price: initialData?.price ?? "",
      original_price: initialData?.original_price ?? "",
      sku: initialData?.sku ?? "",
      stock_quantity: initialData?.stock_quantity ?? 0,
      category_id: initialData?.category?.id,
      manufacturer_id: initialData?.manufacturer?.id ?? null,
      tag_ids: initialData?.tags?.map((tag) => tag.id) ?? [],
      is_visible: initialData?.is_visible ?? true,
      sale_start: initialData?.sale_start ?? null,
      sale_end: initialData?.sale_end ?? null,
    },
    shouldUseNativeValidation: false,
  });

  const [selectedTags, setSelectedTags] = useState<readonly OptionType[]>(
    () =>
      initialData?.tags?.map((tag) => ({ value: tag.id, label: tag.name })) ?? [],
  );

  const isSubmitting = externalIsSubmitting ?? hookIsSubmitting;

  const { data: categoriesData } = useCatalogCategoriesList({});
  const { data: manufacturersData } = useCatalogManufacturersList({});

  const categories = categoriesData ?? [];
  const manufacturers = manufacturersData ?? [];

  const onValidSubmit = async (data: ProductFormData) => {
    if (!initialData?.id || dirtyFields.stock_quantity) {
      await onSubmit(data);
      return;
    }
    const { stock_quantity: _unchanged, ...withoutStock } = data;
    await onSubmit(withoutStock);
  };

  return (
    <form onSubmit={handleSubmit(onValidSubmit)}>
      <div className="flex flex-col lg:flex-row gap-6">
        <div className="flex-1 space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Product Information</CardTitle>
              <p className="text-sm text-muted-foreground">
                Basic details about your product
              </p>
            </CardHeader>
            <CardContent className="space-y-4">
              <FormField
                label="Product Name"
                id="name"
                placeholder="Enter product name"
                register={register("name")}
                error={errors.name}
                disabled={isSubmitting}
                required
              />

              <SlugField
                register={register("slug")}
                sourceValue={watch("name")}
                onGenerate={(slug) => {
                  setValue("slug", slug);
                  void trigger("slug");
                }}
                error={errors.slug}
                disabled={isSubmitting}
                required
              />

              <FormField
                label="Description"
                id="description"
                placeholder="Enter product description"
                register={register("description")}
                error={errors.description}
                disabled={isSubmitting}
                required
                multiline
                rows={4}
              />

              <FormField
                label="Short Description"
                id="short_description"
                placeholder="Enter a brief description for product listings"
                register={register("short_description")}
                error={errors.short_description}
                disabled={isSubmitting}
                multiline
                rows={2}
              />

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <FormSelect
                  label="Category"
                  value={watch("category_id")}
                  onValueChange={(value) =>
                    setValue("category_id", value as number, {
                      shouldValidate: true,
                    })
                  }
                  options={categories.map((category) => ({
                    value: category.id,
                    label: category.name,
                  }))}
                  disabled={isSubmitting}
                  error={errors.category_id?.message}
                  required
                  placeholder="Select category"
                  className="w-full"
                />

                <FormSelect
                  label="Manufacturer"
                  value={watch("manufacturer_id")}
                  onValueChange={(value) =>
                    setValue("manufacturer_id", value as number | null)
                  }
                  options={manufacturers.map((m) => ({
                    value: m.id,
                    label: m.name,
                  }))}
                  disabled={isSubmitting}
                  error={errors.manufacturer_id?.message}
                  placeholder="Select manufacturer"
                  clearLabel="No manufacturer"
                  className="w-full"
                />
              </div>

              <div className="mt-4">
                <label
                  htmlFor="tag_ids"
                  className="text-sm font-medium leading-none"
                >
                  Tags
                </label>
                <AsyncPaginateSelect
                  value={selectedTags}
                  onChange={(options) => {
                    setSelectedTags(options);
                    setValue(
                      "tag_ids",
                      options.map((option) => option.value),
                    );
                  }}
                  isDisabled={isSubmitting}
                  error={errors.tag_ids && String(errors.tag_ids.message)}
                  placeholder="Add tags..."
                  isMulti
                  fetcher={catalogTagsList}
                  mapOption={(tag) => ({ value: tag.id, label: tag.name })}
                  defaultOptions
                  instanceId="tags-async-paginate"
                />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Sale</CardTitle>
              <p className="text-sm text-muted-foreground">
                Customers pay the sale price only between the two dates. Without
                both dates they pay the regular price.
              </p>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <FormField
                  label="Sale Price ($)"
                  id="price"
                  placeholder="0.00"
                  register={register("price")}
                  error={errors.price}
                  disabled={isSubmitting}
                  type="number"
                  step="0.01"
                  required
                />

                <DateTimeField
                  control={control}
                  name="sale_start"
                  id="sale_start"
                  label="Sale Start"
                  disabled={isSubmitting}
                  nullable
                />

                <DateTimeField
                  control={control}
                  name="sale_end"
                  id="sale_end"
                  label="Sale End"
                  disabled={isSubmitting}
                  nullable
                />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Pricing & Inventory</CardTitle>
              <p className="text-sm text-muted-foreground">
                Set the regular price and stock information
              </p>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <FormField
                  label="Regular Price ($)"
                  id="original_price"
                  placeholder="0.00"
                  register={register("original_price")}
                  error={errors.original_price}
                  disabled={isSubmitting}
                  type="number"
                  step="0.01"
                  required
                />
                <FormField
                  label="Stock Quantity"
                  id="stock_quantity"
                  placeholder="0"
                  register={register("stock_quantity", { valueAsNumber: true })}
                  error={errors.stock_quantity}
                  disabled={isSubmitting}
                  type="number"
                />
                <FormField
                  label="SKU"
                  id="sku"
                  placeholder="Enter SKU"
                  register={register("sku")}
                  error={errors.sku}
                  disabled={isSubmitting}
                  required
                />
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="flex flex-col gap-6 w-full lg:w-[340px] xl:w-[400px]">
          <Card>
            <CardHeader>
              <CardTitle>Product Status</CardTitle>
            </CardHeader>
            <CardContent>
              <SwitchField
                id="is_visible"
                label="Active Product"
                description="Inactive products won't be visible to customers"
                checked={watch("is_visible") || false}
                onCheckedChange={(value) => setValue("is_visible", value)}
                disabled={isSubmitting}
              />
            </CardContent>
          </Card>

          {initialData?.id && (
            <Card>
              <CardHeader>
                <CardTitle>Product Images</CardTitle>
                <p className="text-sm text-muted-foreground">
                  Upload product images
                </p>
              </CardHeader>
              <CardContent>
                <ProductImageUpload
                  productId={initialData.id}
                  disabled={isSubmitting}
                />
              </CardContent>
            </Card>
          )}
        </div>
      </div>

      <div className="flex justify-end gap-2 mt-8">
        <Button
          type="button"
          variant="outline"
          onClick={onCancel}
          disabled={isSubmitting}
        >
          Cancel
        </Button>
        <FormSubmitButton
          isSubmitting={isSubmitting}
          submitButtonText={submitButtonText}
        />
      </div>
    </form>
  );
}
