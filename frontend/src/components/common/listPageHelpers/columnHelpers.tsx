import type { MRT_ColumnDef, MRT_RowData } from "material-react-table";
import { formatLabel } from "@/lib/labels";
import { formatMoney } from "@/lib/money";

export function createBooleanColumn<T extends MRT_RowData = MRT_RowData>(
  accessorKey: string,
  header: string,
  options?: {
    trueText?: string;
    falseText?: string;
  },
): MRT_ColumnDef<T> {
  const { trueText = "Yes", falseText = "No" } = options || {};

  return {
    accessorKey,
    header,
    Cell: ({ cell }) => {
      const value = cell.getValue();
      return value ? trueText : falseText;
    },
  };
}

export function createPriceColumn<T extends MRT_RowData = MRT_RowData>(
  accessorKey: string,
  header: string,
): MRT_ColumnDef<T> {
  return {
    accessorKey,
    header,
    Cell: ({ cell }) => {
      const value = cell.getValue<string | number | null | undefined>();
      return formatMoney(value);
    },
  };
}

export function createDateColumn<T extends MRT_RowData = MRT_RowData>(
  accessorKey: string,
  header: string,
  options: {
    enableSorting?: boolean;
  } = {},
): MRT_ColumnDef<T> {
  return {
    accessorKey,
    header,
    enableSorting: options.enableSorting ?? true,
    Cell: ({ cell }) => {
      const date = cell.getValue();
      if (!date || typeof date !== "string") return "N/A";

      const parsed = Date.parse(date);
      if (isNaN(parsed)) return "N/A";

      const dateObj = new Date(parsed);

      const year = dateObj.getFullYear();
      const month = String(dateObj.getMonth() + 1).padStart(2, "0");
      const day = String(dateObj.getDate()).padStart(2, "0");

      return `${year}-${month}-${day}`;
    },
  };
}

export function createTruncatedTextColumn<T extends MRT_RowData = MRT_RowData>(
  accessorKey: string,
  header: string,
  options?: {
    maxLength?: number;
    emptyText?: string;
  },
): MRT_ColumnDef<T> {
  const { maxLength = 80, emptyText = "" } = options || {};

  return {
    accessorKey,
    header,
    Cell: ({ cell }) => {
      const value = cell.getValue();
      if (!value) return emptyText;
      const text = String(value);
      return text.length > maxLength ? `${text.slice(0, maxLength)}...` : text;
    },
  };
}

export function createPercentageColumn<T extends MRT_RowData = MRT_RowData>(
  accessorKey: string,
  header: string,
): MRT_ColumnDef<T> {
  return {
    accessorKey,
    header,
    Cell: ({ cell }) => {
      const value = cell.getValue();
      if (!value) return "";
      return `${value}%`;
    },
  };
}

export function createStatusColumn<T extends MRT_RowData = MRT_RowData>(
  accessorKey: string,
  header: string,
  options?: {
    emptyText?: string;
  },
): MRT_ColumnDef<T> {
  const { emptyText = "N/A" } = options || {};

  return {
    accessorKey,
    header,
    Cell: ({ cell }) => {
      const status = cell.getValue() as string;
      return status ? formatLabel(status) : emptyText;
    },
  };
}

export function createImageColumn<T extends MRT_RowData = MRT_RowData>(
  accessorKey: string,
  header: string,
  options?: {
    width?: number;
    height?: number;
    borderRadius?: number;
    alt?: string;
    fallback?: string | null;
  },
): MRT_ColumnDef<T> {
  const {
    width = 40,
    height = 40,
    borderRadius = 4,
    alt = "Image",
    fallback = null,
  } = options || {};

  return {
    accessorKey,
    header,
    Cell: ({ cell }) => {
      const url = cell.getValue() as string | null | undefined;

      if (!url) return fallback;

      return (
        <img
          src={url}
          alt={alt}
          style={{
            width,
            height,
            objectFit: "cover" as const,
            borderRadius,
            border: "1px solid #e0e0e0",
          }}
        />
      );
    },
  };
}

export function createRelationColumn<T extends MRT_RowData = MRT_RowData>(
  accessorKey: string,
  header: string,
  options?: {
    nameField?: string;
    emptyText?: string;
  },
): MRT_ColumnDef<T> {
  const { nameField = "name", emptyText = "" } = options || {};

  return {
    accessorKey,
    header,
    Cell: ({ cell }) => {
      const obj = cell.getValue();

      if (!obj || typeof obj !== "object") return emptyText;

      const name: unknown = Reflect.get(obj, nameField);
      return typeof name === "string" && name ? name : emptyText;
    },
  };
}
