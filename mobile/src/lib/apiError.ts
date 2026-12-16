import { isAxiosError } from "axios";

export interface UnavailableItem {
  product_name: string;
  requested_quantity: number;
  available_stock: number;
}

interface ApiErrorBody {
  code?: string;
  detail?: unknown;
  error?: unknown;
  unavailable_items?: UnavailableItem[];
}

export interface ApiError {
  status: number | undefined;
  code: string | undefined;
  message: string;
  unavailableItems: UnavailableItem[];
}

/** The first message in a `{field: [message]}` answer, named after its field. */
function readFieldMessage(data: unknown): string | undefined {
  if (typeof data === "string") return data || undefined;
  if (typeof data !== "object" || data === null) return undefined;
  for (const [field, value] of Object.entries(data)) {
    const message = readFieldMessage(value);
    if (!message) continue;
    if (Array.isArray(data) || ["detail", "non_field_errors"].includes(field)) {
      return message;
    }
    const label = field.replace(/_ids?$/, "").replace(/_/g, " ");
    return `${label.charAt(0).toUpperCase()}${label.slice(1)}: ${message}`;
  }
  return undefined;
}

export function readApiError(error: unknown, fallback: string): ApiError {
  const response = isAxiosError<ApiErrorBody>(error) ? error.response : undefined;
  const body =
    typeof response?.data === "object" && response.data !== null ? response.data : {};
  const text =
    [body.error, body.detail].find(
      (value): value is string => typeof value === "string" && value !== "",
    ) ?? (response?.status === 400 ? readFieldMessage(response.data) : undefined);
  const isServerFault = response !== undefined && response.status >= 500 && !body.code;
  return {
    status: response?.status,
    code: body.code,
    message: isServerFault ? fallback : (text ?? fallback),
    unavailableItems: body.unavailable_items ?? [],
  };
}
