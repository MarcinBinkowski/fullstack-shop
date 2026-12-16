export interface PaginatedResponse<T> {
  count: number;
  next?: string | null;
  previous?: string | null;
  results: T[];
}

export type ListResponse<T> = PaginatedResponse<T> | T[];

export interface ListQuery<T> {
  data: ListResponse<T> | undefined;
  isLoading: boolean;
  isError: boolean;
  refetch: () => unknown;
}

export function itemsOf<T>(response: ListResponse<T> | undefined): T[] {
  if (!response) return [];
  return Array.isArray(response) ? response : response.results;
}

export function countOf<T>(response: ListResponse<T> | undefined): number {
  if (!response) return 0;
  return Array.isArray(response) ? response.length : response.count;
}
