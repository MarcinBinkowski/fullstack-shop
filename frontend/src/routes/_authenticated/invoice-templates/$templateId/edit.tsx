import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutInvoiceTemplatesRetrieve, useCheckoutInvoiceTemplatesUpdate } from "@/api/generated/shop/checkout/checkout";
import { InvoiceTemplateForm } from "@/components/invoice-templates/InvoiceTemplateForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditInvoiceTemplatePage() {
  const navigate = useNavigate();
  const { templateId } = Route.useParams();
  const id = Number(templateId);

  const { data: record, isLoading, refetch } = useCheckoutInvoiceTemplatesRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCheckoutInvoiceTemplatesUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Invoice template updated successfully");
        navigate({ to: "/invoice-templates" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="template" />;
  if (!record) return <RecordLoadError label="template" onRetry={refetch} />;

  return (
    <InvoiceTemplateForm
      key={formKey}
      title="Edit Invoice Template"
      description="Update template information and content"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Template"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/invoice-templates" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/invoice-templates/$templateId/edit")({
  component: EditInvoiceTemplatePage,
});
