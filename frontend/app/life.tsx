import React, { useEffect, useState, useRef, useCallback } from "react";
import {
  View, Text, StyleSheet, TouchableOpacity, ActivityIndicator, ScrollView, Modal, Share, Platform,
} from "react-native";
import { SafeAreaView, useSafeAreaInsets } from "react-native-safe-area-context";
import { useLocalSearchParams, useRouter } from "expo-router";
import Animated, { FadeInUp, FadeIn, FadeInDown } from "react-native-reanimated";
import { LinearGradient } from "expo-linear-gradient";
import { theme, api, Life, LifeEvent, ActionItem } from "../src/theme";

const EMOTION_COLOR = (e: string) => {
  if (e === "milestone") return theme.emotion.milestone;
  if (e === "good") return theme.emotion.good;
  if (e === "bad") return theme.emotion.bad;
  if (e === "trauma") return theme.emotion.trauma;
  return theme.emotion.neutral;
};

function StatBar({ label, value, max = 100, money = false }: { label: string; value: number; max?: number; money?: boolean }) {
  const pct = money ? Math.max(0, Math.min(100, (value / 100000) * 100)) : Math.max(0, Math.min(100, (value / max) * 100));
  const display = money ? (value >= 0 ? `$${value.toLocaleString("es-ES")}` : `-$${Math.abs(value).toLocaleString("es-ES")}`) : `${value}`;
  return (
    <View style={styles.statRow}>
      <View style={styles.statLabelRow}>
        <Text style={styles.statLabel}>{label}</Text>
        <Text style={styles.statValue}>{display}</Text>
      </View>
      <View style={styles.statTrack}>
        <View style={[styles.statFill, { width: `${pct}%` }]} />
      </View>
    </View>
  );
}

function EventCard({ ev, index }: { ev: LifeEvent; index: number }) {
  if (ev.is_chapter) {
    return (
      <Animated.View entering={FadeIn.duration(900)} style={styles.chapterBlock}>
        <View style={styles.chapterLine} />
        <Text style={styles.chapterAge}>{ev.year} · {ev.age} años</Text>
        <Text style={styles.chapterTitle}>{ev.chapter_name || ev.titulo}</Text>
        {ev.texto ? <Text style={styles.chapterText}>{ev.texto}</Text> : null}
        <View style={styles.chapterLine} />
      </Animated.View>
    );
  }
  const color = EMOTION_COLOR(ev.emotion);
  return (
    <Animated.View entering={FadeInUp.springify().mass(1).damping(20).delay(Math.min(index * 40, 240))} style={styles.eventCard}>
      <View style={[styles.eventStripe, { backgroundColor: color }]} />
      <View style={styles.eventBody}>
        <Text style={styles.eventMeta}>{ev.age} años · {ev.year}</Text>
        <Text style={styles.eventTitle}>{ev.titulo}</Text>
        <Text style={styles.eventText}>{ev.texto}</Text>
        {Object.keys(ev.stats_delta || {}).length > 0 && (
          <View style={styles.deltaRow}>
            {Object.entries(ev.stats_delta).map(([k, v]) => (
              <Text key={k} style={[styles.deltaChip, { color: v >= 0 ? theme.emotion.good : theme.emotion.trauma }]}>
                {v >= 0 ? "+" : ""}{v} {k.replace("_", " ")}
              </Text>
            ))}
          </View>
        )}
      </View>
    </Animated.View>
  );
}

export default function LifeScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const [life, setLife] = useState<Life | null>(null);
  const [loading, setLoading] = useState(true);
  const [acting, setActing] = useState(false);
  const [showStats, setShowStats] = useState(false);
  const [showCharacter, setShowCharacter] = useState(false);
  const [showActions, setShowActions] = useState(false);
  const [actions, setActions] = useState<ActionItem[]>([]);
  const [actionsLoading, setActionsLoading] = useState(false);
  const scrollRef = useRef<ScrollView>(null);

  const load = useCallback(async () => {
    if (!id) return;
    try {
      const l = await api.getLife(id);
      setLife(l);
    } catch (e) {
      console.warn(e);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    const t = setTimeout(() => scrollRef.current?.scrollToEnd({ animated: true }), 200);
    return () => clearTimeout(t);
  }, [life?.events.length]);

  const ageUp = async () => {
    if (!life || acting) return;
    setActing(true);
    try {
      const updated = await api.ageUp(life.id);
      setLife(updated);
      if (!updated.alive) {
        setTimeout(() => router.replace(`/obituary?id=${updated.id}`), 1400);
      }
    } catch (e: any) {
      console.warn(e);
    } finally {
      setActing(false);
    }
  };

  const decide = async (optionIdx: number) => {
    if (!life || acting) return;
    setActing(true);
    try {
      const updated = await api.decide(life.id, optionIdx);
      setLife(updated);
    } catch (e: any) {
      console.warn(e);
    } finally {
      setActing(false);
    }
  };

  const openActions = async () => {
    if (!life) return;
    setShowActions(true);
    setActionsLoading(true);
    try {
      const { actions: a } = await api.getActions(life.id);
      setActions(a);
    } catch (e) { console.warn(e); }
    finally { setActionsLoading(false); }
  };

  const runAction = async (actionId: string) => {
    if (!life || acting) return;
    setActing(true);
    try {
      const updated = await api.doAction(life.id, actionId);
      setLife(updated);
      // refresh actions
      const { actions: a } = await api.getActions(life.id);
      setActions(a);
    } catch (e: any) {
      const msg = (e?.message || "").toLowerCase();
      if (msg.includes("suficiente este año")) {
        alert("Ya has hecho 4 acciones este año. Avanza el año.");
      } else {
        console.warn(e);
      }
    } finally {
      setActing(false);
    }
  };

  const shareLife = async () => {
    if (!life) return;
    try {
      const { text } = await api.share(life.id);
      if (Platform.OS === "web") {
        if (navigator?.clipboard) {
          await navigator.clipboard.writeText(text);
          alert("Historia copiada al portapapeles");
        }
      } else {
        await Share.share({ message: text });
      }
    } catch (e) { console.warn(e); }
  };

  if (loading || !life) {
    return (
      <View style={styles.loadingWrap}>
        <ActivityIndicator color={theme.colors.accent} />
      </View>
    );
  }

  const pd = life.pending_decision;

  return (
    <View style={styles.root}>
      <SafeAreaView edges={["top"]} style={styles.headerSafe}>
        <View style={styles.header}>
          <TouchableOpacity testID="back-btn" onPress={() => router.replace("/")} style={styles.iconBtn}>
            <Text style={styles.iconTxt}>‹</Text>
          </TouchableOpacity>
          <View style={{ flex: 1, alignItems: "center" }}>
            <Text style={styles.headerName} numberOfLines={1}>{life.nombre}</Text>
            <Text style={styles.headerMeta}>{life.age} años · {life.ciudad}</Text>
          </View>
          <TouchableOpacity testID="character-btn" onPress={() => setShowCharacter(true)} style={styles.iconBtn}>
            <Text style={styles.iconTxtSmall}>★</Text>
          </TouchableOpacity>
          <TouchableOpacity testID="stats-btn" onPress={() => setShowStats(true)} style={styles.iconBtn}>
            <Text style={styles.iconTxtSmall}>≡</Text>
          </TouchableOpacity>
        </View>
      </SafeAreaView>

      <LinearGradient colors={[theme.colors.bg, "transparent"]} style={styles.fadeTop} pointerEvents="none" />

      <ScrollView
        ref={scrollRef}
        style={styles.scroll}
        contentContainerStyle={{ paddingHorizontal: 24, paddingTop: 16, paddingBottom: pd ? 40 : 160 }}
        testID="life-timeline"
      >
        {life.events.map((ev, i) => (
          <EventCard key={ev.id} ev={ev} index={i} />
        ))}

        {pd && (
          <Animated.View entering={FadeInDown.duration(900)} style={styles.decisionCard} testID="decision-card">
            <Text style={styles.decisionOverline}>Encrucijada · {pd.age} años</Text>
            <Text style={styles.decisionQuestion}>{pd.decision_question}</Text>
            {pd.decision_options?.map((op, idx) => (
              <TouchableOpacity
                key={idx}
                style={styles.decisionBtn}
                onPress={() => decide(idx)}
                disabled={acting}
                testID={`decision-option-${idx}`}
                activeOpacity={0.75}
              >
                <Text style={styles.decisionBtnTxt}>{op.texto}</Text>
              </TouchableOpacity>
            ))}
          </Animated.View>
        )}

        {!life.alive && (
          <Animated.View entering={FadeIn.duration(1200)} style={styles.deathBlock}>
            <Text style={styles.chapterTitle}>Fin</Text>
            <Text style={styles.eventText}>Moriste por {life.cause_of_death}.</Text>
            <TouchableOpacity testID="open-obituary-btn" style={[styles.decisionBtn, { marginTop: 20 }]} onPress={() => router.replace(`/obituary?id=${life.id}`)}>
              <Text style={styles.decisionBtnTxt}>Leer obituario</Text>
            </TouchableOpacity>
          </Animated.View>
        )}
      </ScrollView>

      {life.alive && !pd && (
        <LinearGradient colors={["transparent", theme.colors.bg]} style={[styles.bottomBar, { paddingBottom: Math.max(insets.bottom, 16) }]} pointerEvents="box-none">
          <View style={styles.bottomRow}>
            <TouchableOpacity
              testID="actions-btn"
              style={styles.actionsBtn}
              onPress={openActions}
              disabled={acting}
              activeOpacity={0.85}
            >
              <Text style={styles.actionsBtnTxt}>Acciones</Text>
            </TouchableOpacity>
            <TouchableOpacity
              testID="age-up-btn"
              style={[styles.ageUpBtn, acting && { opacity: 0.6 }]}
              onPress={ageUp}
              disabled={acting}
              activeOpacity={0.85}
            >
              {acting ? (
                <ActivityIndicator color={theme.colors.accentInk} />
              ) : (
                <Text style={styles.ageUpTxt}>+1 año</Text>
              )}
            </TouchableOpacity>
          </View>
        </LinearGradient>
      )}

      {/* Stats Modal */}
      <Modal visible={showStats} transparent animationType="fade" onRequestClose={() => setShowStats(false)}>
        <View style={styles.modalBack}>
          <View style={styles.modalCard} testID="stats-modal">
            <Text style={styles.modalTitle}>Estado</Text>
            <StatBar label="Salud" value={life.stats.salud} />
            <StatBar label="Felicidad" value={life.stats.felicidad} />
            <StatBar label="Salud mental" value={life.stats.salud_mental} />
            <StatBar label="Inteligencia" value={life.stats.inteligencia} />
            <StatBar label="Apariencia" value={life.stats.apariencia} />
            <StatBar label="Talento" value={life.stats.talento} />
            <StatBar label="Dinero" value={life.stats.dinero} money />
            <TouchableOpacity style={styles.modalClose} onPress={() => setShowStats(false)}>
              <Text style={styles.modalCloseTxt}>Cerrar</Text>
            </TouchableOpacity>
            <TouchableOpacity style={[styles.modalClose, { marginTop: 8 }]} onPress={shareLife} testID="share-btn">
              <Text style={styles.modalCloseTxt}>Compartir historia</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>

      {/* Character Modal */}
      <Modal visible={showCharacter} transparent animationType="fade" onRequestClose={() => setShowCharacter(false)}>
        <View style={styles.modalBack}>
          <ScrollView style={{ maxHeight: "85%" }}>
            <View style={styles.modalCard} testID="character-modal">
              <Text style={styles.modalTitle}>{life.nombre}</Text>
              <Text style={styles.charLine}>Nació en {life.ciudad}, {life.pais} · {life.year_born}</Text>
              <Text style={styles.charLine}>Cultura {life.cultura}</Text>
              <Text style={styles.charLine}>Clase social: {life.clase_social}</Text>
              <View style={styles.dividerThin} />
              <Text style={styles.charLabel}>Familia</Text>
              <Text style={styles.charLine}>Padre: {life.padre}</Text>
              <Text style={styles.charLine}>Madre: {life.madre}</Text>
              <Text style={styles.charLine}>Padres: {life.relacion_padres}</Text>
              {life.hermanos.length > 0 && (
                <Text style={styles.charLine}>Hermanos: {life.hermanos.join(", ")}</Text>
              )}
              <View style={styles.dividerThin} />
              <Text style={styles.charLabel}>Personalidad</Text>
              <Text style={styles.charLine}>{life.personalidad.join(" · ")}</Text>
              <Text style={styles.charLabel}>Talento innato</Text>
              <Text style={styles.charLine}>{life.talento_innato}</Text>
              <TouchableOpacity style={styles.modalClose} onPress={() => setShowCharacter(false)}>
                <Text style={styles.modalCloseTxt}>Cerrar</Text>
              </TouchableOpacity>
            </View>
          </ScrollView>
        </View>
      </Modal>

      {/* Actions Modal */}
      <Modal visible={showActions} transparent animationType="slide" onRequestClose={() => setShowActions(false)}>
        <View style={styles.actionsBack}>
          <View style={styles.actionsSheet} testID="actions-modal">
            <View style={styles.actionsHeader}>
              <Text style={styles.modalTitle}>Acciones</Text>
              <Text style={styles.actionsSubtitle}>
                {(life.flags?.acciones_este_anio ?? 0)}/4 este año · {life.age} años
              </Text>
            </View>
            {actionsLoading ? (
              <ActivityIndicator color={theme.colors.accent} style={{ marginVertical: 32 }} />
            ) : actions.length === 0 ? (
              <Text style={styles.charLine}>No hay acciones disponibles ahora.</Text>
            ) : (
              <ScrollView style={{ maxHeight: 520 }}>
                {Array.from(new Set(actions.map(a => a.categoria))).map((cat) => (
                  <View key={cat} style={{ marginBottom: 18 }}>
                    <Text style={styles.charLabel}>{cat}</Text>
                    {actions.filter(a => a.categoria === cat).map((a) => (
                      <TouchableOpacity
                        key={a.id}
                        style={styles.actionItem}
                        onPress={() => runAction(a.id)}
                        disabled={acting}
                        testID={`action-${a.id}`}
                        activeOpacity={0.7}
                      >
                        <Text style={styles.actionEmoji}>{a.emoji}</Text>
                        <View style={{ flex: 1 }}>
                          <Text style={styles.actionLabel}>{a.label}</Text>
                          {a.cost > 0 && (
                            <Text style={styles.actionCost}>-${a.cost.toLocaleString("es-ES")}</Text>
                          )}
                        </View>
                      </TouchableOpacity>
                    ))}
                  </View>
                ))}
              </ScrollView>
            )}
            <TouchableOpacity style={styles.modalClose} onPress={() => setShowActions(false)}>
              <Text style={styles.modalCloseTxt}>Cerrar</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: theme.colors.bg },
  loadingWrap: { flex: 1, backgroundColor: theme.colors.bg, justifyContent: "center", alignItems: "center" },
  headerSafe: { backgroundColor: theme.colors.bg },
  header: {
    flexDirection: "row", alignItems: "center", paddingHorizontal: 16, paddingVertical: 14,
    borderBottomWidth: 1, borderBottomColor: theme.colors.borderSubtle,
  },
  iconBtn: { width: 44, height: 44, justifyContent: "center", alignItems: "center" },
  iconTxt: { color: theme.colors.textPrimary, fontSize: 32, fontFamily: theme.font.body, lineHeight: 32 },
  iconTxtSmall: { color: theme.colors.textPrimary, fontSize: 20, fontFamily: theme.font.body },
  headerName: { fontFamily: theme.font.heading, color: theme.colors.textPrimary, fontSize: 18 },
  headerMeta: { fontFamily: theme.font.body, color: theme.colors.textSecondary, fontSize: 12, marginTop: 2, letterSpacing: 0.5 },
  fadeTop: { position: "absolute", left: 0, right: 0, top: 60, height: 24, zIndex: 2 },
  scroll: { flex: 1 },
  chapterBlock: { alignItems: "center", paddingVertical: 28 },
  chapterLine: { width: 1, height: 32, backgroundColor: theme.colors.borderAccent },
  chapterAge: {
    fontFamily: theme.font.bodyMedium, color: theme.colors.accent, fontSize: 11,
    letterSpacing: 2, textTransform: "uppercase", marginVertical: 12,
  },
  chapterTitle: { fontFamily: theme.font.heading, color: theme.colors.textPrimary, fontSize: 36, letterSpacing: -0.5, textAlign: "center" },
  chapterText: {
    fontFamily: theme.font.headingItalic, color: theme.colors.textSecondary, fontSize: 16, lineHeight: 26,
    textAlign: "center", marginTop: 16, marginBottom: 16, maxWidth: 360,
  },
  eventCard: {
    flexDirection: "row", backgroundColor: theme.colors.surface, borderWidth: 1,
    borderColor: theme.colors.borderSubtle, borderRadius: 8, marginBottom: 14, overflow: "hidden",
  },
  eventStripe: { width: 3 },
  eventBody: { flex: 1, padding: 18 },
  eventMeta: {
    fontFamily: theme.font.bodyMedium, color: theme.colors.textMuted, fontSize: 11,
    letterSpacing: 1.5, textTransform: "uppercase", marginBottom: 8,
  },
  eventTitle: { fontFamily: theme.font.heading, color: theme.colors.textPrimary, fontSize: 20, lineHeight: 26, marginBottom: 6 },
  eventText: { fontFamily: theme.font.body, color: theme.colors.textSecondary, fontSize: 15, lineHeight: 24 },
  deltaRow: { flexDirection: "row", flexWrap: "wrap", marginTop: 12, gap: 12 },
  deltaChip: { fontFamily: theme.font.bodyMedium, fontSize: 11, letterSpacing: 0.5, textTransform: "lowercase" },
  decisionCard: {
    backgroundColor: theme.colors.surfaceElevated, borderWidth: 1, borderColor: theme.colors.borderAccent,
    borderRadius: 12, padding: 22, marginTop: 12, marginBottom: 24,
  },
  decisionOverline: { fontFamily: theme.font.bodyMedium, color: theme.colors.accent, fontSize: 11, letterSpacing: 2, textTransform: "uppercase", marginBottom: 14 },
  decisionQuestion: { fontFamily: theme.font.heading, color: theme.colors.textPrimary, fontSize: 22, lineHeight: 30, marginBottom: 20 },
  decisionBtn: {
    borderWidth: 1, borderColor: "rgba(235, 229, 217, 0.18)", borderRadius: theme.radius.pill,
    paddingVertical: 14, paddingHorizontal: 20, marginTop: 10,
  },
  decisionBtnTxt: { fontFamily: theme.font.bodyMedium, color: theme.colors.textPrimary, fontSize: 14, textAlign: "center", letterSpacing: 0.5 },
  deathBlock: { alignItems: "center", paddingVertical: 48 },
  bottomBar: {
    position: "absolute", left: 0, right: 0, bottom: 0, paddingTop: 48,
    paddingHorizontal: 24, alignItems: "center",
  },
  bottomRow: { flexDirection: "row", gap: 10, width: "100%", maxWidth: 400 },
  actionsBtn: {
    flex: 1, height: 56, borderRadius: 28, borderWidth: 1, borderColor: theme.colors.borderAccent,
    justifyContent: "center", alignItems: "center", backgroundColor: theme.colors.surface,
  },
  actionsBtnTxt: {
    fontFamily: theme.font.bodyMedium, fontSize: 13, letterSpacing: 2,
    textTransform: "uppercase", color: theme.colors.textPrimary,
  },
  ageUpBtn: {
    backgroundColor: theme.colors.accent, flex: 1, height: 56, borderRadius: 28,
    justifyContent: "center", alignItems: "center",
  },
  ageUpTxt: {
    fontFamily: theme.font.bodyMedium, fontSize: 15, letterSpacing: 3,
    textTransform: "uppercase", color: theme.colors.accentInk,
  },
  statRow: { marginBottom: 18 },
  statLabelRow: { flexDirection: "row", justifyContent: "space-between", marginBottom: 6 },
  statLabel: { fontFamily: theme.font.bodyMedium, color: theme.colors.textSecondary, fontSize: 12, letterSpacing: 1.5, textTransform: "uppercase" },
  statValue: { fontFamily: theme.font.bodyMedium, color: theme.colors.textPrimary, fontSize: 13 },
  statTrack: { height: 2, backgroundColor: "rgba(235,229,217,0.1)", borderRadius: 1 },
  statFill: { height: 2, backgroundColor: theme.colors.accent, borderRadius: 1 },
  modalBack: { flex: 1, backgroundColor: theme.colors.overlay, justifyContent: "center", padding: 24 },
  modalCard: { backgroundColor: theme.colors.surface, borderRadius: 12, padding: 28, borderWidth: 1, borderColor: theme.colors.borderSubtle },
  modalTitle: { fontFamily: theme.font.heading, color: theme.colors.textPrimary, fontSize: 28, marginBottom: 20 },
  modalClose: { marginTop: 20, borderWidth: 1, borderColor: theme.colors.borderAccent, paddingVertical: 12, borderRadius: theme.radius.pill, alignItems: "center" },
  modalCloseTxt: { fontFamily: theme.font.bodyMedium, color: theme.colors.textPrimary, fontSize: 13, letterSpacing: 1.5, textTransform: "uppercase" },
  charLine: { fontFamily: theme.font.body, color: theme.colors.textSecondary, fontSize: 14, lineHeight: 22, marginBottom: 4 },
  charLabel: { fontFamily: theme.font.bodyMedium, color: theme.colors.accent, fontSize: 11, letterSpacing: 2, textTransform: "uppercase", marginBottom: 6, marginTop: 10 },
  dividerThin: { height: 1, backgroundColor: theme.colors.borderSubtle, marginVertical: 14 },
  actionsBack: { flex: 1, backgroundColor: theme.colors.overlay, justifyContent: "flex-end" },
  actionsSheet: {
    backgroundColor: theme.colors.surface, borderTopLeftRadius: 20, borderTopRightRadius: 20,
    padding: 24, borderWidth: 1, borderColor: theme.colors.borderSubtle, maxHeight: "85%",
  },
  actionsHeader: { marginBottom: 16 },
  actionsSubtitle: { fontFamily: theme.font.body, color: theme.colors.textSecondary, fontSize: 12, marginTop: 4 },
  actionItem: {
    flexDirection: "row", alignItems: "center", paddingVertical: 12, paddingHorizontal: 14,
    borderWidth: 1, borderColor: theme.colors.borderSubtle, borderRadius: 10, marginBottom: 8,
    backgroundColor: theme.colors.surfaceElevated,
  },
  actionEmoji: { fontSize: 22, marginRight: 14 },
  actionLabel: { fontFamily: theme.font.bodyMedium, color: theme.colors.textPrimary, fontSize: 15 },
  actionCost: { fontFamily: theme.font.body, color: theme.colors.accent, fontSize: 12, marginTop: 2 },
});
