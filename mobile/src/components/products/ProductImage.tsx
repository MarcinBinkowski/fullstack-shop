import { Image, StyleSheet, View } from "react-native";
import { Icon, useTheme } from "react-native-paper";

interface ProductImageProps {
  uri: string | null | undefined;
  height: number;
}

export function ProductImage({ uri, height }: ProductImageProps) {
  const theme = useTheme();
  if (uri) return <Image source={{ uri }} style={[styles.image, { height }]} />;
  return (
    <View
      style={[
        styles.empty,
        { height, backgroundColor: theme.colors.surfaceVariant },
      ]}
    >
      <Icon source="image-off" size={48} color={theme.colors.onSurfaceVariant} />
    </View>
  );
}

const styles = StyleSheet.create({
  image: { width: "100%", borderRadius: 12 },
  empty: { borderRadius: 12, alignItems: "center", justifyContent: "center" },
});
