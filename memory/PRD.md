# VIDA — Simulador de Vida Cinematográfico

## Visión
Simulador de vida en español tipo BitLife, pero con profundidad emocional, narrativa literaria y decisiones con peso real. Genera una vida completa desde el nacimiento hasta la muerte a través de 8 etapas.

## Funcionalidades MVP (entregadas)
- **Creación de personaje procedural**: país, ciudad, cultura, clase social, familia (padres, hermanos), personalidad, talento innato, stats iniciales (salud, felicidad, salud mental, inteligencia, apariencia, talento, dinero).
- **Narrativa de nacimiento literaria** generada con GPT-5.2 (Emergent LLM Key).
- **Age-up año a año** con 1–2 eventos procedurales contextuales por etapa (infancia, adolescencia, juventud, adultez temprana, adultez plena, vejez).
- **Transiciones de capítulo** cinematográficas entre etapas vitales.
- **Decisiones** probabilísticas tipo encrucijada con consecuencias en stats reales.
- **Muerte probabilística** basada en edad + salud + salud mental, con **obituario AI** literario personalizado.
- **Timeline tipo diario** con franja de color por emoción (milestone / good / bad / trauma) y stats_delta visibles.
- **Galería** de vidas guardadas, modal de personaje, modal de stats, pantalla de obituario.
- **Compartir historia**: exporta hitos + obituario a texto para compartir.

## Stack
- Backend: FastAPI + MongoDB + emergentintegrations (GPT-5.2 vía Emergent LLM Key)
- Frontend: Expo Router + react-native-reanimated + expo-linear-gradient
- Tipografía: Playfair Display (emoción) + IBM Plex Sans (UI)
- Paleta: negra cálida + oro (#C9A873)

## Próximos pasos sugeridos
- Relaciones sociales persistentes (amigos/parejas con afinidad en tiempo)
- Más eventos por etapa, decisiones condicionadas por stats
- Pantalla de legado con árbol visual de hitos
