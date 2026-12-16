import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useCatalogCategoriesCreate } from "@/api/generated/shop/catalog/catalog";
import { CategoryForm } from "@/components/categories/CategoryForm";

function NewCategoryPage() {
  const navigate = useNavigate();
  const createMutation = useCatalogCategoriesCreate({
    mutation: {
      onSuccess: () => {
        toast.success("Category created successfully");
        navigate({ to: "/catalog/categories" });
      },
    },
  });

  return (
    <CategoryForm
      title="Create New Category"
      description="Add a new category to the catalog"
      onSubmit={(data) => createMutation.mutate({ data })}
      submitButtonText="Create Category"
      isSubmitting={createMutation.isPending}
      onCancel={() => navigate({ to: "/catalog/categories" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/catalog/categories/new")({
  component: NewCategoryPage,
});
