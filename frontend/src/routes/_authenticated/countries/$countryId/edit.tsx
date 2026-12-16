import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useGeographicCountriesRetrieve, useGeographicCountriesUpdate } from "@/api/generated/shop/geographic/geographic";
import { CountryForm } from "@/components/countries/CountryForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditCountryPage() {
  const navigate = useNavigate();
  const { countryId } = Route.useParams();
  const id = Number(countryId);

  const { data: record, isLoading, refetch } = useGeographicCountriesRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useGeographicCountriesUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Country updated successfully");
        navigate({ to: "/countries" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="country" />;
  if (!record) return <RecordLoadError label="country" onRetry={refetch} />;

  return (
    <CountryForm
      key={formKey}
      title="Edit Country"
      description="Update country information"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Country"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/countries" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/countries/$countryId/edit")({
  component: EditCountryPage,
});
