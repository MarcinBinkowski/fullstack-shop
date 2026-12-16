import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogSuppliersCreate } from "@/api/generated/shop/catalog/catalog";
import { SupplierForm } from "@/components/suppliers/SupplierForm";

function NewSupplierPage() {
  const navigate = useNavigate();
  const createMutation = useCatalogSuppliersCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Created successfully");
        navigate({ to: "/catalog/suppliers" });
      },
    },
  });

  return (
    <SupplierForm
      title="New Supplier"
      description="Create a new supplier"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/suppliers" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/suppliers/new")({
  component: NewSupplierPage,
});
