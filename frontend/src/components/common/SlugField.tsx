import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { FieldError, UseFormRegisterReturn } from "react-hook-form";

interface SlugFieldProps {
  register: UseFormRegisterReturn;
  sourceValue: string | undefined;
  onGenerate: (slug: string) => void;
  error?: FieldError;
  disabled?: boolean;
  required?: boolean;
}

export function SlugField({
  register,
  sourceValue,
  onGenerate,
  error,
  disabled,
  required = false,
}: SlugFieldProps) {
  const generateSlug = () => {
    if (!sourceValue) return;
    onGenerate(
      sourceValue
        .toLowerCase()
        .trim()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-+|-+$/g, ""),
    );
  };

  return (
    <div className="space-y-2">
      <Label htmlFor="slug">
        Slug
        {required && <span className="text-red-500 ml-1">*</span>}
      </Label>
      <div className="flex gap-2">
        <Input
          id="slug"
          {...register}
          placeholder="Enter slug"
          disabled={disabled}
          aria-required={required}
        />
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={generateSlug}
          disabled={disabled || !sourceValue}
          className="whitespace-nowrap"
        >
          Generate
        </Button>
      </div>
      {error && <p className="text-sm text-red-500">{error.message}</p>}
      <p className="text-xs text-muted-foreground">
        Only letters, numbers, hyphens, and underscores allowed
      </p>
    </div>
  );
}
