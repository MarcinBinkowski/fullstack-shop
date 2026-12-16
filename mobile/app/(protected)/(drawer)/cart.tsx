import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useState } from "react";
import { Alert, Image, ScrollView, StyleSheet, View } from "react-native";
import {
  Button,
  Card,
  Chip,
  Divider,
  IconButton,
  List,
  RadioButton,
  Text,
  TextInput,
  useTheme,
} from "react-native-paper";

import {
  getCheckoutCartsCurrentRetrieveQueryKey,
  useCheckoutCartsCurrentRetrieve,
  useCheckoutCouponsRemoveCreate,
  useCheckoutCouponsValidateCreate,
  useCheckoutShippingMethodsList,
} from "@/api/generated/shop/checkout/checkout";
import {
  useProfileAddressesList,
  useProfileProfilesCheckoutStatusRetrieve,
} from "@/api/generated/shop/profile/profile";
import ErrorScreen from "@/components/common/ErrorScreen";
import ScreenLoader from "@/components/common/ScreenLoader";
import { BACK_BUTTON_SPACE, ScreenWrapper } from "@/components/layout/ScreenWrapper";
import { useCartItems } from "@/hooks/useCartItems";
import { useCheckout } from "@/hooks/useCheckout";
import { readApiError } from "@/lib/apiError";
import { MY_ADDRESSES } from "@/lib/addresses";
import { formatMoney, fromCents, toCents } from "@/lib/money";

export default function CartScreen() {
  const theme = useTheme();
  const router = useRouter();
  const queryClient = useQueryClient();
  const {
    data: cart,
    isLoading: cartLoading,
    refetch: refetchCart,
  } = useCheckoutCartsCurrentRetrieve({
    query: { staleTime: 0, gcTime: 0, retry: 0 },
  });
  const {
    data: addresses,
    isLoading: addressesLoading,
    refetch: refetchAddresses,
  } = useProfileAddressesList(MY_ADDRESSES);
  const {
    data: shippingMethods,
    isLoading: shippingMethodsLoading,
    refetch: refetchShippingMethods,
  } = useCheckoutShippingMethodsList();
  const {
    data: checkoutStatus,
    isLoading: checkoutStatusLoading,
    refetch: refetchCheckoutStatus,
  } = useProfileProfilesCheckoutStatusRetrieve();
  const { increase, decrease, isIncreasing, isDecreasing } = useCartItems();
  const { isPaying, pay } = useCheckout();

  const [chosenAddressId, setChosenAddressId] = useState<number | null>(null);
  const [chosenMethodId, setChosenMethodId] = useState<number | null>(null);
  const [couponCode, setCouponCode] = useState("");

  const cartItems = cart?.items ?? [];
  const appliedCoupon = cart?.applied_coupon ?? null;
  const myAddresses = addresses?.results ?? [];
  const selectedAddress =
    myAddresses.find((address) => address.id === chosenAddressId) ??
    myAddresses.find((address) => address.is_default) ??
    myAddresses[0];
  const selectedMethod =
    shippingMethods?.find((method) => method.id === chosenMethodId) ??
    shippingMethods?.[0];

  const reloadCart = () =>
    queryClient.invalidateQueries({
      queryKey: getCheckoutCartsCurrentRetrieveQueryKey(),
    });

  const validateCouponMutation = useCheckoutCouponsValidateCreate({
    mutation: {
      onSuccess: () => {
        setCouponCode("");
        Alert.alert("Coupon applied");
      },
      onError: (error) =>
        Alert.alert(
          "Coupon not applied",
          readApiError(error, "Please try again later.").message,
        ),
      onSettled: reloadCart,
    },
  });
  const removeCouponMutation = useCheckoutCouponsRemoveCreate({
    mutation: {
      onError: (error) =>
        Alert.alert(
          "Coupon not removed",
          readApiError(error, "Please try again later.").message,
        ),
      onSettled: reloadCart,
    },
  });

  // Paying while the cart changes would send a total that is already out of date.
  const isBusy =
    isPaying ||
    isIncreasing ||
    isDecreasing ||
    validateCouponMutation.isPending ||
    removeCouponMutation.isPending;

  // Same rule as the server: a coupon also covers shipping, and never more than that.
  // Checkout sends this total, and the server refuses if it would charge another one.
  const beforeDiscount = toCents(cart?.subtotal) + toCents(selectedMethod?.price);
  const discount = Math.min(toCents(appliedCoupon?.discount_amount), beforeDiscount);
  const total = fromCents(beforeDiscount - discount);

  const handleCheckout = async () => {
    if (!selectedAddress || !selectedMethod) return;
    const result = await pay({
      shipping_address_id: selectedAddress.id,
      shipping_method_id: selectedMethod.id,
      expected_total: total,
    });
    if (!result) return;
    Alert.alert(
      result.title,
      result.message,
      result.outcome === "stopped"
        ? [{ text: "OK" }]
        : [{ text: "View orders", onPress: () => router.push("/orders") }],
    );
  };

  if (
    cartLoading ||
    addressesLoading ||
    shippingMethodsLoading ||
    checkoutStatusLoading
  ) {
    return <ScreenLoader />;
  }

  if (!cart || !addresses || !shippingMethods || !checkoutStatus) {
    return (
      <ErrorScreen
        title="Failed to load cart"
        message="We couldn't load the cart information. Please check your connection and try again."
        onRetry={() => {
          if (!cart) void refetchCart();
          if (!addresses) void refetchAddresses();
          if (!shippingMethods) void refetchShippingMethods();
          if (!checkoutStatus) void refetchCheckoutStatus();
        }}
        icon="alert-circle"
      />
    );
  }

  return (
    <ScreenWrapper>
      <ScrollView
        showsVerticalScrollIndicator={false}
        keyboardShouldPersistTaps="handled"
        automaticallyAdjustKeyboardInsets
        contentContainerStyle={{ paddingBottom: BACK_BUTTON_SPACE }}
      >
        <Card style={{ marginBottom: 20 }}>
          <Card.Content>
            <Text
              variant="headlineMedium"
              style={{ textAlign: "center", marginBottom: 10 }}
            >
              Shopping Cart
            </Text>
          </Card.Content>
        </Card>

        <Card style={{ marginBottom: 20 }}>
          <Card.Content>
            {cartItems.length > 0 ? (
              <>
                {cartItems.map((item) => (
                  <View key={item.id}>
                    <List.Item
                      title={item.product.name}
                      description={`${formatMoney(item.unit_price)} x ${item.quantity}`}
                      left={() => (
                        <View style={styles.imageContainer}>
                          {item.product.primary_image ? (
                            <Image
                              source={{ uri: item.product.primary_image }}
                              style={styles.productImage}
                            />
                          ) : (
                            <List.Icon icon="image-off" />
                          )}
                        </View>
                      )}
                      right={() => (
                        <View style={styles.quantityContainer}>
                          <IconButton
                            icon="minus"
                            size={20}
                            onPress={() => decrease(item.id)}
                            disabled={isBusy}
                          />
                          <Text
                            variant="bodyMedium"
                            style={styles.quantityText}
                          >
                            {item.quantity}
                          </Text>
                          <IconButton
                            icon="plus"
                            size={20}
                            onPress={() => increase(item.id)}
                            disabled={isBusy}
                          />
                        </View>
                      )}
                    />
                    <Divider />
                  </View>
                ))}

                <View style={styles.section}>
                  <Text variant="titleMedium" style={styles.sectionTitle}>
                    Shipping Address
                  </Text>
                  {myAddresses.length > 0 ? (
                    myAddresses.map((address) => (
                      <View key={address.id} style={styles.radioItem}>
                        <RadioButton
                          value={address.id.toString()}
                          status={
                            selectedAddress?.id === address.id
                              ? "checked"
                              : "unchecked"
                          }
                          onPress={() => setChosenAddressId(address.id)}
                        />
                        <View style={styles.addressInfo}>
                          <Text
                            variant="bodyMedium"
                            style={{ fontWeight: "bold" }}
                          >
                            {address.label || address.full_address}
                          </Text>
                          {address.label ? (
                            <Text
                              variant="bodySmall"
                              style={{ color: theme.colors.onSurfaceVariant }}
                            >
                              {address.full_address}
                            </Text>
                          ) : null}
                        </View>
                      </View>
                    ))
                  ) : (
                    <Text
                      variant="bodyMedium"
                      style={{ color: theme.colors.error }}
                    >
                      No shipping addresses found. Please add an address in your
                      profile.
                    </Text>
                  )}
                </View>

                <Divider style={styles.divider} />

                <View style={styles.section}>
                  <Text variant="titleMedium" style={styles.sectionTitle}>
                    Shipping Method
                  </Text>
                  {shippingMethods.length > 0 ? (
                    shippingMethods.map((method) => (
                      <View key={method.id} style={styles.radioItem}>
                        <RadioButton
                          value={method.id.toString()}
                          status={
                            selectedMethod?.id === method.id
                              ? "checked"
                              : "unchecked"
                          }
                          onPress={() => setChosenMethodId(method.id)}
                        />
                        <View style={styles.methodInfo}>
                          <Text
                            variant="bodyMedium"
                            style={{ fontWeight: "bold" }}
                          >
                            {method.name}
                          </Text>
                          <Text
                            variant="bodySmall"
                            style={{ color: theme.colors.onSurfaceVariant }}
                          >
                            {formatMoney(method.price)}
                          </Text>
                        </View>
                      </View>
                    ))
                  ) : (
                    <Text
                      variant="bodyMedium"
                      style={{ color: theme.colors.error }}
                    >
                      No shipping methods available.
                    </Text>
                  )}
                </View>

                <Divider style={styles.divider} />

                <View style={styles.section}>
                  <Text variant="titleMedium" style={styles.sectionTitle}>
                    Coupon Code
                  </Text>
                  {appliedCoupon ? (
                    <View style={styles.appliedCoupon}>
                      <Chip
                        mode="outlined"
                        icon="ticket-percent"
                        onClose={() => removeCouponMutation.mutate()}
                        disabled={isBusy}
                      >
                        {appliedCoupon.code} - {formatMoney(appliedCoupon.discount_amount)}
                      </Chip>
                    </View>
                  ) : (
                    <View style={styles.couponInput}>
                      <TextInput
                        label="Enter coupon code"
                        value={couponCode}
                        onChangeText={setCouponCode}
                        mode="outlined"
                        style={styles.couponTextInput}
                        autoCapitalize="none"
                        autoCorrect={false}
                      />
                      <Button
                        mode="contained-tonal"
                        onPress={() =>
                          validateCouponMutation.mutate({
                            data: { code: couponCode.trim() },
                          })
                        }
                        disabled={!couponCode.trim() || isBusy}
                        loading={validateCouponMutation.isPending}
                      >
                        Apply
                      </Button>
                    </View>
                  )}
                </View>

                <Divider style={styles.divider} />

                <View style={styles.summary}>
                  <View style={styles.summaryRow}>
                    <Text variant="bodyMedium">Subtotal:</Text>
                    <Text variant="bodyMedium">{formatMoney(cart.subtotal)}</Text>
                  </View>
                  <View style={styles.summaryRow}>
                    <Text variant="bodyMedium">Shipping:</Text>
                    <Text variant="bodyMedium">{formatMoney(selectedMethod?.price)}</Text>
                  </View>
                  {discount > 0 && (
                    <View style={styles.summaryRow}>
                      <Text
                        variant="bodyMedium"
                        style={{ color: theme.colors.primary }}
                      >
                        Coupon Discount:
                      </Text>
                      <Text
                        variant="bodyMedium"
                        style={{ color: theme.colors.primary }}
                      >
                        {formatMoney(fromCents(-discount))}
                      </Text>
                    </View>
                  )}
                  <Divider style={{ marginVertical: 8 }} />
                  <View style={styles.summaryRow}>
                    <Text variant="titleMedium" style={{ fontWeight: "bold" }}>
                      Total:
                    </Text>
                    <Text variant="titleMedium" style={{ fontWeight: "bold" }}>
                      {formatMoney(total)}
                    </Text>
                  </View>
                </View>

                {!checkoutStatus.is_checkout_ready && (
                  <Card
                    style={{
                      margin: 16,
                      backgroundColor: theme.colors.errorContainer,
                    }}
                  >
                    <Card.Content>
                      <Text
                        variant="bodyMedium"
                        style={{
                          color: theme.colors.onErrorContainer,
                          textAlign: "center",
                        }}
                      >
                        ⚠️ Complete your profile to proceed with checkout
                      </Text>
                      <Text
                        variant="bodySmall"
                        style={{
                          color: theme.colors.onErrorContainer,
                          textAlign: "center",
                          marginTop: 4,
                        }}
                      >
                        Missing: {checkoutStatus.missing_fields.join(", ")}
                      </Text>
                    </Card.Content>
                  </Card>
                )}

                <View
                  style={{
                    marginTop: 20,
                    alignItems: "center",
                    marginBottom: 20,
                  }}
                >
                  {!checkoutStatus.is_checkout_ready ? (
                    <Button
                      mode="outlined"
                      onPress={() => router.push("/profile")}
                      style={{ minWidth: 200 }}
                      icon="account-edit"
                    >
                      Complete Profile to Checkout
                    </Button>
                  ) : (
                    <Button
                      mode="contained"
                      onPress={handleCheckout}
                      disabled={isBusy || !selectedAddress || !selectedMethod}
                      loading={isPaying}
                      style={{ minWidth: 200 }}
                    >
                      {isPaying
                        ? "Preparing Payment..."
                        : total === "0.00"
                          ? "Place order"
                          : "Pay with Stripe"}
                    </Button>
                  )}
                </View>
              </>
            ) : (
              <Text variant="bodyLarge" style={{ textAlign: "center" }}>
                🛒Your cart is empty🛒
              </Text>
            )}
          </Card.Content>
        </Card>
      </ScrollView>
    </ScreenWrapper>
  );
}

const styles = StyleSheet.create({
  quantityContainer: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
  },
  quantityText: {
    marginHorizontal: 10,
    minWidth: 30,
    textAlign: "center",
  },
  imageContainer: {
    width: 50,
    height: 50,
    justifyContent: "center",
    alignItems: "center",
  },
  productImage: {
    width: 40,
    height: 40,
    borderRadius: 4,
  },
  section: {
    marginVertical: 10,
  },
  sectionTitle: {
    marginBottom: 10,
    fontWeight: "bold",
  },
  radioItem: {
    flexDirection: "row",
    alignItems: "flex-start",
    marginVertical: 5,
  },
  addressInfo: {
    flex: 1,
    marginLeft: 8,
  },
  methodInfo: {
    flex: 1,
    marginLeft: 8,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  divider: {
    marginVertical: 15,
  },
  summary: {
    marginVertical: 10,
  },
  summaryRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginVertical: 2,
  },
  couponInput: {
    marginTop: 10,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  couponTextInput: {
    flex: 1,
  },
  appliedCoupon: {
    marginTop: 10,
  },
});
