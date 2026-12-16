import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogProductsRetrieve, useCatalogProductsPartialUpdate } from "@/api/generated/shop/catalog/catalog";
import { ProductForm } from "@/components/products/ProductForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditProductPage() {
  const navigate = useNavigate();
  const { productId } = Route.useParams();
  const id = Number(productId);

  const { data: record, isLoading, refetch } = useCatalogProductsRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCatalogProductsPartialUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Product updated successfully");
        navigate({ to: "/catalog/products" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="product" />;
  if (!record) return <RecordLoadError label="product" onRetry={refetch} />;

  return (
    <ProductForm
      key={formKey}
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Product"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/products" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/products/$productId/edit")({
  component: EditProductPage,
});
