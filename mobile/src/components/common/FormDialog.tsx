import React, { useState } from "react";
import { KeyboardAvoidingView, Platform, ScrollView, StyleSheet } from "react-native";
import { Dialog, Portal } from "react-native-paper";

const MAX_HEIGHT_RATIO = 0.85;

interface FormModalProps {
  visible: boolean;
  onDismiss: () => void;
  children: React.ReactNode;
}

export function FormDialog({ visible, onDismiss, children }: FormModalProps) {
  const [screenHeight, setScreenHeight] = useState<number>();

  return (
    <Portal>
      <KeyboardAvoidingView
        // The dialog fills its parent and ignores padding, so the height must change.
        behavior={Platform.OS === "ios" ? "height" : undefined}
        style={styles.screen}
        onLayout={({ nativeEvent }) => setScreenHeight(nativeEvent.layout.height)}
        pointerEvents="box-none"
      >
        <Dialog
          visible={visible}
          onDismiss={onDismiss}
          // On iOS a percentage would apply twice and hide the end of the form.
          style={{ maxHeight: screenHeight && screenHeight * MAX_HEIGHT_RATIO }}
        >
          <Dialog.ScrollArea style={styles.scrollArea}>
            <ScrollView keyboardShouldPersistTaps="handled">{children}</ScrollView>
          </Dialog.ScrollArea>
        </Dialog>
      </KeyboardAvoidingView>
    </Portal>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  scrollArea: { paddingHorizontal: 0 },
});

export default FormDialog;
