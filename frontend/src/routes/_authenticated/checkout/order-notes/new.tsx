import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutOrderNotesCreate } from "@/api/generated/shop/checkout/checkout";
import { OrderProcessingNoteForm } from "@/components/order-notes/OrderProcessingNoteForm";

function NewOrderNotePage() {
  const navigate = useNavigate();
  const createMutation = useCheckoutOrderNotesCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Created successfully");
        navigate({ to: "/checkout/order-notes" });
      },
    },
  });

  return (
    <OrderProcessingNoteForm
      title="New Order Note"
      description="Create a new processing note"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/checkout/order-notes" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/order-notes/new")({
  component: NewOrderNotePage,
});
