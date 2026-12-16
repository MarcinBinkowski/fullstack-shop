import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogManufacturersCreate } from "@/api/generated/shop/catalog/catalog";
import { ManufacturerForm } from "@/components/manufacturers/ManufacturerForm";

function NewManufacturerPage() {
  const navigate = useNavigate();
  const createMutation = useCatalogManufacturersCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Manufacturer created successfully");
        navigate({ to: "/catalog/manufacturers" });
      },
    },
  });

  return (
    <ManufacturerForm
      title="Create New Manufacturer"
      description="Add a new manufacturer to the system"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create Manufacturer"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/manufacturers" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/manufacturers/new")({
  component: NewManufacturerPage,
});
