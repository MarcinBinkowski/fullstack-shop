import { useQueryClient } from "@tanstack/react-query";
import { Alert } from "react-native";

import {
  getCheckoutCartsCurrentRetrieveQueryKey,
  getCheckoutItemsListQueryKey,
  useCheckoutItemsCreate,
  useCheckoutItemsDecreaseQuantityCreate,
  useCheckoutItemsIncreaseQuantityCreate,
} from "@/api/generated/shop/checkout/checkout";
import { readApiError } from "@/lib/apiError";

const ONE = { amount: 1 };

export interface CartItemActions {
  add: (productId: number) => void;
  increase: (itemId: number) => void;
  decrease: (itemId: number) => void;
  isAdding: boolean;
  isIncreasing: boolean;
  isDecreasing: boolean;
}

/** Change the cart, then reload everything that shows it. */
export function useCartItems(): CartItemActions {
  const queryClient = useQueryClient();

  const reload = async (): Promise<void> => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: getCheckoutItemsListQueryKey() }),
      queryClient.invalidateQueries({
        queryKey: getCheckoutCartsCurrentRetrieveQueryKey(),
      }),
    ]);
  };
  const mutation = {
    onSettled: reload,
    onError: (error: unknown) => {
      const { message } = readApiError(error, "Please try again.");
      Alert.alert("The cart was not changed", message);
    },
  };

  const addition = useCheckoutItemsCreate({ mutation });
  const increase = useCheckoutItemsIncreaseQuantityCreate({ mutation });
  const decrease = useCheckoutItemsDecreaseQuantityCreate({ mutation });

  return {
    add: (productId) =>
      addition.mutate({ data: { product_id: productId, quantity: 1 } }),
    increase: (itemId) => increase.mutate({ id: itemId, data: ONE }),
    decrease: (itemId) => decrease.mutate({ id: itemId, data: ONE }),
    isAdding: addition.isPending,
    isIncreasing: increase.isPending,
    isDecreasing: decrease.isPending,
  };
}
