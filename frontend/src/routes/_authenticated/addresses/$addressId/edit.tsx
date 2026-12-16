import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useProfileAddressesRetrieve, useProfileAddressesUpdate } from "@/api/generated/shop/profile/profile";
import { AddressForm } from "@/components/addresses/AddressForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditAddressPage() {
  const navigate = useNavigate();
  const { addressId } = Route.useParams();
  const id = Number(addressId);

  const { data: record, isLoading, refetch } = useProfileAddressesRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useProfileAddressesUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Address updated successfully");
        navigate({ to: "/addresses" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="address" />;
  if (!record) return <RecordLoadError label="address" onRetry={refetch} />;

  return (
    <AddressForm
      key={formKey}
      title="Edit Address"
      description="Update address information"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Address"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/addresses" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/addresses/$addressId/edit")({
  component: EditAddressPage,
});
