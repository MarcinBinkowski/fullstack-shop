import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

const CLEAR_VALUE = "__none__";

interface SelectOption {
  value: string | number;
  label: string;
}

interface FormSelectProps {
  label: string;
  value?: string | number | null;
  onValueChange: (value: string | number | null) => void;
  options: SelectOption[];
  disabled?: boolean;
  error?: string;
  required?: boolean;
  placeholder?: string;
  className?: string;
  id?: string;
  isLoading?: boolean;
  clearLabel?: string;
}

export function FormSelect({
  label,
  value,
  onValueChange,
  options,
  disabled = false,
  error,
  required = false,
  placeholder = "Select an option",
  className = "",
  id,
  isLoading = false,
  clearLabel,
}: FormSelectProps) {
  const fieldId = id || label.toLowerCase().replace(/\s+/g, "-");

  return (
    <div className={`space-y-2 ${className}`}>
      <label htmlFor={fieldId} className="text-sm font-medium">
        {label}{" "}
        {required && <span className="text-red-500">*</span>}
      </label>
      <Select
        value={value?.toString() || ""}
        onValueChange={(next) => {
          if (!next || next === CLEAR_VALUE) return onValueChange(null);
          onValueChange(Number.isNaN(Number(next)) ? next : Number(next));
        }}
        disabled={disabled || isLoading}
      >
        <SelectTrigger>
          <SelectValue placeholder={isLoading ? "Loading..." : placeholder} />
        </SelectTrigger>
        <SelectContent>
          {clearLabel && <SelectItem value={CLEAR_VALUE}>{clearLabel}</SelectItem>}
          {options.map((option) => (
            <SelectItem key={option.value} value={option.value.toString()}>
              {option.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      {error && (
        <p className="text-sm text-red-600">
          {error}
        </p>
      )}
    </div>
  );
}
