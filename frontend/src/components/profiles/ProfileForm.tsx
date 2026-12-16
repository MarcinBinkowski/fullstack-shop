import { ProfileProfilesUpdateBody } from "@/api/generated/shop/profile/profile.zod";
import type { Profile } from "@/api/generated/shop/schemas";
import { RoleEnum } from "@/api/generated/shop/schemas/roleEnum";
import { z } from "zod";
import { useForm } from "react-hook-form";
import { changedFields } from "@/lib/changed-fields";
import { zodResolver } from "@hookform/resolvers/zod";
import { FormLayout } from "@/components/common/FormLayout";
import { FormField } from "@/components/common/FormField";
import { FormSelect } from "@/components/common/FormSelect";
import { FormActions } from "@/components/common/FormActions";
import { isFieldRequired } from "@/utils/zod";
import { isoToDateInput } from "@/lib/dates";
import { useAuthStore } from "@/stores/authStore";
import { ROLE_LABELS } from "./roles";

const profileSchema = ProfileProfilesUpdateBody;

export type ProfileUpdateData = z.infer<typeof profileSchema>;

interface ProfileFormProps {
  title: string;
  description: string;
  initialData: Profile;
  onSubmit: (data: Partial<ProfileUpdateData>) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

const roleOptions = Object.values(RoleEnum).map((role) => ({
  value: role,
  label: ROLE_LABELS[role],
}));

export function ProfileForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: ProfileFormProps) {
  const isOwnProfile = useAuthStore(
    (state) => state.profile?.id === initialData.id,
  );

  const form = useForm<ProfileUpdateData>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      first_name: initialData.first_name,
      last_name: initialData.last_name,
      date_of_birth: isoToDateInput(initialData.date_of_birth) || null,
      phone_number: initialData.phone_number,
      role: initialData.role,
    },
  });

  const { dirtyFields } = form.formState;
  const handleSubmit = form.handleSubmit(async (data) => {
    await onSubmit(changedFields(data, dirtyFields));
  });

  return (
    <FormLayout
      title={title}
      description={description}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <FormField
          label="First Name"
          id="first_name"
          placeholder="Enter first name"
          register={form.register("first_name")}
          error={form.formState.errors.first_name}
          disabled={isSubmitting}
          required={isFieldRequired(profileSchema, "first_name")}
        />

        <FormField
          label="Last Name"
          id="last_name"
          placeholder="Enter last name"
          register={form.register("last_name")}
          error={form.formState.errors.last_name}
          disabled={isSubmitting}
          required={isFieldRequired(profileSchema, "last_name")}
        />

        <FormField
          label="Date of Birth"
          id="date_of_birth"
          type="date"
          register={form.register("date_of_birth", {
            setValueAs: (v) => (v && v !== "" ? v : null),
          })}
          error={form.formState.errors.date_of_birth}
          disabled={isSubmitting}
          required={isFieldRequired(profileSchema, "date_of_birth")}
        />

        <FormField
          label="Phone Number"
          id="phone_number"
          placeholder="Enter phone number with country code"
          register={form.register("phone_number")}
          error={form.formState.errors.phone_number}
          disabled={isSubmitting}
          required={isFieldRequired(profileSchema, "phone_number")}
        />
        <p className="text-xs text-muted-foreground">
          Include country code (e.g., +1234567890)
        </p>

        <FormSelect
          label="Role"
          id="role"
          value={form.watch("role")}
          onValueChange={(value) => {
            const parsed = profileSchema.shape.role.safeParse(value);
            if (parsed.success) {
              form.setValue("role", parsed.data, { shouldDirty: true });
            }
          }}
          options={roleOptions}
          disabled={isSubmitting || isOwnProfile}
          error={form.formState.errors.role?.message}
          required
          placeholder="Select a role"
        />
        <p className="text-xs text-muted-foreground">
          {isOwnProfile
            ? "You cannot change your own role"
            : "Change the user's access level"}
        </p>

        <FormActions
          isSubmitting={isSubmitting}
          submitButtonText={submitButtonText}
          onCancel={onCancel}
        />
      </form>
    </FormLayout>
  );
}
