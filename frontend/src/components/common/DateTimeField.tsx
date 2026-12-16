import {
  Controller,
  type Control,
  type FieldPath,
  type FieldValues,
} from "react-hook-form";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { datetimeLocalToIso, isoToDatetimeLocal } from "@/lib/dates";

interface DateTimeFieldProps<T extends FieldValues> {
  control: Control<T>;
  name: FieldPath<T>;
  label: string;
  id: string;
  disabled?: boolean;
  required?: boolean;
  nullable?: boolean;
}

export function DateTimeField<T extends FieldValues>({
  control,
  name,
  label,
  id,
  disabled,
  required = false,
  nullable = false,
}: DateTimeFieldProps<T>) {
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState }) => (
        <div className="space-y-2">
          <Label htmlFor={id}>
            {label}
            {required && <span className="text-red-500 ml-1">*</span>}
          </Label>
          <Input
            id={id}
            type="datetime-local"
            ref={field.ref}
            onBlur={field.onBlur}
            value={isoToDatetimeLocal(
              typeof field.value === "string" ? field.value : null,
            )}
            onChange={(event) =>
              field.onChange(
                datetimeLocalToIso(event.target.value) ?? (nullable ? null : ""),
              )
            }
            disabled={disabled}
          />
          {fieldState.error && (
            <p className="text-sm text-red-500">
              {String(fieldState.error.message)}
            </p>
          )}
        </div>
      )}
    />
  );
}
