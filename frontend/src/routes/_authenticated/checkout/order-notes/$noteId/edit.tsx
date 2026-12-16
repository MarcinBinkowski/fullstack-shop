import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutOrderNotesRetrieve, useCheckoutOrderNotesUpdate } from "@/api/generated/shop/checkout/checkout";
import { OrderProcessingNoteForm } from "@/components/order-notes/OrderProcessingNoteForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditOrderNotePage() {
  const navigate = useNavigate();
  const { noteId } = Route.useParams();
  const id = Number(noteId);

  const { data: record, isLoading, refetch } = useCheckoutOrderNotesRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCheckoutOrderNotesUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Note updated successfully");
        navigate({ to: "/checkout/order-notes" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="note" />;
  if (!record) return <RecordLoadError label="note" onRetry={refetch} />;

  return (
    <OrderProcessingNoteForm
      key={formKey}
      title="Edit Order Note"
      description="Update processing note"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Note"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/checkout/order-notes" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/checkout/order-notes/$noteId/edit")({
  component: EditOrderNotePage,
});
