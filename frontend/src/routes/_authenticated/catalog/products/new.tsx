import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogProductsCreate } from "@/api/generated/shop/catalog/catalog";
import { CatalogProductsCreateBody } from "@/api/generated/shop/catalog/catalog.zod";
import { ProductForm } from "@/components/products/ProductForm";

function NewProductPage() {
  const navigate = useNavigate();
  const createMutation = useCatalogProductsCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Product created successfully");
        navigate({ to: "/catalog/products" });
      },
    },
  });

  return (
    <ProductForm
      onSubmit={(data) =>
        createMutation.mutate({ data: CatalogProductsCreateBody.parse(data) })
      }
      submitButtonText="Create Product"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/products" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/products/new")({
  component: NewProductPage,
});
