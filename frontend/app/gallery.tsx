import React, { useEffect, useState, useCallback } from "react";
import { View, Text, StyleSheet, FlatList, TouchableOpacity, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter, useFocusEffect } from "expo-router";
import Animated, { FadeInUp } from "react-native-reanimated";
import { theme, api, Life } from "../src/theme";

export default function Gallery() {
  const router = useRouter();
  const [lives, setLives] = useState<Life[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const l = await api.listLives();
      setLives(l);
    } catch (e) { console.warn(e); }
    finally { setLoading(false); }
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const removeLife = async (id: string) => {
    await api.deleteLife(id);
    setLives((arr) => arr.filter(x => x.id !== id));
  };

  return (
    <SafeAreaView style={styles.root}>
      <View style={styles.header}>
        <TouchableOpacity testID="gallery-back" onPress={() => router.replace("/")} style={styles.backBtn}>
          <Text style={styles.backTxt}>‹</Text>
        </TouchableOpacity>
        <Text style={styles.title}>Vidas</Text>
        <View style={{ width: 44 }} />
      </View>

      {loading ? (
        <View style={styles.loadingWrap}><ActivityIndicator color={theme.colors.accent} /></View>
      ) : lives.length === 0 ? (
        <View style={styles.empty}>
          <Text style={styles.emptyTxt}>Aún no has vivido ninguna vida.</Text>
          <TouchableOpacity style={styles.startBtn} onPress={() => router.replace("/")}>
            <Text style={styles.startTxt}>Comenzar</Text>
          </TouchableOpacity>
        </View>
      ) : (
        <FlatList
          data={lives}
          keyExtractor={(it) => it.id}
          contentContainerStyle={{ padding: 24, paddingBottom: 48 }}
          renderItem={({ item, index }) => (
            <Animated.View entering={FadeInUp.delay(index * 60).springify()} style={styles.card}>
              <TouchableOpacity
                testID={`life-card-${index}`}
                style={styles.cardBody}
                onPress={() => router.push(item.alive ? `/life?id=${item.id}` : `/obituary?id=${item.id}`)}
                activeOpacity={0.8}
              >
                <Text style={styles.cardMeta}>{item.year_born} — {item.current_year}</Text>
                <Text style={styles.cardName}>{item.nombre}</Text>
                <Text style={styles.cardLoc}>{item.ciudad}, {item.pais}</Text>
                <View style={styles.cardFooter}>
                  <Text style={[styles.statusDot, { color: item.alive ? theme.emotion.good : theme.emotion.trauma }]}>●</Text>
                  <Text style={styles.cardStatus}>
                    {item.alive ? `viva · ${item.age} años` : `descansó · ${item.age} años`}
                  </Text>
                </View>
              </TouchableOpacity>
              <TouchableOpacity
                onPress={() => removeLife(item.id)}
                style={styles.deleteBtn}
                testID={`delete-life-${index}`}
              >
                <Text style={styles.deleteTxt}>✕</Text>
              </TouchableOpacity>
            </Animated.View>
          )}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.colors.bg },
  header: {
    flexDirection: "row", alignItems: "center", paddingHorizontal: 16, paddingVertical: 14,
    borderBottomWidth: 1, borderBottomColor: theme.colors.borderSubtle,
  },
  backBtn: { width: 44, height: 44, justifyContent: "center", alignItems: "center" },
  backTxt: { color: theme.colors.textPrimary, fontSize: 32, fontFamily: theme.font.body, lineHeight: 32 },
  title: { flex: 1, textAlign: "center", fontFamily: theme.font.heading, fontSize: 22, color: theme.colors.textPrimary },
  loadingWrap: { flex: 1, justifyContent: "center", alignItems: "center" },
  empty: { flex: 1, justifyContent: "center", alignItems: "center", padding: 32 },
  emptyTxt: { fontFamily: theme.font.headingItalic, color: theme.colors.textSecondary, fontSize: 18, textAlign: "center", marginBottom: 32 },
  startBtn: { backgroundColor: theme.colors.accent, paddingHorizontal: 32, paddingVertical: 14, borderRadius: theme.radius.pill },
  startTxt: { fontFamily: theme.font.bodyMedium, color: theme.colors.accentInk, letterSpacing: 2, textTransform: "uppercase", fontSize: 13 },
  card: {
    flexDirection: "row", backgroundColor: theme.colors.surface, borderWidth: 1,
    borderColor: theme.colors.borderSubtle, borderRadius: 12, marginBottom: 12, overflow: "hidden",
  },
  cardBody: { flex: 1, padding: 20 },
  cardMeta: {
    fontFamily: theme.font.bodyMedium, color: theme.colors.textMuted, fontSize: 11,
    letterSpacing: 1.8, textTransform: "uppercase", marginBottom: 6,
  },
  cardName: { fontFamily: theme.font.heading, color: theme.colors.textPrimary, fontSize: 22 },
  cardLoc: { fontFamily: theme.font.body, color: theme.colors.textSecondary, fontSize: 13, marginTop: 4 },
  cardFooter: { flexDirection: "row", alignItems: "center", marginTop: 12 },
  statusDot: { fontSize: 10, marginRight: 8 },
  cardStatus: { fontFamily: theme.font.body, color: theme.colors.textSecondary, fontSize: 12, letterSpacing: 0.5 },
  deleteBtn: { width: 48, justifyContent: "center", alignItems: "center", borderLeftWidth: 1, borderLeftColor: theme.colors.borderSubtle },
  deleteTxt: { color: theme.colors.textMuted, fontSize: 16 },
});
