import { PaymentSheetError, useStripe } from "@stripe/stripe-react-native";
import { useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";

import {
  checkoutConfirmPaymentIntentCreate,
  checkoutCreateCheckoutSessionCreate,
} from "@/api/generated/shop/checkout/checkout";
import type { CreateCheckoutSessionRequest } from "@/api/generated/shop/schemas";
import { URL_SCHEME } from "@/config";
import { readApiError } from "@/lib/apiError";
import { formatMoney } from "@/lib/money";

const CONFIRM_ATTEMPTS = 5;
const CONFIRM_DELAY_MS = 1500;
const MERCHANT_NAME = "Sports Shop";

export interface CheckoutResult {
  /** "placed": done. "pending": paid, not confirmed yet. "stopped": nothing was bought. */
  outcome: "placed" | "pending" | "stopped";
  title: string;
  message: string;
}

const wait = (ms: number): Promise<void> =>
  new Promise((resolve) => setTimeout(resolve, ms));

const placed = (orderNumber: string): CheckoutResult => ({
  outcome: "placed",
  title: "Thank you!",
  message: `Order ${orderNumber} is confirmed.`,
});

const stopped = (title: string, message: string): CheckoutResult => ({
  outcome: "stopped",
  title,
  message,
});

/**
 * Ask the server to check the payment until it knows the answer.
 *
 * The server also learns about the payment from Stripe, so a customer who closes the
 * app or loses the connection here still gets the order.
 */
async function confirmPayment(intentId: string): Promise<CheckoutResult> {
  for (let attempt = 1; attempt <= CONFIRM_ATTEMPTS; attempt += 1) {
    try {
      const result = await checkoutConfirmPaymentIntentCreate({ session_id: intentId });
      if (result.success) {
        return placed(result.order_number);
      }
    } catch (error) {
      const { code, message } = readApiError(error, "");
      if (code === "payment_refunded") {
        return stopped("Order not completed", message);
      }
      if (code === "payment_incomplete") {
        return stopped("Payment not completed", "You have not been charged.");
      }
    }
    if (attempt < CONFIRM_ATTEMPTS) {
      await wait(CONFIRM_DELAY_MS * attempt);
    }
  }
  return {
    outcome: "pending",
    title: "Payment is being processed",
    message:
      "Your order will appear under Orders once the payment is confirmed. Please do not pay again.",
  };
}

function describeRefusal(error: unknown): CheckoutResult {
  const { code, message, unavailableItems } = readApiError(
    error,
    "The payment could not be started. Please try again.",
  );
  switch (code) {
    case "already_paid":
      return { outcome: "placed", title: "Already paid", message };
    case "payment_processing":
      return { outcome: "pending", title: "Payment is being processed", message };
    case "items_unavailable":
      return stopped(
        "Items unavailable",
        unavailableItems
          .map(
            (item) =>
              `${item.product_name}: you asked for ${item.requested_quantity}, ${item.available_stock} left`,
          )
          .join("\n") || message,
      );
    case "price_changed":
      return stopped("The price has changed", `${message} Please check your cart.`);
    default:
      return stopped("Checkout stopped", message);
  }
}

export interface UseCheckoutResult {
  isPaying: boolean;
  /** Returns null when a checkout is already running. */
  pay: (request: CreateCheckoutSessionRequest) => Promise<CheckoutResult | null>;
}

export function useCheckout(): UseCheckoutResult {
  const { initPaymentSheet, presentPaymentSheet } = useStripe();
  const queryClient = useQueryClient();
  const [isPaying, setIsPaying] = useState(false);
  const isRunning = useRef(false);

  const run = async (
    request: CreateCheckoutSessionRequest,
  ): Promise<CheckoutResult> => {
    const session = await checkoutCreateCheckoutSessionCreate(request);
    if (!session.requires_payment) {
      return placed(session.order_number);
    }
    if (!session.client_secret || !session.payment_intent_id) {
      return stopped("Checkout stopped", "The payment could not be started.");
    }

    const setup = await initPaymentSheet({
      merchantDisplayName: MERCHANT_NAME,
      paymentIntentClientSecret: session.client_secret,
      returnURL: `${URL_SCHEME}://cart`,
    });
    if (setup.error) {
      return stopped("Checkout stopped", setup.error.message);
    }
    const { error } = await presentPaymentSheet();
    if (error?.code === PaymentSheetError.Canceled) {
      return stopped(
        "Payment cancelled",
        `You have not been charged. The items stay reserved for a short time if you want to pay ${formatMoney(session.amount)} now.`,
      );
    }
    if (error?.code === PaymentSheetError.Failed) {
      return stopped("Payment failed", error.message);
    }
    return confirmPayment(session.payment_intent_id);
  };

  const pay = async (
    request: CreateCheckoutSessionRequest,
  ): Promise<CheckoutResult | null> => {
    if (isRunning.current) {
      return null;
    }
    isRunning.current = true;
    setIsPaying(true);
    try {
      return await run(request);
    } catch (error) {
      return describeRefusal(error);
    } finally {
      isRunning.current = false;
      setIsPaying(false);
      await queryClient.invalidateQueries();
    }
  };

  return { isPaying, pay };
}
