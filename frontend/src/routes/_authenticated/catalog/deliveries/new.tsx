import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogDeliveriesCreate } from "@/api/generated/shop/catalog/catalog";
import { ProductDeliveryForm } from "@/components/deliveries/ProductDeliveryForm";

function NewDeliveryPage() {
  const navigate = useNavigate();
  const createMutation = useCatalogDeliveriesCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Created successfully");
        navigate({ to: "/catalog/deliveries" });
      },
    },
  });

  return (
    <ProductDeliveryForm
      title="New Delivery"
      description="Record a product delivery"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/deliveries" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/deliveries/new")({
  component: NewDeliveryPage,
});
