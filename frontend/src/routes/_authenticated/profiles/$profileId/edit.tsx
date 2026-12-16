import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { useProfileProfilesRetrieve, useProfileProfilesPartialUpdate } from "@/api/generated/shop/profile/profile";
import { ProfileForm } from "@/components/profiles/ProfileForm";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { useReloadOnConflict } from "@/hooks/useReloadOnConflict";

function EditProfilePage() {
  const navigate = useNavigate();
  const { profileId } = Route.useParams();
  const id = Number(profileId);

  const { data: record, isLoading, refetch } = useProfileProfilesRetrieve(id);
  const { formKey, reloadOnConflict } = useReloadOnConflict(refetch);
  const updateMutation = useProfileProfilesPartialUpdate({
    mutation: {
      onSuccess: () => {
        toast.success("Profile updated successfully");
        navigate({ to: "/profiles" });
      },
      onError: reloadOnConflict,
    },
  });

  if (isLoading) return <RecordLoading label="profile" />;
  if (!record) return <RecordLoadError label="profile" onRetry={refetch} />;

  return (
    <ProfileForm
      key={formKey}
      title="Edit Profile"
      description="Update profile information"
      initialData={record}
      onSubmit={(data) => updateMutation.mutate({ id, data })}
      submitButtonText="Update Profile"
      isSubmitting={updateMutation.isPending}
      onCancel={() => navigate({ to: "/profiles" })}
    />
  );
}

export const Route = createFileRoute("/_authenticated/profiles/$profileId/edit")({
  component: EditProfilePage,
});
