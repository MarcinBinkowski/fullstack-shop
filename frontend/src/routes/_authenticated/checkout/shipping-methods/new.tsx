import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutShippingMethodsCreate } from "@/api/generated/shop/checkout/checkout";
import { ShippingMethodForm } from "@/components/shipping-methods/ShippingMethodForm";

function NewShippingMethodPage() {
  const navigate = useNavigate();
  const createMutation = useCheckoutShippingMethodsCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Shipping method created");
        navigate({ to: "/checkout/shipping-methods" });
      },
    },
  });

  return (
    <ShippingMethodForm
      title="Create Shipping Method"
      description="Add a new shipping option"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/checkout/shipping-methods" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/shipping-methods/new")({
  component: NewShippingMethodPage,
});
