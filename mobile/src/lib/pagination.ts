function getNextPageParam(
  nextUrl: string | null | undefined,
): number | undefined {
  if (!nextUrl) return undefined;
  const url = new URL(nextUrl);
  const page = url.searchParams.get("page");
  return page ? parseInt(page) : undefined;
}

export function createGetNextPageParam() {
  return (lastPage: { next?: string | null }) =>
    getNextPageParam(lastPage.next);
}

interface PaginatedPages<TItem> {
  pages: ReadonlyArray<{ results: readonly TItem[] }>;
}

export function flattenPaginatedData<TItem>(
  data: PaginatedPages<TItem> | undefined,
): TItem[] {
  return data?.pages.flatMap((page) => page.results) ?? [];
}
