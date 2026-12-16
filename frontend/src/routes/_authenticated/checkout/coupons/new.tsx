import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutCouponsCreate } from "@/api/generated/shop/checkout/checkout";
import { CouponForm } from "@/components/coupons/CouponForm";

function NewCouponPage() {
  const navigate = useNavigate();
  const createMutation = useCheckoutCouponsCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Coupon created successfully");
        navigate({ to: "/checkout/coupons" });
      },
    },
  });

  return (
    <CouponForm
      title="Create Coupon"
      description="Add a new discount coupon to the system"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create Coupon"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/checkout/coupons" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/coupons/new")({
  component: NewCouponPage,
});
