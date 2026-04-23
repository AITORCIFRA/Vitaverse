# Vitaverse — Simulador de Vida estilo BitLife (cinematográfico)

## Estado
**MVP + Fase 1** completada. Próxima fase: multijugador online.

## Resumen
Vitaverse es un simulador de vida en español que combina la mecánica de decisiones de BitLife con narrativa literaria generada por GPT‑5.2. El jugador puede ejecutar varias acciones al año antes de pulsar +1 año.

## Funcionalidades entregadas
### Fase 0 – MVP
- Creación procedural de personaje con 130+ países/ciudades, 7 clases sociales, familia, personalidad, talento innato.
- Narrativa de nacimiento literaria generada con GPT‑5.2.
- Age‑up año a año con 1–2 eventos por etapa + transiciones de capítulo cinematográficas.
- Decisiones tipo encrucijada con consecuencias permanentes en stats.
- Muerte probabilística + obituario AI personalizado.
- Timeline tipo diario con franjas de color por emoción.
- Galería de vidas, compartir historia, modales de personaje y stats.

### Fase 1 – estilo BitLife
- **Rename a Vitaverse** (título cabe en una línea).
- **130+ países/ciudades reales** (México, España, Argentina, Japón, Corea, Alemania, Italia, India, Brasil, Egipto, Sudáfrica, Australia, etc.).
- **Sistema de Acciones** con 8 categorías y 25+ acciones:
  - **Relaciones**: hablar padres, pedir dinero, hacer amigos, ligar, casarse.
  - **Educación / Trabajo**: estudiar, pedir beca, buscar empleo, pedir ascenso.
  - **Salud**: gimnasio, artes marciales (jiu‑jitsu / boxeo / karate), meditar, médico.
  - **Compras**: coche usado, coche de lujo, casa, mascota.
  - **Crimen**: hurtar, estafar online, robar coche, unirse a banda → cárcel real.
  - **Legal**: pagar multas, contratar abogado.
  - **Fama**: vídeo viral, streaming, lanzar canción (followers + dinero).
- **Restricciones por edad, stats, dinero y flags** (no puedes comprar coche a los 3 años, no ligar a los 2, etc.).
- **Máx 4 acciones por año** antes de pasar el tiempo. Contador visible.
- **Prisión real**: robar coche / unirse a banda puede llevar a cárcel con años de condena; en cárcel solo acciones Legales disponibles.
- **Salario anual automático** si tienes trabajo.
- **Stats ampliados**: karma, fama, reputación, notoriedad criminal.

## Pruebas
- Backend: **9/9 + 9/9 pytest** pasan.
- Frontend: flujo Acciones verificado manualmente (modal carga 8+ acciones a los 10 años con categorías Relaciones/Educación/Salud).

## Stack
- Backend: FastAPI + MongoDB + emergentintegrations (GPT‑5.2).
- Frontend: Expo Router + react‑native‑reanimated + expo‑linear‑gradient + Playfair Display / IBM Plex Sans.

## Siguiente fase (propuesta)
1. Multijugador online (compartir vidas en vivo, retar amigos).
2. Hijos jugables — continuar con descendientes al morir.
3. Política, negocios, bolsa / cripto.
4. Karma / suerte / reputación con efectos visibles.
5. Más acciones: deportes profesionales, militar, adopción, viajes, universidad con carreras.
