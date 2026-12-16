import { isAxiosError } from "axios";
import React from "react";
import { SafeAreaView, Alert } from "react-native";
import { Card, Text, TextInput, Button } from "react-native-paper";
import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { router } from "expo-router";
import { usePostAllauthClientV1AuthSignup } from "@/api/generated/auth/authentication-account/authentication-account";
import { startSession } from "@/lib/session";

const schema = z.object({
  email: z.email("Please enter a valid email address"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type FormValues = z.infer<typeof schema>;

/** The sign-up service explains a refusal in a list of errors. */
function readSignupError(error: unknown): string {
  if (isAxiosError(error) && !error.response) {
    return "Cannot reach the server. Check your connection.";
  }
  const body = isAxiosError<{ errors?: { message: string }[] }>(error)
    ? error.response?.data
    : undefined;
  const messages = body?.errors?.map(({ message }) => message) ?? [];
  return messages.join("\n") || "Please check your details and try again.";
}

export default function RegisterScreen() {
  const {
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
  });

  const signupMutation = usePostAllauthClientV1AuthSignup();

  const onSubmit = async (values: FormValues) => {
    try {
      const { data, meta } = await signupMutation.mutateAsync({
        client: "app",
        data: { email: values.email, password: values.password },
      });
      if (meta.session_token) {
        await startSession(meta.session_token, {
          id: data.user.id ?? null,
          email: data.user.email ?? null,
        });
        router.replace("/main");
      }
    } catch (error) {
      Alert.alert("Registration failed", readSignupError(error));
    }
  };

  return (
    <SafeAreaView style={{ flex: 1, padding: 10 }}>
      <Card>
        <Card.Content>
          <Text
            variant="headlineMedium"
            style={{ marginBottom: 16, textAlign: "center" }}
          >
            Create Account
          </Text>

          <Controller
            control={control}
            name="email"
            render={({ field: { onChange, value } }) => (
              <TextInput
                label="Email"
                value={value}
                onChangeText={onChange}
                autoCapitalize="none"
                autoCorrect={false}
                autoComplete="email"
                keyboardType="email-address"
                style={{ marginBottom: 12 }}
                error={!!errors.email}
              />
            )}
          />
          {errors.email && (
            <Text style={{ color: "red", marginBottom: 8 }}>
              {errors.email.message}
            </Text>
          )}

          <Controller
            control={control}
            name="password"
            render={({ field: { onChange, value } }) => (
              <TextInput
                label="Password"
                value={value}
                onChangeText={onChange}
                secureTextEntry
                style={{ marginBottom: 12 }}
                error={!!errors.password}
              />
            )}
          />
          {errors.password && (
            <Text style={{ color: "red", marginBottom: 8 }}>
              {errors.password.message}
            </Text>
          )}

          <Button
            mode="contained"
            loading={signupMutation.isPending}
            onPress={handleSubmit(onSubmit)}
            disabled={signupMutation.isPending}
          >
            Register
          </Button>

          <Button
            mode="text"
            onPress={() => router.replace("/login")}
            style={{ marginTop: 12 }}
          >
            Already have an account? Log in
          </Button>
        </Card.Content>
      </Card>
    </SafeAreaView>
  );
}
