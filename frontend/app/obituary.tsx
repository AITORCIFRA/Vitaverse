import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, ImageBackground, TouchableOpacity, ActivityIndicator, Platform, Share } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { LinearGradient } from "expo-linear-gradient";
import { useLocalSearchParams, useRouter } from "expo-router";
import Animated, { FadeIn, FadeInUp } from "react-native-reanimated";
import { theme, api, Life } from "../src/theme";

const BG = "https://static.prod-images.emergentagent.com/jobs/0741a323-097a-4c28-8b8c-1934b399ca71/images/13479146c6c3ddf0e5af8da57a1f8bec29603edd9843d3839b12d6538c552d69.png";

export default function ObituaryScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const [life, setLife] = useState<Life | null>(null);

  useEffect(() => {
    if (id) api.getLife(id).then(setLife).catch(() => {});
  }, [id]);

  const shareLife = async () => {
    if (!life) return;
    try {
      const { text } = await api.share(life.id);
      if (Platform.OS === "web" && navigator?.clipboard) {
        await navigator.clipboard.writeText(text);
        alert("Historia copiada al portapapeles");
      } else {
        await Share.share({ message: text });
      }
    } catch (e) { console.warn(e); }
  };

  if (!life) {
    return (
      <View style={styles.loadWrap}><ActivityIndicator color={theme.colors.accent} /></View>
    );
  }

  const milestones = life.events.filter(e => e.emotion === "milestone" && !e.is_chapter).slice(0, 8);

  return (
    <ImageBackground source={{ uri: BG }} style={styles.bg} resizeMode="cover">
      <LinearGradient colors={["rgba(8,7,6,0.5)", "rgba(8,7,6,0.92)", theme.colors.bg]} locations={[0, 0.5, 1]} style={StyleSheet.absoluteFill} />
      <SafeAreaView style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={styles.container}>
          <Animated.View entering={FadeIn.duration(1200)} style={styles.header}>
            <Text style={styles.overline}>In memoriam</Text>
            <Text style={styles.name} testID="obituary-name">{life.nombre}</Text>
            <Text style={styles.dates}>{life.year_born} — {life.current_year}</Text>
            <View style={styles.divider} />
            <Text style={styles.place}>{life.ciudad}, {life.pais}</Text>
          </Animated.View>

          <Animated.View entering={FadeInUp.duration(900).delay(400)} style={styles.obitBlock}>
            <Text style={styles.obitText} testID="obituary-text">
              {life.obituario || `Vivió ${life.age} años. Partió por ${life.cause_of_death}.`}
            </Text>
          </Animated.View>

          {milestones.length > 0 && (
            <Animated.View entering={FadeInUp.duration(900).delay(700)} style={styles.legacy}>
              <Text style={styles.legacyTitle}>Lo que dejó</Text>
              {milestones.map(m => (
                <View key={m.id} style={styles.legacyItem}>
                  <Text style={styles.legacyAge}>{m.age}</Text>
                  <Text style={styles.legacyTxt}>{m.titulo}</Text>
                </View>
              ))}
            </Animated.View>
          )}

          <Animated.View entering={FadeIn.delay(1100).duration(1000)} style={styles.actions}>
            <TouchableOpacity testID="share-obituary-btn" style={styles.btn} onPress={shareLife}>
              <Text style={styles.btnTxt}>Compartir su historia</Text>
            </TouchableOpacity>
            <TouchableOpacity testID="new-life-btn" style={[styles.btn, styles.btnPrimary]} onPress={() => router.replace("/")}>
              <Text style={[styles.btnTxt, styles.btnTxtPrimary]}>Nueva vida</Text>
            </TouchableOpacity>
          </Animated.View>
        </ScrollView>
      </SafeAreaView>
    </ImageBackground>
  );
}

const styles = StyleSheet.create({
  bg: { flex: 1, backgroundColor: theme.colors.bg },
  loadWrap: { flex: 1, backgroundColor: theme.colors.bg, justifyContent: "center", alignItems: "center" },
  container: { padding: 28, paddingTop: 64, paddingBottom: 48 },
  header: { alignItems: "center", marginBottom: 40 },
  overline: {
    fontFamily: theme.font.bodyMedium, color: theme.colors.accent, fontSize: 11,
    letterSpacing: 4, textTransform: "uppercase", marginBottom: 20,
  },
  name: { fontFamily: theme.font.heading, color: theme.colors.textPrimary, fontSize: 42, textAlign: "center", lineHeight: 48, letterSpacing: -0.5 },
  dates: { fontFamily: theme.font.headingItalic, color: theme.colors.textSecondary, fontSize: 18, marginTop: 12 },
  divider: { width: 40, height: 1, backgroundColor: theme.colors.accent, opacity: 0.5, marginVertical: 16 },
  place: { fontFamily: theme.font.body, color: theme.colors.textSecondary, fontSize: 14, letterSpacing: 1 },
  obitBlock: { backgroundColor: "rgba(22,20,18,0.7)", borderWidth: 1, borderColor: theme.colors.borderSubtle, borderRadius: 12, padding: 24, marginBottom: 32 },
  obitText: { fontFamily: theme.font.body, color: theme.colors.textPrimary, fontSize: 16, lineHeight: 28, textAlign: "left" },
  legacy: { marginBottom: 36 },
  legacyTitle: {
    fontFamily: theme.font.bodyMedium, color: theme.colors.accent, fontSize: 11,
    letterSpacing: 3, textTransform: "uppercase", marginBottom: 18,
  },
  legacyItem: { flexDirection: "row", alignItems: "flex-start", paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: theme.colors.borderSubtle },
  legacyAge: { fontFamily: theme.font.heading, color: theme.colors.accent, fontSize: 18, width: 48 },
  legacyTxt: { flex: 1, fontFamily: theme.font.body, color: theme.colors.textPrimary, fontSize: 15, lineHeight: 22 },
  actions: { gap: 12 },
  btn: {
    height: 52, borderRadius: theme.radius.pill, borderWidth: 1,
    borderColor: theme.colors.borderAccent, justifyContent: "center", alignItems: "center",
  },
  btnPrimary: { backgroundColor: theme.colors.accent, borderColor: theme.colors.accent },
  btnTxt: { fontFamily: theme.font.bodyMedium, color: theme.colors.textPrimary, fontSize: 13, letterSpacing: 2, textTransform: "uppercase" },
  btnTxtPrimary: { color: theme.colors.accentInk },
});
