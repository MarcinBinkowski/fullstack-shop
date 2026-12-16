import { FormField } from "@/components/common/FormField";
import { CheckboxField } from "@/components/common/CheckboxField";
import { FormSelect } from "@/components/common/FormSelect";
import { FormActions } from "@/components/common/FormActions";
import { useGeographicCountriesList } from "@/api/generated/shop/geographic/geographic";
import {
  ProfileAddressesCreateBody,
  ProfileAddressesUpdateBody,
} from "@/api/generated/shop/profile/profile.zod";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { FormLayout } from "@/components/common/FormLayout";
import type { Address } from "@/api/generated/shop/schemas";
import { z } from "zod";
import { isFieldRequired } from "@/utils/zod";

type AddressCreateData = z.infer<typeof ProfileAddressesCreateBody>;
type AddressUpdateData = z.infer<typeof ProfileAddressesUpdateBody>;
type AddressFormData = AddressCreateData | AddressUpdateData;

interface AddressFormProps {
  title: string;
  description: string;
  initialData?: Address;
  onSubmit: (data: AddressFormData) => void | Promise<void>;
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function AddressForm({
  title,
  description,
  initialData,
  onSubmit,
  submitButtonText,
  isSubmitting,
  onCancel,
}: AddressFormProps) {
  const isEditMode = !!initialData;
  const schema = isEditMode
    ? ProfileAddressesUpdateBody
    : ProfileAddressesCreateBody;

  const form = useForm<AddressFormData>({
    resolver: zodResolver(schema),
    defaultValues: initialData,
  });

  const handleSubmit = form.handleSubmit(async (data: AddressFormData) => {
    await onSubmit(data);
  });

  const { data: defaultCountries } = useGeographicCountriesList();

  return (
    <FormLayout
      title={title}
      description={description}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            label="Street Address"
            id="address"
            placeholder="123 Main St, Apt 4B"
            register={form.register("address")}
            error={form.formState.errors.address}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "address")}
          />

          <FormField
            label="City"
            id="city"
            placeholder="New York"
            register={form.register("city")}
            error={form.formState.errors.city}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "city")}
          />

          <FormField
            label="Postal Code"
            id="postal_code"
            placeholder="10001"
            register={form.register("postal_code")}
            error={form.formState.errors.postal_code}
            disabled={isSubmitting}
            required={isFieldRequired(schema, "postal_code")}
          />

            <FormSelect
              label="Country"
              value={form.watch("country")}
              onValueChange={(value) => form.setValue("country", value as number, { shouldValidate: true })}
              options={defaultCountries?.map((country) => ({
                value: country.id,
                label: country.name,
              })) || []}
              disabled={isSubmitting}
              error={form.formState.errors.country?.message}
              required={isFieldRequired(schema, "country")}
              placeholder="Select a country"
            />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            label="Label"
            id="label"
            placeholder="Home, Office, etc."
            register={form.register("label")}
            error={form.formState.errors.label}
            disabled={isSubmitting}
          />
        </div>

        <CheckboxField
          id="is_default"
          label="Set as default address"
          checked={form.watch("is_default") || false}
          onCheckedChange={(value) => form.setValue("is_default", value)}
          error={form.formState.errors.is_default}
          disabled={isSubmitting}
        />

        <FormActions
          isSubmitting={isSubmitting}
          submitButtonText={submitButtonText}
          onCancel={onCancel}
        />
      </form>
    </FormLayout>
  );
}
