import { FormField } from "@/components/common/FormField";
import { FormLayout } from "@/components/common/FormLayout";
import { DateTimeField } from "@/components/common/DateTimeField";
import { FormActions } from "@/components/common/FormActions";
import {
  AsyncPaginateSelect,
  type OptionType,
} from "@/components/common/AsyncPaginateSelect";
import { z } from "zod";
import type { ProductDelivery } from "@/api/generated/shop/schemas";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { isFieldRequired } from "@/utils/zod";
import {
  CatalogDeliveriesCreateBody,
  CatalogDeliveriesUpdateBody,
} from "@/api/generated/shop/catalog/catalog.zod";
import {
  catalogProductsList,
  catalogSuppliersList,
} from "@/api/generated/shop/catalog/catalog";

export type ProductDeliveryCreateData = z.infer<
  typeof CatalogDeliveriesCreateBody
>;
export type ProductDeliveryUpdateData = z.infer<
  typeof CatalogDeliveriesUpdateBody
>;
export type ProductDeliveryFormData =
  | ProductDeliveryCreateData
  | ProductDeliveryUpdateData;

interface ProductDeliveryFormProps {
  title: string;
  description: string;
  initialData?: ProductDelivery;
  onSubmit: (data: ProductDeliveryFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function ProductDeliveryForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: ProductDeliveryFormProps) {
  const isEditMode = !!initialData;
  const schema = isEditMode
    ? CatalogDeliveriesUpdateBody
    : CatalogDeliveriesCreateBody;

  const suppliersFetcher = ({
    search,
    page,
  }: {
    search: string;
    page: number;
  }) =>
    catalogSuppliersList({
      search: search.trim() || undefined,
      page,
      page_size: 20,
    });

  const productsFetcher = async ({
    search,
    page,
  }: {
    search: string;
    page: number;
  }) => {
    const response = await catalogProductsList({
      search: search.trim() || undefined,
      page,
      page_size: 20,
    });
    return response;
  };

  const form = useForm<ProductDeliveryFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData
      ? {
          supplier: initialData.supplier,
          product: initialData.product,
          quantity: initialData.quantity,
          delivery_date: initialData.delivery_date,
          cost_per_unit: initialData.cost_per_unit,
        }
      : undefined,
  });

  const [selectedProduct, setSelectedProduct] = useState<OptionType | null>(
    initialData
      ? { value: initialData.product, label: initialData.product_name }
      : null,
  );
  const [selectedSupplier, setSelectedSupplier] = useState<OptionType | null>(
    initialData
      ? { value: initialData.supplier, label: initialData.supplier_name }
      : null,
  );

  const handleSubmit = form.handleSubmit(
    async (data: ProductDeliveryFormData) => {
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
          <div className="space-y-2">
            <label htmlFor="supplier" className="text-sm font-medium">
              Supplier{" "}
              {isFieldRequired(schema, "supplier") && (
                <span className="text-red-500">*</span>
              )}
            </label>
            <AsyncPaginateSelect
              value={selectedSupplier}
              onChange={(option) => {
                setSelectedSupplier(option);
                if (option) {
                  form.setValue("supplier", option.value, { shouldValidate: true });
                }
              }}
              isDisabled={isSubmitting}
              error={form.formState.errors.supplier?.message}
              placeholder="Select a supplier..."
              fetcher={suppliersFetcher}
              mapOption={(supplier) => ({
                value: supplier.id,
                label: supplier.name,
              })}
              defaultOptions
              instanceId="supplier-async-paginate"
            />
          </div>

          <div className="space-y-2">
            <label htmlFor="product" className="text-sm font-medium">
              Product{" "}
              {isFieldRequired(schema, "product") && (
                <span className="text-red-500">*</span>
              )}
            </label>
            <AsyncPaginateSelect
              value={selectedProduct}
              onChange={(option) => {
                setSelectedProduct(option);
                if (option) {
                  form.setValue("product", option.value, { shouldValidate: true });
                }
              }}
              isDisabled={isSubmitting}
              error={form.formState.errors.product?.message}
              placeholder="Select a product..."
              fetcher={productsFetcher}
              mapOption={(product) => ({
                value: product.id,
                label: `${product.name} (${product.sku})`,
              })}
              defaultOptions
              instanceId="product-async-paginate"
            />
          </div>

          <FormField
            label="Quantity"
            id="quantity"
            type="number"
            register={form.register("quantity", {
              setValueAs: (v) =>
                v == null || v === "" ? undefined : Number(v),
            })}
            error={form.formState.errors.quantity}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "quantity")}
          />

          <DateTimeField
            control={form.control}
            name="delivery_date"
            id="delivery_date"
            label="Delivery Date"
            disabled={isSubmitting}
            required={isFieldRequired(schema, "delivery_date")}
          />

          <FormField
            label="Cost per Unit"
            id="cost_per_unit"
            register={form.register("cost_per_unit", {
              setValueAs: (v) => (v == null ? "" : String(v)),
            })}
            error={form.formState.errors.cost_per_unit}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "cost_per_unit")}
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
