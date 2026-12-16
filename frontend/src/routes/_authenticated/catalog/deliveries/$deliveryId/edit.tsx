import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogDeliveriesRetrieve, useCatalogDeliveriesUpdate } from "@/api/generated/shop/catalog/catalog";
import { ProductDeliveryForm } from "@/components/deliveries/ProductDeliveryForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditDeliveryPage() {
  const navigate = useNavigate();
  const { deliveryId } = Route.useParams();
  const id = Number(deliveryId);

  const { data: record, isLoading, refetch } = useCatalogDeliveriesRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCatalogDeliveriesUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Delivery updated successfully");
        navigate({ to: "/catalog/deliveries" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="delivery" />;
  if (!record) return <RecordLoadError label="delivery" onRetry={refetch} />;

  return (
    <ProductDeliveryForm
      key={formKey}
      title="Edit Delivery"
      description="Update delivery information"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Delivery"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/deliveries" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/deliveries/$deliveryId/edit")({
  component: EditDeliveryPage,
});
