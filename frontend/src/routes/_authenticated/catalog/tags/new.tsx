import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogTagsCreate } from "@/api/generated/shop/catalog/catalog";
import { TagForm } from "@/components/tags/TagForm";

function NewTagPage() {
  const navigate = useNavigate();
  const createMutation = useCatalogTagsCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Tag created successfully");
        navigate({ to: "/catalog/tags" });
      },
    },
  });

  return (
    <TagForm
      title="Create New Tag"
      description="Add a new tag to the catalog"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create Tag"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/tags" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/tags/new")({
  component: NewTagPage,
});
