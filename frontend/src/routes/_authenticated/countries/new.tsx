import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useGeographicCountriesCreate } from "@/api/generated/shop/geographic/geographic";
import { CountryForm } from "@/components/countries/CountryForm";

function NewCountryPage() {
  const navigate = useNavigate();
  const createMutation = useGeographicCountriesCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Country created successfully");
        navigate({ to: "/countries" });
      },
    },
  });

  return (
    <CountryForm
      title="Create New Country"
      description="Add a new country to the system"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create Country"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/countries" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/countries/new")({
  component: NewCountryPage,
});
