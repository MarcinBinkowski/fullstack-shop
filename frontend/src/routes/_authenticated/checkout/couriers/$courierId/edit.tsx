import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutCouriersRetrieve, useCheckoutCouriersUpdate } from "@/api/generated/shop/checkout/checkout";
import { CourierForm } from "@/components/couriers/CourierForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditCourierPage() {
  const navigate = useNavigate();
  const { courierId } = Route.useParams();
  const id = Number(courierId);

  const { data: record, isLoading, refetch } = useCheckoutCouriersRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCheckoutCouriersUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Courier updated successfully");
        navigate({ to: "/checkout/couriers" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="courier" />;
  if (!record) return <RecordLoadError label="courier" onRetry={refetch} />;

  return (
    <CourierForm
      key={formKey}
      title="Edit Courier"
      description="Update courier information"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Courier"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/checkout/couriers" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/couriers/$courierId/edit")({
  component: EditCourierPage,
});
