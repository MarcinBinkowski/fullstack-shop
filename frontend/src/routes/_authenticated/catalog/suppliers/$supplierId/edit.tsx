import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogSuppliersRetrieve, useCatalogSuppliersUpdate } from "@/api/generated/shop/catalog/catalog";
import { SupplierForm } from "@/components/suppliers/SupplierForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditSupplierPage() {
  const navigate = useNavigate();
  const { supplierId } = Route.useParams();
  const id = Number(supplierId);

  const { data: record, isLoading, refetch } = useCatalogSuppliersRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCatalogSuppliersUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Supplier updated successfully");
        navigate({ to: "/catalog/suppliers" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="supplier" />;
  if (!record) return <RecordLoadError label="supplier" onRetry={refetch} />;

  return (
    <SupplierForm
      key={formKey}
      title="Edit Supplier"
      description="Update supplier information"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Supplier"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/suppliers" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/suppliers/$supplierId/edit")({
  component: EditSupplierPage,
});
