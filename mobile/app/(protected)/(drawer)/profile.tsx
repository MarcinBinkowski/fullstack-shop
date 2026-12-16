import React, { useState, useCallback } from "react";
import { View, ScrollView, StyleSheet, Alert } from "react-native";
import { Text, Button, Card, useTheme, Switch } from "react-native-paper";
import { useAuth } from "@/hooks/useAuth";
import { ScreenWrapper } from "@/components/layout/ScreenWrapper";
import ScreenLoader from "@/components/common/ScreenLoader";
import ErrorScreen from "@/components/common/ErrorScreen";
import FormDialog from "@/components/common/FormDialog";
import ProfileForm from "@/components/profiles/ProfileForm";
import AddressForm from "@/components/addresses/AddressForm";
import { useQueryClient } from "@tanstack/react-query";
import {
  useProfileProfilesMeRetrieve,
  useProfileProfilesMePartialUpdate,
  useProfileAddressesCreate,
  useProfileAddressesPartialUpdate,
  useProfileAddressesDestroy,
  useProfileAddressesList,
  useProfileAddressesRetrieve,
  getProfileAddressesRetrieveQueryKey,
  getProfileAddressesListQueryKey,
  getProfileProfilesCheckoutStatusRetrieveQueryKey,
  getProfileProfilesMeRetrieveQueryKey,
} from "@/api/generated/shop/profile/profile";
import {
  getCatalogNotificationsPreferencesMeRetrieveQueryKey,
  useCatalogNotificationsPreferencesMePartialUpdate,
  useCatalogNotificationsPreferencesMeRetrieve,
} from "@/api/generated/shop/notifications/notifications";
import type {
  AddressCreateRequest,
  PatchedProfileSelfUpdateRequest,
} from "@/api/generated/shop/schemas";
import { MY_ADDRESSES } from "@/lib/addresses";
import { readApiError } from "@/lib/apiError";

export default function ProfileScreen() {
  const { logout } = useAuth();
  const theme = useTheme();
  const qc = useQueryClient();

  const [showEditProfile, setShowEditProfile] = useState(false);
  const [showNewAddress, setShowNewAddress] = useState(false);
  const [editingAddressId, setEditingAddressId] = useState<number | null>(null);

  const { data: profile, isLoading: profileLoading, refetch: refetchProfile } =
    useProfileProfilesMeRetrieve();

  const { data: addressPage, isLoading: addressesLoading } = useProfileAddressesList(MY_ADDRESSES);
  const addresses = addressPage?.results ?? [];

  const {
    data: notificationPrefs,
    isLoading: notificationPrefsLoading,
    refetch: refetchNotificationPrefs,
  } = useCatalogNotificationsPreferencesMeRetrieve();

  const invalidateCheckoutRelated = () =>
    Promise.all([
      qc.invalidateQueries({ queryKey: getProfileAddressesListQueryKey() }),
      qc.invalidateQueries({
        queryKey: getProfileProfilesCheckoutStatusRetrieveQueryKey(),
      }),
    ]);

  const updateProfileMutation = useProfileProfilesMePartialUpdate({
    mutation: {
      onSuccess: () => {
        setShowEditProfile(false);
        void qc.invalidateQueries({ queryKey: getProfileProfilesMeRetrieveQueryKey() });
        void qc.invalidateQueries({
          queryKey: getProfileProfilesCheckoutStatusRetrieveQueryKey(),
        });
        Alert.alert("Success", "Profile updated successfully!");
      },
      onError: (error: unknown) =>
        Alert.alert("Error", readApiError(error, "Failed to update profile.").message),
    },
  });

  const createAddressMutation = useProfileAddressesCreate({
    mutation: {
      onSuccess: () => {
        setShowNewAddress(false);
        void invalidateCheckoutRelated();
        Alert.alert("Success", "Address added successfully!");
      },
      onError: (error: unknown) =>
        Alert.alert("Error", readApiError(error, "Failed to add address.").message),
    },
  });

  const updateAddressMutation = useProfileAddressesPartialUpdate({
    mutation: {
      onSuccess: (_, vars) => {
        qc.removeQueries({ queryKey: getProfileAddressesRetrieveQueryKey(Number(vars.id)) });
        void invalidateCheckoutRelated();
        setEditingAddressId(null);
        Alert.alert("Success", "Address updated successfully!");
      },
      onError: (error: unknown) =>
        Alert.alert("Error", readApiError(error, "Failed to update address.").message),
    },
  });

  const deleteAddressMutation = useProfileAddressesDestroy({
    mutation: {
      onSuccess: (_, vars) => {
        qc.removeQueries({ queryKey: getProfileAddressesRetrieveQueryKey(Number(vars.id)) });
        void invalidateCheckoutRelated();
        setEditingAddressId(null);
        Alert.alert("Success", "Address deleted successfully!");
      },
      onError: (error: unknown) =>
        Alert.alert("Error", readApiError(error, "Failed to delete address.").message),
    },
  });

  const updateNotificationPrefsMutation = useCatalogNotificationsPreferencesMePartialUpdate({
    mutation: {
      onSuccess: () => {
        void qc.invalidateQueries({
          queryKey: getCatalogNotificationsPreferencesMeRetrieveQueryKey(),
        });
        Alert.alert("Success", "Notification preferences updated!");
      },
      onError: (error: unknown) =>
        Alert.alert(
          "Error",
          readApiError(error, "Failed to update notification preferences.").message,
        ),
    },
  });

  const handleProfileSubmit = useCallback(
    (data: PatchedProfileSelfUpdateRequest) => updateProfileMutation.mutate({ data }),
    [updateProfileMutation]
  );

  const handleAddressSubmit = useCallback(
    (data: AddressCreateRequest) => {
      if (editingAddressId) {
        updateAddressMutation.mutate({
          id: editingAddressId,
          data: {
            address: data.address,
            city: data.city,
            postal_code: data.postal_code,
            country: data.country,
            is_default: data.is_default,
            label: data.label,
          },
        });
      } else {
        createAddressMutation.mutate({ data });
      }
    },
    [editingAddressId, updateAddressMutation, createAddressMutation]
  );

  const handleAddressDelete = useCallback(() => {
    if (!editingAddressId) return;
    Alert.alert("Delete Address", "This action cannot be undone.", [
      { text: "Cancel", style: "cancel" },
      {
        text: "Delete",
        style: "destructive",
        onPress: () => deleteAddressMutation.mutate({ id: editingAddressId }),
      },
    ]);
  }, [editingAddressId, deleteAddressMutation]);

  if (profileLoading || notificationPrefsLoading) return <ScreenLoader />;

  if (!profile) {
    return (
      <ErrorScreen
        title="Failed to load profile"
        message="We couldn't load your profile information. Please try again."
        onRetry={() => {
          void refetchProfile();
        }}
        onLogout={logout}
        showLogoutButton
      />
    );
  }

  return (
    <ScreenWrapper showBackButton={false}>
      <ScrollView style={styles.container} showsVerticalScrollIndicator={false}>
        <Card style={styles.card}>
          <Card.Title title="Personal Information" right={() => <Button onPress={() => setShowEditProfile(true)}>Edit</Button>} />
          <Card.Content>
            <Text style={styles.infoText}><Text style={styles.label}>Name: </Text>{profile.first_name && profile.last_name ? `${profile.first_name} ${profile.last_name}` : "Not provided"}</Text>
            <Text style={styles.infoText}><Text style={styles.label}>Phone: </Text>{profile.phone_number || "Not provided"}</Text>
            <Text style={styles.infoText}><Text style={styles.label}>Date of Birth: </Text>{profile.date_of_birth || "Not provided"}</Text>
          </Card.Content>
        </Card>

        <Card style={styles.card}>
          <Card.Title title="Notification Preferences" />
          <Card.Content>
            {notificationPrefs ? (
              <>
                <PrefRow
                  title="Stock Alerts"
                  desc="Get notified when out-of-stock wishlist items become available"
                  value={!!notificationPrefs.stock_alerts_enabled}
                  onChange={(v) =>
                    updateNotificationPrefsMutation.mutate({
                      data: { stock_alerts_enabled: v },
                    })
                  }
                  disabled={updateNotificationPrefsMutation.isPending}
                />
                <PrefRow
                  title="Price Drop Alerts"
                  desc="Get notified when wishlist items go on sale"
                  value={!!notificationPrefs.price_drop_alerts_enabled}
                  onChange={(v) =>
                    updateNotificationPrefsMutation.mutate({
                      data: { price_drop_alerts_enabled: v },
                    })
                  }
                  disabled={updateNotificationPrefsMutation.isPending}
                />
              </>
            ) : (
              <>
                <Text style={{ color: theme.colors.onSurfaceVariant }}>
                  Notification preferences could not be loaded.
                </Text>
                <Button
                  onPress={() => {
                    void refetchNotificationPrefs();
                  }}
                >
                  Retry
                </Button>
              </>
            )}
          </Card.Content>
        </Card>

        <Card style={styles.card}>
          <Card.Title title="Addresses" right={() => <Button onPress={() => setShowNewAddress(true)}>Add</Button>} />
          <Card.Content>
            {addresses.length ? (
              <View style={styles.addressList}>
                {addresses.map((addr) => (
                  <View key={addr.id} style={styles.addressItem}>
                    <View style={styles.addressInfo}>
                      <Text>{addr.full_address}</Text>
                      {(addr.label || addr.is_default) && (
                        <Text style={styles.addressMeta}>
                          {[addr.label, addr.is_default && "Default"].filter(Boolean).join(" • ")}
                        </Text>
                      )}
                    </View>
                    <Button onPress={() => setEditingAddressId(addr.id)}>Edit</Button>
                  </View>
                ))}
              </View>
            ) : (
              <Text style={{ color: theme.colors.onSurfaceVariant }}>
                {addressPage || addressesLoading
                  ? "No addresses added"
                  : "Addresses could not be loaded."}
              </Text>
            )}
          </Card.Content>
        </Card>

        <Button mode="contained" onPress={logout} style={styles.logoutButton} icon="logout">
          Logout
        </Button>
      </ScrollView>

      <FormDialog visible={showEditProfile} onDismiss={() => setShowEditProfile(false)}>
        <ProfileForm
          initialData={profile}
          onSubmit={handleProfileSubmit}
          isLoading={updateProfileMutation.isPending}
          submitText="Update Profile"
        />
      </FormDialog>

      {(showNewAddress || editingAddressId !== null) && (
        <AddressDialog
          editingId={editingAddressId}
          visible
          onDismiss={() => {
            setShowNewAddress(false);
            setEditingAddressId(null);
          }}
          onSubmit={handleAddressSubmit}
          onDelete={editingAddressId ? handleAddressDelete : undefined}
          isBusy={
            createAddressMutation.isPending ||
            updateAddressMutation.isPending ||
            deleteAddressMutation.isPending
          }
        />
      )}
    </ScreenWrapper>
  );
}

function PrefRow({
  title, desc, value, onChange, disabled,
}: { title: string; desc: string; value: boolean; onChange: (v: boolean) => void; disabled?: boolean }) {
  return (
    <View style={styles.preferenceItem}>
      <View style={styles.preferenceInfo}>
        <Text>{title}</Text>
        <Text style={styles.preferenceDescription}>{desc}</Text>
      </View>
      <Switch value={value} onValueChange={onChange} disabled={disabled} />
    </View>
  );
}

function AddressDialog({
  editingId, visible, onDismiss, onSubmit, onDelete, isBusy,
}: {
  editingId: number | null;
  visible: boolean;
  onDismiss: () => void;
  onSubmit: (data: AddressCreateRequest) => void;
  onDelete?: () => void;
  isBusy: boolean;
}) {
  const {
    data: editingAddress,
    isLoading,
    isError,
    refetch,
  } = useProfileAddressesRetrieve(editingId ?? 0, {
    query: { enabled: !!editingId },
  });

  return (
    <FormDialog visible={visible} onDismiss={onDismiss}>
      {editingId && isLoading ? (
        <ScreenLoader />
      ) : editingId && isError ? (
        <View style={styles.dialogError}>
          <Text>The address could not be loaded.</Text>
          <Button
            onPress={() => {
              void refetch();
            }}
          >
            Retry
          </Button>
        </View>
      ) : (
        <AddressForm
          initialData={editingId && editingAddress ? {
            address: editingAddress.address,
            city: editingAddress.city,
            postal_code: editingAddress.postal_code,
            country: editingAddress.country,
            is_default: editingAddress.is_default,
            label: editingAddress.label,
          } : undefined}
          onSubmit={onSubmit}
          onDelete={onDelete}
          isLoading={isBusy || (editingId ? isLoading : false)}
          submitText={editingId ? "Update Address" : "Add Address"}
        />
      )}
    </FormDialog>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  card: { marginBottom: 16, marginHorizontal: 8 },
  infoText: { marginBottom: 8 },
  label: { fontWeight: "600" },
  preferenceItem: {
    flexDirection: "row", alignItems: "center", justifyContent: "space-between",
    paddingVertical: 12, borderBottomWidth: 1, borderBottomColor: "rgba(0,0,0,0.1)",
  },
  preferenceInfo: { flex: 1, marginRight: 16 },
  preferenceDescription: { opacity: 0.7, marginTop: 4 },
  addressList: { gap: 16 },
  addressItem: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  addressInfo: { flex: 1, marginRight: 16 },
  dialogError: { padding: 24, alignItems: "center" },
  addressMeta: { opacity: 0.7, marginTop: 4 },
  logoutButton: { marginHorizontal: 8, marginBottom: 32, marginTop: 24 },
});