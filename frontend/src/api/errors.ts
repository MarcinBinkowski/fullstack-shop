import axios from "axios";
import { formatLabel } from "@/lib/labels";

const FORM_MESSAGE = "Please check the form and try again.";
const GENERIC_MESSAGE = "Something went wrong. Please try again later.";
const NETWORK_MESSAGE = "Cannot reach the server. Check your connection.";

function readText(value: unknown): string | null {
  return typeof value === "string" && value.trim() !== "" ? value : null;
}

function readAllauthMessage(data: unknown): string | null {
  if (typeof data !== "object" || data === null || !("errors" in data)) {
    return null;
  }
  const errors: unknown = data.errors;
  if (!Array.isArray(errors) || errors.length === 0) return null;
  const first: unknown = errors[0];
  if (typeof first !== "object" || first === null || !("message" in first)) {
    return null;
  }
  return readText(first.message);
}

function labelOf(field: string): string {
  if (field === "detail" || field === "non_field_errors") return "";
  if (field === "sku") return "SKU: ";
  return `${formatLabel(field.replace(/_ids?$/, ""))}: `;
}

/** The first message in a `{field: [message]}` answer, named after its field. */
function readFieldMessage(data: unknown): string | null {
  const text = readText(data);
  if (text) return text;
  if (typeof data !== "object" || data === null) return null;
  for (const [field, value] of Object.entries(data)) {
    const message = readFieldMessage(value);
    if (message) return Array.isArray(data) ? message : labelOf(field) + message;
  }
  return null;
}

function readServerMessage(data: unknown): string | null {
  if (typeof data !== "object" || data === null) return null;
  const detail = "detail" in data ? readText(data.detail) : null;
  if (detail) return detail;
  const error = "error" in data ? readText(data.error) : null;
  return error ?? readAllauthMessage(data) ?? readFieldMessage(data);
}

export function describeApiError(error: unknown): string {
  if (!axios.isAxiosError(error)) return GENERIC_MESSAGE;
  const response = error.response;
  if (!response) return NETWORK_MESSAGE;

  switch (response.status) {
    case 400:
    case 409:
    case 422:
      return readServerMessage(response.data) ?? FORM_MESSAGE;
    case 403:
      return "You do not have permission to do this.";
    case 404:
      return "Not found.";
    case 429:
      return "Too many requests. Please wait a moment and try again.";
    default:
      return GENERIC_MESSAGE;
  }
}

export function isConflict(error: unknown): boolean {
  return axios.isAxiosError(error) && error.response?.status === 409;
}
