import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutShippingMethodsRetrieve, useCheckoutShippingMethodsUpdate } from "@/api/generated/shop/checkout/checkout";
import { ShippingMethodForm } from "@/components/shipping-methods/ShippingMethodForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditShippingMethodPage() {
  const navigate = useNavigate();
  const { methodId } = Route.useParams();
  const id = Number(methodId);

  const { data: record, isLoading, refetch } = useCheckoutShippingMethodsRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCheckoutShippingMethodsUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Shipping method updated");
        navigate({ to: "/checkout/shipping-methods" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="shipping method" />;
  if (!record) return <RecordLoadError label="shipping method" onRetry={refetch} />;

  return (
    <ShippingMethodForm
      key={formKey}
      title="Edit Shipping Method"
      description="Update shipping option"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/checkout/shipping-methods" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/shipping-methods/$methodId/edit")({
  component: EditShippingMethodPage,
});
