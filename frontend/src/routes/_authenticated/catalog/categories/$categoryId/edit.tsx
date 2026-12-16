import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogCategoriesRetrieve, useCatalogCategoriesUpdate } from "@/api/generated/shop/catalog/catalog";
import { CategoryForm } from "@/components/categories/CategoryForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditCategoryPage() {
  const navigate = useNavigate();
  const { categoryId } = Route.useParams();
  const id = Number(categoryId);

  const { data: record, isLoading, refetch } = useCatalogCategoriesRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useCatalogCategoriesUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Category updated successfully");
        navigate({ to: "/catalog/categories" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="category" />;
  if (!record) return <RecordLoadError label="category" onRetry={refetch} />;

  return (
    <CategoryForm
      key={formKey}
      title="Edit Category"
      description="Update category information"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Category"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/categories" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/categories/$categoryId/edit")({
  component: EditCategoryPage,
});
