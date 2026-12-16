import { z } from "zod";

function isEmpty(value: unknown): boolean {
  return value === undefined || value === null || value === "";
}

/** The server's own patterns, as they appear in the generated checks. */
const PATTERN_MESSAGES: Record<string, string> = {
  "/^(?=(?:\\D*\\d){6})\\+?[\\d\\s\\-()]+$/":
    "Enter a phone number with at least 6 digits, such as +48 123 456 789.",
  "/^[A-Z]{2}$/": "Use two capital letters, such as PL.",
  "/^[-a-zA-Z0-9_]+$/": "Use only letters, numbers, hyphens and underscores.",
};

function formatMessage(format: string, pattern: string | undefined): string {
  if (format === "decimal") {
    return "Enter an amount with up to 2 decimal places, such as 12.50.";
  }
  if (format === "email") return "Enter a valid email address.";
  return PATTERN_MESSAGES[pattern ?? ""] ?? "This is not in the right format.";
}

/** Gives the generated form checks messages that people can act on. */
export function installValidationMessages(): void {
  z.config({
    customError: (issue) => {
      if (isEmpty(issue.input)) return "This field is required.";
      switch (issue.code) {
        case "invalid_type":
          return issue.expected === "number" || issue.expected === "int"
            ? "Enter a number."
            : undefined;
        case "invalid_format":
          return formatMessage(issue.format, issue.pattern);
        case "invalid_union":
          // An optional text accepts its own format or nothing. Explain the format.
          return issue.errors[0]?.[0]?.message;
        case "too_big":
          return issue.origin === "string"
            ? `Use at most ${issue.maximum} characters.`
            : `Enter ${issue.maximum} or less.`;
        case "too_small":
          return issue.origin === "string"
            ? `Use at least ${issue.minimum} characters.`
            : `Enter ${issue.minimum} or more.`;
        default:
          return undefined;
      }
    },
  });
}
