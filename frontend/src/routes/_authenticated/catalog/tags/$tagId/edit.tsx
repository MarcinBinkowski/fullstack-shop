import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogTagsRetrieve, useCatalogTagsUpdate } from "@/api/generated/shop/catalog/catalog";
import { TagForm } from "@/components/tags/TagForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditTagPage() {
  const navigate = useNavigate();
  const { tagId } = Route.useParams();
  const id = Number(tagId);

  const { data: record, isLoading, refetch } = useCatalogTagsRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCatalogTagsUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Tag updated successfully");
        navigate({ to: "/catalog/tags" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="tag" />;
  if (!record) return <RecordLoadError label="tag" onRetry={refetch} />;

  return (
    <TagForm
      key={formKey}
      title="Edit Tag"
      description="Update tag information"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Tag"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/tags" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/tags/$tagId/edit")({
  component: EditTagPage,
});
