import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useProfileAddressesCreate } from "@/api/generated/shop/profile/profile";
import { AddressForm } from "@/components/addresses/AddressForm";

function NewAddressPage() {
  const navigate = useNavigate();
  const createMutation = useProfileAddressesCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Address created successfully");
        navigate({ to: "/addresses" });
      },
    },
  });

  return (
    <AddressForm
      title="Create New Address"
      description="Add a new address to your account"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create Address"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/addresses" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/addresses/new")({
  component: NewAddressPage,
});
