import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/common/Spinner";

export function RecordLoading({ label }: { label: string }) {
  return (
    <div className="flex items-center justify-center h-64">
      <div className="flex items-center space-x-2">
        <Spinner size="lg" />
        <span className="text-sm text-muted-foreground">Loading {label}...</span>
      </div>
    </div>
  );
}

interface RecordLoadErrorProps {
  label: string;
  onRetry: () => unknown;
}

export function RecordLoadError({ label, onRetry }: RecordLoadErrorProps) {
  return (
    <div className="flex flex-col items-center justify-center h-64 gap-3">
      <div className="text-center text-red-600">Failed to load {label}</div>
      <Button variant="outline" onClick={() => void onRetry()}>
        Retry
      </Button>
    </div>
  );
}
