import { useInfiniteQuery } from "@tanstack/react-query";

import { checkoutOrdersList } from "@/api/generated/shop/checkout/checkout";
import { createGetNextPageParam, flattenPaginatedData } from "@/lib/pagination";

const PAGE_SIZE = 10;

export function useOrdersQuery() {
  const query = useInfiniteQuery({
    queryKey: ["orders", "infinite"],
    queryFn: ({ pageParam }) =>
      checkoutOrdersList({ page: pageParam, page_size: PAGE_SIZE }),
    getNextPageParam: createGetNextPageParam(),
    initialPageParam: 1,
  });

  return { ...query, orders: flattenPaginatedData(query.data) };
}
