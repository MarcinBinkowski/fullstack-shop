import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCheckoutInvoiceTemplatesCreate } from "@/api/generated/shop/checkout/checkout";
import { InvoiceTemplateForm } from "@/components/invoice-templates/InvoiceTemplateForm";

function NewInvoiceTemplatePage() {
  const navigate = useNavigate();
  const createMutation = useCheckoutInvoiceTemplatesCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Invoice template created successfully");
        navigate({ to: "/invoice-templates" });
      },
    },
  });

  return (
    <InvoiceTemplateForm
      title="Create New Invoice Template"
      description="Add a new template for invoice generation"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create Template"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/invoice-templates" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/invoice-templates/new")({
  component: NewInvoiceTemplatePage,
});
