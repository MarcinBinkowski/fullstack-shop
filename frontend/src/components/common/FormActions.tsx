import { Button } from "@/components/ui/button";
import { FormSubmitButton } from "@/components/common/FormSubmitButton";

interface FormActionsProps {
  submitButtonText: string;
  isSubmitting?: boolean;
  onCancel: () => void;
}

export function FormActions({
  submitButtonText,
  isSubmitting,
  onCancel,
}: FormActionsProps) {
  return (
    <div className="flex justify-end gap-2 pt-4">
      <Button
        type="button"
        variant="outline"
        onClick={onCancel}
        disabled={isSubmitting}
      >
        Cancel
      </Button>
      <FormSubmitButton
        isSubmitting={isSubmitting}
        submitButtonText={submitButtonText}
      />
    </div>
  );
}
