import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutShipmentsRetrieve, useCheckoutShipmentsPartialUpdate } from "@/api/generated/shop/checkout/checkout";
import { ShipmentForm } from "@/components/shipments/ShipmentForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditShipmentPage() {
  const navigate = useNavigate();
  const { shipmentId } = Route.useParams();
  const id = Number(shipmentId);

  const { data: record, isLoading, refetch } = useCheckoutShipmentsRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCheckoutShipmentsPartialUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Shipment updated successfully");
        navigate({ to: "/checkout/shipments" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="shipment" />;
  if (!record) return <RecordLoadError label="shipment" onRetry={refetch} />;

  return (
    <ShipmentForm
      key={formKey}
      title="Edit Shipment"
      description={`Edit shipment #${record.id}`}
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Shipment"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/checkout/shipments" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/shipments/$shipmentId/edit")({
  component: EditShipmentPage,
});
