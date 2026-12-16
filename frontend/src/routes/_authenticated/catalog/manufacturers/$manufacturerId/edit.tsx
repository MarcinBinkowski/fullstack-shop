import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogManufacturersRetrieve, useCatalogManufacturersUpdate } from "@/api/generated/shop/catalog/catalog";
import { ManufacturerForm } from "@/components/manufacturers/ManufacturerForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditManufacturerPage() {
  const navigate = useNavigate();
  const { manufacturerId } = Route.useParams();
  const id = Number(manufacturerId);

  const { data: record, isLoading, refetch } = useCatalogManufacturersRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCatalogManufacturersUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Manufacturer updated successfully");
        navigate({ to: "/catalog/manufacturers" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="manufacturer" />;
  if (!record) return <RecordLoadError label="manufacturer" onRetry={refetch} />;

  return (
    <ManufacturerForm
      key={formKey}
      title="Edit Manufacturer"
      description="Update manufacturer information"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Manufacturer"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/manufacturers" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/manufacturers/$manufacturerId/edit")({
  component: EditManufacturerPage,
});
