import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutCouponsRetrieve, useCheckoutCouponsUpdate } from "@/api/generated/shop/checkout/checkout";
import { CouponForm } from "@/components/coupons/CouponForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditCouponPage() {
  const navigate = useNavigate();
  const { couponId } = Route.useParams();
  const id = Number(couponId);

  const { data: record, isLoading, refetch } = useCheckoutCouponsRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCheckoutCouponsUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Coupon updated successfully");
        navigate({ to: "/checkout/coupons" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="coupon" />;
  if (!record) return <RecordLoadError label="coupon" onRetry={refetch} />;

  return (
    <CouponForm
      key={formKey}
      title="Edit Coupon"
      description="Update coupon details"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Coupon"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/checkout/coupons" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/coupons/$couponId/edit")({
  component: EditCouponPage,
});
