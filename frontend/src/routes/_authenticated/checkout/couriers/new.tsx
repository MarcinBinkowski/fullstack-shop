import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutCouriersCreate } from "@/api/generated/shop/checkout/checkout";
import { CourierForm } from "@/components/couriers/CourierForm";

function NewCourierPage() {
  const navigate = useNavigate();
  const createMutation = useCheckoutCouriersCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Created successfully");
        navigate({ to: "/checkout/couriers" });
      },
    },
  });

  return (
    <CourierForm
      title="New Courier"
      description="Create a new courier"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/checkout/couriers" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/couriers/new")({
  component: NewCourierPage,
});
