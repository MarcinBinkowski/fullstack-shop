import { StripeProvider, useStripe } from "@stripe/stripe-react-native";
import { focusManager, QueryClientProvider } from "@tanstack/react-query";
import * as Linking from "expo-linking";
import { Stack } from "expo-router";
import { useEffect } from "react";
import { AppState, useColorScheme } from "react-native";
import "react-native-gesture-handler";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { MD3DarkTheme, MD3LightTheme, PaperProvider } from "react-native-paper";
import { en, registerTranslation } from "react-native-paper-dates";

import { STRIPE_PUBLISHABLE_KEY, URL_SCHEME } from "@/config";
import { queryClient } from "@/lib/queryClient";
import { restoreSession } from "@/lib/session";
import { installValidationMessages } from "@/lib/validationMessages";

registerTranslation("en", en);
installValidationMessages();

/** Tells Stripe when a bank page sends the customer back to the app. */
function StripeRedirects() {
  const { handleURLCallback } = useStripe();

  useEffect(() => {
    const subscription = Linking.addEventListener("url", ({ url }) => {
      void handleURLCallback(url);
    });
    return () => subscription.remove();
  }, [handleURLCallback]);
  return null;
}

export default function RootLayout() {
  const colorScheme = useColorScheme();
  const theme = colorScheme === "dark" ? MD3DarkTheme : MD3LightTheme;

  useEffect(() => {
    void restoreSession();
  }, []);

  useEffect(() => {
    const subscription = AppState.addEventListener("change", (state) => {
      focusManager.setFocused(state === "active");
    });
    return () => subscription.remove();
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <StripeProvider
        publishableKey={STRIPE_PUBLISHABLE_KEY}
        urlScheme={URL_SCHEME}
        merchantIdentifier="sportsshop.com"
      >
        <StripeRedirects />
        <PaperProvider theme={theme}>
          <GestureHandlerRootView style={{ flex: 1 }}>
            <Stack>
              <Stack.Screen
                name="(protected)"
                options={{
                  headerShown: false,
                  animation: "none",
                }}
              />
              <Stack.Screen
                name="login"
                options={{
                  title: "Log in",
                  animation: "none",
                }}
              />
              <Stack.Screen
                name="register"
                options={{
                  title: "Create account",
                  animation: "none",
                }}
              />
            </Stack>
          </GestureHandlerRootView>
        </PaperProvider>
      </StripeProvider>
    </QueryClientProvider>
  );
}
