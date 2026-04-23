import React, { useState, useEffect } from "react";
import { View, Text, StyleSheet, TouchableOpacity, ImageBackground, ActivityIndicator, ScrollView } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import Animated, { FadeIn, FadeInDown } from "react-native-reanimated";
import { theme, api, Life } from "../src/theme";

const HERO_BG = "https://static.prod-images.emergentagent.com/jobs/0741a323-097a-4c28-8b8c-1934b399ca71/images/54701c0c066ada09cdee4540991f10274ccfb727e029af69989adc210a681a89.png";

export default function Index() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [lives, setLives] = useState<Life[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listLives().then(setLives).catch(() => {});
  }, []);

  const startNewLife = async () => {
    setLoading(true);
    setError(null);
    try {
      const life = await api.createLife({ genero: "random" });
      router.push(`/life?id=${life.id}`);
    } catch (e: any) {
      setError(e.message || "Error al comenzar la vida");
    } finally {
      setLoading(false);
    }
  };

  return (
    <ImageBackground source={{ uri: HERO_BG }} style={styles.bg} resizeMode="cover">
      <LinearGradient colors={["rgba(8,7,6,0.55)", "rgba(8,7,6,0.95)", theme.colors.bg]} locations={[0, 0.6, 1]} style={StyleSheet.absoluteFill} />
      <SafeAreaView style={styles.safe}>
        <ScrollView contentContainerStyle={styles.container}>
          <Animated.View entering={FadeIn.duration(1200)} style={styles.heroBlock}>
            <Text style={styles.overline} testID="title-overline">Un simulador cinematográfico</Text>
            <Text style={styles.title} testID="app-title">Vitaverse</Text>
            <View style={styles.divider} />
            <Text style={styles.subtitle}>
              Desde el primer llanto hasta la última palabra. Cada decisión te cambia. Cada año te marca. Nada se repite.
            </Text>
          </Animated.View>

          <Animated.View entering={FadeInDown.duration(900).delay(400)} style={styles.actions}>
            <TouchableOpacity
              testID="start-new-life-btn"
              style={[styles.primaryBtn, loading && { opacity: 0.5 }]}
              onPress={startNewLife}
              disabled={loading}
              activeOpacity={0.8}
            >
              {loading ? (
                <ActivityIndicator color={theme.colors.accentInk} />
              ) : (
                <Text style={styles.primaryBtnText}>Comenzar una nueva vida</Text>
              )}
            </TouchableOpacity>

            <TouchableOpacity
              testID="saved-lives-btn"
              style={styles.secondaryBtn}
              onPress={() => router.push("/gallery")}
              activeOpacity={0.7}
            >
              <Text style={styles.secondaryBtnText}>Vidas guardadas {lives.length ? `(${lives.length})` : ""}</Text>
            </TouchableOpacity>

            {error && <Text style={styles.error} testID="error-text">{error}</Text>}
          </Animated.View>

          <Animated.View entering={FadeIn.delay(900).duration(1200)} style={styles.footer}>
            <Text style={styles.footerLine}>ocho etapas · decisiones con peso · recuerdos que perduran</Text>
          </Animated.View>
        </ScrollView>
      </SafeAreaView>
    </ImageBackground>
  );
}

const styles = StyleSheet.create({
  bg: { flex: 1, backgroundColor: theme.colors.bg },
  safe: { flex: 1 },
  container: { flexGrow: 1, justifyContent: "space-between", paddingHorizontal: 28, paddingVertical: 48, minHeight: 600 },
  heroBlock: { marginTop: 48 },
  overline: {
    fontFamily: theme.font.bodyMedium,
    fontSize: 11,
    letterSpacing: 3,
    textTransform: "uppercase",
    color: theme.colors.accent,
    marginBottom: 20,
  },
  title: {
    fontFamily: theme.font.heading,
    fontSize: 64,
    lineHeight: 68,
    color: theme.colors.textPrimary,
    letterSpacing: -1.5,
  },
  divider: { width: 48, height: 1, backgroundColor: theme.colors.accent, marginVertical: 28, opacity: 0.6 },
  subtitle: {
    fontFamily: theme.font.body,
    fontSize: 17,
    lineHeight: 28,
    color: theme.colors.textSecondary,
    maxWidth: 380,
  },
  actions: { marginTop: 32 },
  primaryBtn: {
    backgroundColor: theme.colors.accent,
    height: 56,
    borderRadius: theme.radius.pill,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: 16,
  },
  primaryBtnText: {
    fontFamily: theme.font.bodyMedium,
    fontSize: 14,
    letterSpacing: 2,
    textTransform: "uppercase",
    color: theme.colors.accentInk,
  },
  secondaryBtn: {
    height: 52,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    borderColor: theme.colors.borderAccent,
    justifyContent: "center",
    alignItems: "center",
  },
  secondaryBtnText: {
    fontFamily: theme.font.bodyMedium,
    fontSize: 13,
    letterSpacing: 1.8,
    textTransform: "uppercase",
    color: theme.colors.textPrimary,
  },
  footer: { marginTop: 40, alignItems: "center" },
  footerLine: {
    fontFamily: theme.font.headingItalic,
    fontSize: 14,
    color: theme.colors.textMuted,
    textAlign: "center",
  },
  error: { marginTop: 16, color: theme.colors.danger, fontFamily: theme.font.body, textAlign: "center" },
});
