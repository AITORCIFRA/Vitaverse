import { Stack } from "expo-router";
import { useFonts, PlayfairDisplay_600SemiBold, PlayfairDisplay_600SemiBold_Italic } from "@expo-google-fonts/playfair-display";
import { IBMPlexSans_400Regular, IBMPlexSans_500Medium } from "@expo-google-fonts/ibm-plex-sans";
import { View, ActivityIndicator } from "react-native";
import { StatusBar } from "expo-status-bar";
import { theme } from "../src/theme";

export default function RootLayout() {
  const [loaded] = useFonts({
    PlayfairDisplay_600SemiBold,
    PlayfairDisplay_600SemiBold_Italic,
    IBMPlexSans_400Regular,
    IBMPlexSans_500Medium,
  });

  if (!loaded) {
    return (
      <View style={{ flex: 1, backgroundColor: theme.colors.bg, justifyContent: "center", alignItems: "center" }}>
        <ActivityIndicator color={theme.colors.accent} />
      </View>
    );
  }

  return (
    <>
      <StatusBar style="light" />
      <Stack
        screenOptions={{
          headerShown: false,
          contentStyle: { backgroundColor: theme.colors.bg },
          animation: "fade",
        }}
      />
    </>
  );
}
