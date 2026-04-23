from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import random
import uuid
import asyncio
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone

from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ============================================================
# DATA: procedural content for the life simulator (in Spanish)
# ============================================================

COUNTRIES = [
    {"pais": "México", "ciudad": "Ciudad de México", "cultura": "mestiza latinoamericana"},
    {"pais": "España", "ciudad": "Madrid", "cultura": "ibérica europea"},
    {"pais": "Argentina", "ciudad": "Buenos Aires", "cultura": "rioplatense"},
    {"pais": "Colombia", "ciudad": "Medellín", "cultura": "paisa caribeña"},
    {"pais": "Japón", "ciudad": "Kioto", "cultura": "tradicional japonesa"},
    {"pais": "Francia", "ciudad": "Lyon", "cultura": "francesa provincial"},
    {"pais": "Italia", "ciudad": "Nápoles", "cultura": "mediterránea italiana"},
    {"pais": "Brasil", "ciudad": "Salvador", "cultura": "afrobrasileña"},
    {"pais": "Chile", "ciudad": "Valparaíso", "cultura": "costera chilena"},
    {"pais": "Perú", "ciudad": "Cusco", "cultura": "andina quechua"},
    {"pais": "Estados Unidos", "ciudad": "Nueva Orleans", "cultura": "sureña criolla"},
    {"pais": "Marruecos", "ciudad": "Fez", "cultura": "magrebí árabe"},
    {"pais": "India", "ciudad": "Jaipur", "cultura": "rajasthaní"},
    {"pais": "Irlanda", "ciudad": "Galway", "cultura": "celta atlántica"},
]

CLASES_SOCIALES = [
    {"clase": "pobreza", "dinero_inicial": 0, "descripcion": "una familia humilde que lucha cada día"},
    {"clase": "clase obrera", "dinero_inicial": 500, "descripcion": "una familia trabajadora honesta"},
    {"clase": "clase media baja", "dinero_inicial": 2000, "descripcion": "una familia modesta pero estable"},
    {"clase": "clase media", "dinero_inicial": 8000, "descripcion": "una familia acomodada sin lujos"},
    {"clase": "clase media alta", "dinero_inicial": 25000, "descripcion": "una familia próspera con comodidades"},
    {"clase": "clase alta", "dinero_inicial": 100000, "descripcion": "una familia adinerada"},
    {"clase": "élite", "dinero_inicial": 500000, "descripcion": "una dinastía privilegiada"},
]

NOMBRES_M = ["Mateo", "Diego", "Lucas", "Leo", "Ángel", "Tomás", "Rafael", "Samuel", "Noah", "Gabriel", "Hiroshi", "Étienne", "Giovanni", "Kwame", "Rohan"]
NOMBRES_F = ["Sofía", "Valentina", "Emma", "Lucía", "Aitana", "Julieta", "Camila", "Martina", "Amélie", "Chiara", "Yuki", "Ayesha", "Nadia", "Elena", "Fatima"]
APELLIDOS = ["García", "Rodríguez", "López", "Moreno", "Fernández", "Silva", "Rossi", "Dupont", "Tanaka", "Sharma", "O'Connor", "Abdelkader", "Nakamura"]

RASGOS_PERSONALIDAD = [
    "introvertido", "extrovertido", "empático", "ambicioso", "soñador", "pragmático",
    "rebelde", "leal", "curioso", "reservado", "generoso", "analítico", "creativo",
    "impulsivo", "tranquilo", "perfeccionista"
]

TALENTOS = ["música", "arte", "deporte", "matemáticas", "liderazgo", "escritura", "ciencia", "cocina", "actuación", "empatía"]

# Event library: keyed by life stage
# emotion: "milestone" | "good" | "bad" | "neutral" | "trauma"
EVENTOS = {
    "infancia": [
        {"titulo": "Primera palabra", "texto": "Tus padres lloran de emoción cuando dices '{padre}' por primera vez. El olor a café recién hecho impregna la mañana.", "stats": {"felicidad": 3}, "emotion": "milestone", "min": 1, "max": 2},
        {"titulo": "Un amigo imaginario", "texto": "Inventas a un amigo invisible llamado {ami}. Le cuentas todos tus secretos bajo la mesa del comedor.", "stats": {"inteligencia": 2, "felicidad": 2}, "emotion": "good", "min": 3, "max": 5},
        {"titulo": "Rodilla raspada", "texto": "Te caes de la bici. La sangre, el asfalto caliente, el abrazo de tu madre. Aprendes que el dolor también pasa.", "stats": {"salud": -3, "felicidad": -2}, "emotion": "bad", "min": 4, "max": 8},
        {"titulo": "Primer día de escuela", "texto": "El uniforme te queda grande. Un niño te sonríe en el recreo y le ofreces la mitad de tu sándwich. Ahí nace una amistad.", "stats": {"felicidad": 4, "inteligencia": 3}, "emotion": "milestone", "min": 5, "max": 6},
        {"titulo": "Descubres un talento", "texto": "En clase de música, la maestra nota que cantas mejor que el resto. Por un momento, te sientes especial.", "stats": {"felicidad": 5, "talento": 10}, "emotion": "good", "min": 6, "max": 11},
        {"titulo": "Pelea entre tus padres", "texto": "Los oyes gritar por la noche. Te tapas las orejas con la almohada. Algo dentro de ti aprende a desconfiar del silencio.", "stats": {"felicidad": -6, "salud_mental": -5}, "emotion": "trauma", "min": 5, "max": 11},
        {"titulo": "Un verano inolvidable", "texto": "Un verano entero en casa de tus abuelos. Sabores de fruta madura, cigarras, abrazos largos. Guardarás ese verano para siempre.", "stats": {"felicidad": 6, "salud": 2}, "emotion": "milestone", "min": 6, "max": 10},
        {"titulo": "Bullying escolar", "texto": "Un grupo de niños se burla de ti en el patio. La vergüenza se queda pegada a tu piel durante meses.", "stats": {"felicidad": -7, "salud_mental": -6}, "emotion": "trauma", "min": 7, "max": 12},
        {"titulo": "Libro favorito", "texto": "Lees tu primer libro largo. Te escondes bajo las sábanas con una linterna. Descubres que puedes vivir otras vidas entre páginas.", "stats": {"inteligencia": 6, "felicidad": 3}, "emotion": "good", "min": 8, "max": 12},
    ],
    "adolescencia": [
        {"titulo": "Primer amor", "texto": "Se llama {ami}. Te cruzaste su mirada en el pasillo y algo se rompió y se compuso a la vez. Ahora no puedes dormir.", "stats": {"felicidad": 8, "salud_mental": 3}, "emotion": "milestone", "min": 13, "max": 17},
        {"titulo": "Primer desamor", "texto": "Te deja por mensaje, sin explicación. Escuchas la misma canción 40 veces. El mundo parece estar en blanco y negro durante semanas.", "stats": {"felicidad": -9, "salud_mental": -7}, "emotion": "trauma", "min": 14, "max": 18},
        {"titulo": "Primera fiesta", "texto": "El sudor, el bajo de la música, un vaso de plástico con algo que te quema la garganta. Te sientes invencible y aterrado a la vez.", "stats": {"felicidad": 4, "salud": -2}, "emotion": "good", "min": 15, "max": 18},
        {"titulo": "Amistad profunda", "texto": "{ami} te escucha llorar a las 3 de la mañana sin juzgarte. Entiendes que hay personas que te salvan la vida sin saberlo.", "stats": {"felicidad": 7, "salud_mental": 6}, "emotion": "milestone", "min": 14, "max": 18},
        {"titulo": "Crisis existencial", "texto": "Una noche, mirando el techo, te preguntas para qué estás aquí. Nada tiene sentido. Todo tiene demasiado sentido.", "stats": {"salud_mental": -5, "inteligencia": 3}, "emotion": "bad", "min": 15, "max": 18},
        {"titulo": "Descubrimiento artístico", "texto": "Empiezas a escribir/tocar/pintar por las noches. Algo en ti necesita salir a toda costa.", "stats": {"talento": 8, "felicidad": 4}, "emotion": "good", "min": 13, "max": 18},
        {"titulo": "Traición de amigo", "texto": "Tu mejor amigo le cuenta a todos tu secreto más profundo. Aprendes que confiar duele diferente cuando viene de dentro del círculo.", "stats": {"felicidad": -8, "salud_mental": -6}, "emotion": "trauma", "min": 14, "max": 17},
        {"titulo": "Graduación", "texto": "Birrete al aire, fotos con quienes no volverás a ver. Un capítulo se cierra con un portazo suave.", "stats": {"felicidad": 6, "inteligencia": 5}, "emotion": "milestone", "min": 17, "max": 18},
    ],
    "juventud": [
        {"titulo": "Mudanza a otra ciudad", "texto": "Maletas, tren/avión, un cuarto vacío. La libertad huele a pintura fresca y a soledad.", "stats": {"felicidad": 3, "dinero": -2000}, "emotion": "milestone", "min": 19, "max": 24},
        {"titulo": "Universidad o trabajo", "texto": "Tu primer día en un mundo nuevo. Nadie sabe quién fuiste antes. Puedes reinventarte.", "stats": {"inteligencia": 8, "felicidad": 4}, "emotion": "milestone", "min": 18, "max": 22},
        {"titulo": "Relación seria", "texto": "{ami} y tú hablan de vivir juntos. Te asustas y te emocionas a la vez.", "stats": {"felicidad": 9, "salud_mental": 5}, "emotion": "milestone", "min": 20, "max": 29},
        {"titulo": "Ruptura dolorosa", "texto": "Reparten los libros, las plantas, los recuerdos. Te quedas con un apartamento que suena más vacío que nunca.", "stats": {"felicidad": -10, "salud_mental": -8}, "emotion": "trauma", "min": 22, "max": 30},
        {"titulo": "Viaje que te cambia", "texto": "Un viaje a {pais2} te rompe en pedazos y te recompone. Vuelves distinto. Nadie lo nota. Tú sí.", "stats": {"felicidad": 8, "inteligencia": 5, "dinero": -3000}, "emotion": "milestone", "min": 20, "max": 29},
        {"titulo": "Primer fracaso profesional", "texto": "Te despiden / te rechazan el proyecto / fracasa el emprendimiento. Aprendes que el fracaso tiene sabor a café frío a las 2pm.", "stats": {"felicidad": -6, "dinero": -5000, "salud_mental": -4}, "emotion": "bad", "min": 22, "max": 30},
        {"titulo": "Amigo de por vida", "texto": "Conoces a {ami} en circunstancias extrañas. Sabes inmediatamente que estará en tu funeral.", "stats": {"felicidad": 6, "salud_mental": 4}, "emotion": "milestone", "min": 19, "max": 29},
        {"titulo": "Ascenso inesperado", "texto": "Te ofrecen un puesto que no creías merecer. Por un segundo, te sientes un impostor. Al siguiente, lo aceptas.", "stats": {"dinero": 15000, "felicidad": 6}, "emotion": "good", "min": 24, "max": 30},
    ],
    "adultez_temprana": [
        {"titulo": "Matrimonio / compromiso profundo", "texto": "Dices 'sí'. No sabes si por amor, por costumbre, o por miedo a la soledad. Quizá las tres.", "stats": {"felicidad": 8, "dinero": -8000}, "emotion": "milestone", "min": 30, "max": 42},
        {"titulo": "Nacimiento de un hijo", "texto": "El llanto más pequeño que has oído te rompe el pecho. Te juras que harás cualquier cosa por ese ser humano.", "stats": {"felicidad": 12, "salud_mental": 5, "dinero": -3000}, "emotion": "milestone", "min": 30, "max": 42},
        {"titulo": "Enfermedad de un padre", "texto": "Llamada del hospital. Te tiemblan las manos. El mundo se reduce al beep de una máquina.", "stats": {"felicidad": -8, "salud_mental": -7}, "emotion": "trauma", "min": 32, "max": 45},
        {"titulo": "Crisis de los 30", "texto": "Te miras al espejo y no reconoces a quien soñaba a los 20. ¿Dónde se fue? ¿Se puede volver?", "stats": {"salud_mental": -4, "felicidad": -3}, "emotion": "bad", "min": 30, "max": 35},
        {"titulo": "Emprendimiento", "texto": "Dejas tu trabajo estable para apostar por un sueño. Duermes 4 horas. Te sientes vivo por primera vez en años.", "stats": {"felicidad": 5, "dinero": -10000}, "emotion": "good", "min": 30, "max": 42},
        {"titulo": "Amistad rota", "texto": "Discuten por algo que parece pequeño. Luego te das cuenta: llevaban años resentidos. Nunca vuelven a hablarse.", "stats": {"felicidad": -6, "salud_mental": -4}, "emotion": "bad", "min": 32, "max": 45},
        {"titulo": "Logro profesional", "texto": "Publicas/terminas/lanzas el proyecto que te obsesionaba. La satisfacción dura tres días. Luego: vacío.", "stats": {"dinero": 20000, "felicidad": 7}, "emotion": "milestone", "min": 32, "max": 45},
    ],
    "adultez_plena": [
        {"titulo": "Muerte de un padre", "texto": "El teléfono suena a las 4 am. Sabes antes de contestar. El mundo se parte en 'antes' y 'después'.", "stats": {"felicidad": -15, "salud_mental": -12}, "emotion": "trauma", "min": 45, "max": 60},
        {"titulo": "Hijo adolescente rebelde", "texto": "Tu hijo grita que te odia. Cierra la puerta. Sabes que volverá. Lo que no sabes es en cuánto tiempo.", "stats": {"felicidad": -5, "salud_mental": -3}, "emotion": "bad", "min": 45, "max": 58},
        {"titulo": "Crisis de los 50", "texto": "Empiezas a leer obituarios. A hacer listas de lo pendiente. El tiempo ya no es infinito.", "stats": {"salud_mental": -5, "inteligencia": 3}, "emotion": "bad", "min": 48, "max": 55},
        {"titulo": "Reinvento radical", "texto": "Renuncias a todo. Estudias algo nuevo. La gente te cree loco. Tú te crees libre por primera vez.", "stats": {"felicidad": 10, "dinero": -15000}, "emotion": "milestone", "min": 45, "max": 60},
        {"titulo": "Problema de salud serio", "texto": "Los análisis salen mal. La palabra 'tumor/corazón/tiroides' se queda suspendida entre tú y el doctor.", "stats": {"salud": -15, "salud_mental": -8, "dinero": -20000}, "emotion": "trauma", "min": 48, "max": 60},
        {"titulo": "Reconciliación inesperada", "texto": "Un amigo perdido hace 20 años te escribe. Se ven. Todo vuelve como si no hubiera pasado. Todo es distinto.", "stats": {"felicidad": 8, "salud_mental": 5}, "emotion": "good", "min": 45, "max": 60},
        {"titulo": "Éxito tardío", "texto": "Algo que hiciste hace años, de repente, te da frutos. El reconocimiento sabe mejor cuando ya no lo esperabas.", "stats": {"dinero": 40000, "felicidad": 9}, "emotion": "milestone", "min": 50, "max": 60},
    ],
    "vejez": [
        {"titulo": "Jubilación", "texto": "Último día de trabajo. Aplausos. Una caja con 30 años dentro. La casa suena distinta al día siguiente.", "stats": {"felicidad": 5, "salud_mental": -3}, "emotion": "milestone", "min": 60, "max": 68},
        {"titulo": "Nace un nieto", "texto": "Cargar a un nieto es cargar el futuro. Tus manos arrugadas, sus manos nuevas. Algo se cierra en círculo.", "stats": {"felicidad": 12, "salud_mental": 6}, "emotion": "milestone", "min": 60, "max": 80},
        {"titulo": "Muerte de un amigo de toda la vida", "texto": "En el funeral, miras las fotos. Piensas: 'él me conocía cuando yo creía en el futuro'.", "stats": {"felicidad": -10, "salud_mental": -8}, "emotion": "trauma", "min": 65, "max": 90},
        {"titulo": "Diagnóstico", "texto": "El doctor usa palabras suaves. Tú las traduces. Haces una lista mental de las cosas pendientes.", "stats": {"salud": -20, "salud_mental": -6}, "emotion": "trauma", "min": 65, "max": 90},
        {"titulo": "Viaje soñado", "texto": "Por fin visitas aquel lugar. Llueve. Lloras. Te ríes solo. Valió cada año de espera.", "stats": {"felicidad": 10, "dinero": -5000}, "emotion": "milestone", "min": 62, "max": 80},
        {"titulo": "Reconciliación final", "texto": "Llamas a alguien con quien no hablabas en décadas. La voz al otro lado tiembla. 'Pensé que nunca me perdonarías'.", "stats": {"felicidad": 9, "salud_mental": 8}, "emotion": "milestone", "min": 65, "max": 85},
        {"titulo": "Soledad", "texto": "Los días son largos. La casa, silenciosa. A veces hablas con los muebles. A veces con los muertos.", "stats": {"felicidad": -7, "salud_mental": -5}, "emotion": "bad", "min": 70, "max": 90},
        {"titulo": "Último proyecto", "texto": "Empiezas algo nuevo. Un libro. Un jardín. Una carta. Algo que te sobreviva aunque sea un poco.", "stats": {"felicidad": 8, "talento": 5}, "emotion": "good", "min": 65, "max": 90},
    ],
}

# Decisions trigger periodically
DECISIONES = {
    "adolescencia": [
        {
            "id": "d_drogas",
            "pregunta": "En la fiesta, alguien te ofrece probar algo que nunca has probado.",
            "opciones": [
                {"texto": "Aceptas, curiosidad", "stats": {"felicidad": 3, "salud": -5, "salud_mental": -3}, "consecuencia": "La noche se pone borrosa. Al día siguiente, algo en ti no vuelve del todo a su sitio."},
                {"texto": "Dices que no, firme", "stats": {"salud": 3, "salud_mental": 2}, "consecuencia": "Te quedas viendo el cielo en el balcón. Tus amigos regresan riendo. Tú te sientes más adulto que ellos."},
            ],
        },
        {
            "id": "d_estudios",
            "pregunta": "Tus padres quieren que estudies algo 'serio'. Tu corazón tira hacia el arte.",
            "opciones": [
                {"texto": "Sigue tu pasión artística", "stats": {"felicidad": 6, "dinero": -5000, "talento": 10}, "consecuencia": "Tus padres no entienden. Tú sí."},
                {"texto": "Acepta la carrera tradicional", "stats": {"felicidad": -3, "dinero": 5000, "inteligencia": 5}, "consecuencia": "Estudias. A veces te preguntas qué habría sido. Esa pregunta no te abandona nunca."},
            ],
        },
    ],
    "juventud": [
        {
            "id": "d_emigrar",
            "pregunta": "Te ofrecen un trabajo al otro lado del mundo. Pagan el doble. Lo dejas todo.",
            "opciones": [
                {"texto": "Emigra, empieza de cero", "stats": {"felicidad": 4, "dinero": 15000, "salud_mental": -4}, "consecuencia": "Descubres que la libertad pesa más de lo que parecía."},
                {"texto": "Quédate con los tuyos", "stats": {"felicidad": 3, "salud_mental": 3}, "consecuencia": "Un 'qué habría pasado si...' se instala en ti para toda la vida."},
            ],
        },
        {
            "id": "d_matrimonio",
            "pregunta": "Tu pareja te propone matrimonio. Sientes amor y miedo a partes iguales.",
            "opciones": [
                {"texto": "Acepta", "stats": {"felicidad": 8, "dinero": -8000}, "consecuencia": "Te casas. Los años dirán si fue la decisión correcta."},
                {"texto": "Pide tiempo", "stats": {"felicidad": -3, "salud_mental": 2}, "consecuencia": "Tu pareja lo entiende menos de lo que dice. Algo se agrieta."},
            ],
        },
    ],
    "adultez_temprana": [
        {
            "id": "d_hijos",
            "pregunta": "Tu pareja quiere tener hijos. Tú no estás seguro.",
            "opciones": [
                {"texto": "Tener hijos", "stats": {"felicidad": 10, "dinero": -15000, "salud_mental": -3}, "consecuencia": "Una vida entera cambia por un llanto pequeño."},
                {"texto": "No tener hijos", "stats": {"felicidad": 3, "salud_mental": -2, "dinero": 5000}, "consecuencia": "Aprendes a habitar silencios que otros nunca conocerán."},
            ],
        },
        {
            "id": "d_carrera",
            "pregunta": "Te ofrecen un puesto de director. Más dinero, menos vida.",
            "opciones": [
                {"texto": "Acepta el ascenso", "stats": {"dinero": 40000, "felicidad": -4, "salud": -4}, "consecuencia": "Ganas mucho. Pierdes algo que no sabías que tenías."},
                {"texto": "Rechaza", "stats": {"felicidad": 5, "salud": 3, "dinero": -5000}, "consecuencia": "Tus colegas no lo entienden. Tú duermes bien."},
            ],
        },
    ],
    "adultez_plena": [
        {
            "id": "d_divorcio",
            "pregunta": "Tu matrimonio es gris. Hay amor pero no pasión. Hay rutina pero no hogar.",
            "opciones": [
                {"texto": "Pedir el divorcio", "stats": {"felicidad": -5, "dinero": -30000, "salud_mental": -3}, "consecuencia": "Dueles, pero al fin respiras. Llevará años repararse."},
                {"texto": "Quédate e intenta arreglarlo", "stats": {"felicidad": 2, "salud_mental": -4}, "consecuencia": "Terapia. Lágrimas. A veces mejora. A veces solo se aprende a aguantar."},
            ],
        },
    ],
    "vejez": [
        {
            "id": "d_herencia",
            "pregunta": "Es hora de escribir el testamento. ¿Qué priorizas?",
            "opciones": [
                {"texto": "Repartir entre familia", "stats": {"felicidad": 5}, "consecuencia": "Tus herederos discutirán igual. Es parte del ritual."},
                {"texto": "Donar todo a una causa", "stats": {"felicidad": 10, "salud_mental": 5}, "consecuencia": "Tu familia se molesta. Tú sabes que dejas algo más grande que dinero."},
            ],
        },
    ],
}


def stage_for_age(age: int) -> str:
    if age <= 12: return "infancia"
    if age <= 18: return "adolescencia"
    if age <= 30: return "juventud"
    if age <= 45: return "adultez_temprana"
    if age <= 60: return "adultez_plena"
    return "vejez"


def stage_name_es(stage: str) -> str:
    return {
        "infancia": "Infancia",
        "adolescencia": "Adolescencia",
        "juventud": "Juventud",
        "adultez_temprana": "Adultez temprana",
        "adultez_plena": "Adultez plena",
        "vejez": "Vejez",
    }[stage]


# ============================================================
# MODELS
# ============================================================

class LifeEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    age: int
    year: int
    titulo: str
    texto: str
    stats_delta: Dict[str, int] = Field(default_factory=dict)
    emotion: str = "neutral"  # milestone | good | bad | neutral | trauma
    is_decision: bool = False
    decision_id: Optional[str] = None
    decision_question: Optional[str] = None
    decision_options: Optional[List[Dict[str, Any]]] = None
    chosen_option_index: Optional[int] = None
    is_chapter: bool = False
    chapter_name: Optional[str] = None


class Life(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    nombre: str
    genero: str  # "m" | "f"
    pais: str
    ciudad: str
    cultura: str
    clase_social: str
    clase_desc: str
    padre: str
    madre: str
    relacion_padres: str
    hermanos: List[str]
    personalidad: List[str]
    talento_innato: str
    nacimiento_narrativa: str
    age: int = 0
    year_born: int
    current_year: int
    alive: bool = True
    cause_of_death: Optional[str] = None
    obituario: Optional[str] = None
    stats: Dict[str, int] = Field(default_factory=lambda: {
        "salud": 80,
        "felicidad": 70,
        "inteligencia": 50,
        "apariencia": 50,
        "salud_mental": 70,
        "dinero": 0,
        "talento": 0,
    })
    events: List[LifeEvent] = Field(default_factory=list)
    pending_decision: Optional[LifeEvent] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CreateLifeRequest(BaseModel):
    nombre: Optional[str] = None
    genero: Optional[str] = None  # "m" | "f" | "random"


class DecisionRequest(BaseModel):
    option_index: int


# ============================================================
# GAME ENGINE
# ============================================================

def roll_character(req: CreateLifeRequest) -> Dict[str, Any]:
    gender = req.genero if req.genero in ("m", "f") else random.choice(["m", "f"])
    nombre = req.nombre or random.choice(NOMBRES_M if gender == "m" else NOMBRES_F)
    apellido = random.choice(APELLIDOS)
    pais_info = random.choice(COUNTRIES)
    clase = random.choice(CLASES_SOCIALES)
    padre = f"{random.choice(NOMBRES_M)} {apellido}"
    madre_apellido = random.choice(APELLIDOS)
    madre = f"{random.choice(NOMBRES_F)} {madre_apellido}"
    relaciones = ["un matrimonio estable y cariñoso", "una relación tensa pero funcional", "un matrimonio al borde del divorcio", "un amor profundo que todos envidian", "una relación complicada con altibajos", "un matrimonio de conveniencia", "un vínculo reciente tras un segundo matrimonio"]
    relacion = random.choice(relaciones)
    num_hermanos = random.choices([0, 1, 2, 3, 4], weights=[25, 35, 25, 10, 5])[0]
    hermanos = []
    for _ in range(num_hermanos):
        hg = random.choice(["m", "f"])
        hermanos.append(random.choice(NOMBRES_M if hg == "m" else NOMBRES_F))
    personalidad = random.sample(RASGOS_PERSONALIDAD, 3)
    talento = random.choice(TALENTOS)
    year_born = random.randint(1960, 2015)
    stats = {
        "salud": random.randint(60, 95),
        "felicidad": random.randint(50, 85),
        "inteligencia": random.randint(30, 80),
        "apariencia": random.randint(30, 90),
        "salud_mental": random.randint(60, 90),
        "dinero": clase["dinero_inicial"],
        "talento": random.randint(10, 40),
    }
    return {
        "nombre": f"{nombre} {apellido}",
        "genero": gender,
        "pais": pais_info["pais"],
        "ciudad": pais_info["ciudad"],
        "cultura": pais_info["cultura"],
        "clase_social": clase["clase"],
        "clase_desc": clase["descripcion"],
        "padre": padre,
        "madre": madre,
        "relacion_padres": relacion,
        "hermanos": hermanos,
        "personalidad": personalidad,
        "talento_innato": talento,
        "year_born": year_born,
        "stats": stats,
    }


async def ai_narrative(prompt: str, system: str = "Eres un narrador literario en español. Escribes con voz íntima, sensorial y cinematográfica. Nunca uses clichés. Evita los adjetivos vacíos. Devuelve SOLO el texto narrativo, sin encabezados.", max_chars: int = 900) -> str:
    """Generate narrative text via GPT-5.2 with timeout + fallback."""
    if not EMERGENT_LLM_KEY:
        return ""
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=str(uuid.uuid4()),
            system_message=system,
        ).with_model("openai", "gpt-5.2")
        msg = UserMessage(text=prompt)
        resp = await asyncio.wait_for(chat.send_message(msg), timeout=25.0)
        text = (resp or "").strip()
        if len(text) > max_chars:
            text = text[:max_chars].rsplit(".", 1)[0] + "."
        return text
    except Exception as e:
        logger.warning(f"AI narrative failed: {e}")
        return ""


async def generate_birth_narrative(life_dict: Dict[str, Any]) -> str:
    prompt = (
        f"Describe en 4-6 frases, con sensibilidad literaria, el nacimiento de un bebé llamado {life_dict['nombre']} "
        f"en {life_dict['ciudad']}, {life_dict['pais']}, en el año {life_dict['year_born']}. "
        f"La familia es {life_dict['clase_desc']}. Los padres, {life_dict['padre']} y {life_dict['madre']}, viven {life_dict['relacion_padres']}. "
        f"Incluye al menos un detalle sensorial (olor, sonido, clima) y una pequeña señal premonitoria. "
        f"Escribe en segunda persona ('tú naces')."
    )
    text = await ai_narrative(prompt)
    if not text:
        text = (
            f"Naces en {life_dict['ciudad']}, {life_dict['pais']}, un {random.choice(['amanecer nublado','mediodía de verano','noche de tormenta','atardecer dorado'])} del año {life_dict['year_born']}. "
            f"Tu madre, {life_dict['madre']}, llora de agotamiento y alegría. Tu padre, {life_dict['padre']}, te mira como quien mira un milagro que no esperaba merecer. "
            f"Eres parte de {life_dict['clase_desc']}. La radio suena lejos. Alguien reza en voz baja. Así empieza todo."
        )
    return text


def roll_event_for_age(age: int, stats: Dict[str, int]) -> Optional[Dict[str, Any]]:
    stage = stage_for_age(age)
    candidates = [e for e in EVENTOS.get(stage, []) if e["min"] <= age <= e["max"]]
    if not candidates:
        return None
    # bias: bad events more likely if salud_mental low
    weights = []
    for e in candidates:
        w = 1.0
        if e["emotion"] == "trauma" and stats.get("salud_mental", 70) < 40:
            w *= 2.0
        if e["emotion"] in ("good", "milestone") and stats.get("felicidad", 70) > 70:
            w *= 1.3
        weights.append(w)
    return random.choices(candidates, weights=weights, k=1)[0]


def apply_stats(stats: Dict[str, int], delta: Dict[str, int]):
    for k, v in delta.items():
        cur = stats.get(k, 0)
        stats[k] = cur + v
        if k != "dinero":
            stats[k] = max(0, min(100, stats[k]))


def roll_decision_for_age(age: int) -> Optional[Dict[str, Any]]:
    stage = stage_for_age(age)
    pool = DECISIONES.get(stage, [])
    if not pool:
        return None
    # 35% chance to trigger a decision year
    if random.random() < 0.35:
        return random.choice(pool)
    return None


def check_death(life: Life) -> Optional[str]:
    # death probability: rises with age and low health
    age = life.age
    salud = life.stats.get("salud", 50)
    base = 0.0
    if age >= 70:
        base = 0.04 + (age - 70) * 0.03
    elif age >= 60:
        base = 0.01
    if salud < 20:
        base += 0.2
    elif salud < 40:
        base += 0.05
    if age >= 95:
        base += 0.3
    if life.stats.get("salud_mental", 70) < 15:
        base += 0.08
    if random.random() < base:
        # pick cause
        if salud < 20:
            return random.choice(["un largo declive físico", "un infarto silencioso en la madrugada", "complicaciones de una enfermedad prolongada"])
        if life.stats.get("salud_mental", 70) < 15:
            return "una tristeza que el cuerpo ya no pudo sostener"
        if age >= 85:
            return "una muerte serena, mientras dormía"
        return random.choice(["un accidente inesperado", "un diagnóstico repentino", "una despedida tranquila rodeado de los tuyos"])
    if age >= 100:
        return "una muerte serena a los cien años cumplidos"
    return None


# ============================================================
# ROUTES
# ============================================================

@api_router.get("/")
async def root():
    return {"message": "VIDA API"}


@api_router.post("/life/create", response_model=Life)
async def create_life(req: CreateLifeRequest):
    char = roll_character(req)
    birth_narrative = await generate_birth_narrative(char)
    life = Life(
        **char,
        nacimiento_narrativa=birth_narrative,
        age=0,
        current_year=char["year_born"],
    )
    # initial chapter event
    chapter_event = LifeEvent(
        age=0,
        year=life.year_born,
        titulo=f"Así comienza la historia de {life.nombre}",
        texto=birth_narrative,
        emotion="milestone",
        is_chapter=True,
        chapter_name="Nacimiento",
    )
    life.events.append(chapter_event)
    await db.lives.insert_one(life.model_dump(mode="json"))
    return life


@api_router.get("/life/{life_id}", response_model=Life)
async def get_life(life_id: str):
    doc = await db.lives.find_one({"id": life_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Life not found")
    return Life(**doc)


@api_router.post("/life/{life_id}/age-up", response_model=Life)
async def age_up(life_id: str):
    doc = await db.lives.find_one({"id": life_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Life not found")
    life = Life(**doc)

    if not life.alive:
        raise HTTPException(400, "Esta vida ya terminó.")
    if life.pending_decision:
        raise HTTPException(400, "Hay una decisión pendiente que debes tomar antes de avanzar.")

    new_age = life.age + 1
    new_year = life.current_year + 1

    prev_stage = stage_for_age(life.age)
    new_stage = stage_for_age(new_age)
    new_events: List[LifeEvent] = []

    # Chapter transition
    if prev_stage != new_stage:
        new_events.append(LifeEvent(
            age=new_age,
            year=new_year,
            titulo=stage_name_es(new_stage),
            texto=f"Un nuevo capítulo se abre. Tienes {new_age} años.",
            emotion="milestone",
            is_chapter=True,
            chapter_name=stage_name_es(new_stage),
        ))

    # Roll 1-2 regular events
    num_events = random.choice([1, 1, 2])
    for _ in range(num_events):
        tpl = roll_event_for_age(new_age, life.stats)
        if not tpl:
            continue
        # substitute variables
        padre_name = life.padre.split(" ")[0]
        ami = random.choice(NOMBRES_M + NOMBRES_F)
        pais2 = random.choice([c["pais"] for c in COUNTRIES if c["pais"] != life.pais])
        texto = tpl["texto"].format(padre=padre_name, ami=ami, pais2=pais2)
        ev = LifeEvent(
            age=new_age,
            year=new_year,
            titulo=tpl["titulo"],
            texto=texto,
            stats_delta=tpl.get("stats", {}),
            emotion=tpl.get("emotion", "neutral"),
        )
        apply_stats(life.stats, ev.stats_delta)
        new_events.append(ev)

    # Roll decision
    pending = None
    decision = roll_decision_for_age(new_age)
    if decision:
        pending = LifeEvent(
            age=new_age,
            year=new_year,
            titulo="Encrucijada",
            texto=decision["pregunta"],
            is_decision=True,
            decision_id=decision["id"],
            decision_question=decision["pregunta"],
            decision_options=decision["opciones"],
            emotion="neutral",
        )

    life.events.extend(new_events)
    life.age = new_age
    life.current_year = new_year
    life.pending_decision = pending

    # AI flourish every 10 years or major milestone (async, best-effort)
    if new_age > 0 and (new_age % 10 == 0 or any(e.emotion == "milestone" for e in new_events)):
        try:
            recent = " ".join(e.titulo for e in new_events) or "un año más"
            flourish = await ai_narrative(
                f"Escribe 2-3 frases literarias, íntimas y sensoriales sobre {life.nombre} a los {new_age} años en {life.ciudad}. "
                f"Contexto reciente: {recent}. Personalidad: {', '.join(life.personalidad)}. "
                f"Evita clichés. Usa segunda persona.",
                max_chars=500,
            )
            if flourish:
                life.events.append(LifeEvent(
                    age=new_age,
                    year=new_year,
                    titulo="Una pausa",
                    texto=flourish,
                    emotion="neutral",
                ))
        except Exception:
            pass

    # Death check
    cause = check_death(life)
    if cause:
        life.alive = False
        life.cause_of_death = cause
        # AI obituary
        try:
            obit_prompt = (
                f"Escribe un obituario literario de 5-8 frases para {life.nombre}, nacido en {life.year_born} en {life.ciudad}, {life.pais}, "
                f"muerto a los {life.age} años por {cause}. Personalidad: {', '.join(life.personalidad)}. "
                f"Momentos clave: {', '.join([e.titulo for e in life.events[-12:] if not e.is_decision])}. "
                f"Tono: íntimo, sobrio, emocional. Menciona un detalle sensorial y un legado. No uses clichés."
            )
            obit = await ai_narrative(obit_prompt, max_chars=1200)
            if not obit:
                obit = f"{life.nombre} vivió {life.age} años. Nació en {life.ciudad} y partió por {cause}. Queda lo que amó, lo que rompió, lo que enseñó sin saberlo. Alguien aún recordará cómo sonreía."
        except Exception:
            obit = f"{life.nombre} vivió {life.age} años. Nació en {life.ciudad} y partió por {cause}."
        life.obituario = obit
        life.events.append(LifeEvent(
            age=life.age,
            year=life.current_year,
            titulo="Fin",
            texto=f"Mueres por {cause}.",
            emotion="trauma",
            is_chapter=True,
            chapter_name="Muerte",
        ))

    await db.lives.replace_one({"id": life.id}, life.model_dump(mode="json"))
    return life


@api_router.post("/life/{life_id}/decision", response_model=Life)
async def make_decision(life_id: str, req: DecisionRequest):
    doc = await db.lives.find_one({"id": life_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Life not found")
    life = Life(**doc)
    if not life.pending_decision:
        raise HTTPException(400, "No hay decisión pendiente")
    pd = life.pending_decision
    if not pd.decision_options or req.option_index >= len(pd.decision_options):
        raise HTTPException(400, "Opción inválida")
    option = pd.decision_options[req.option_index]
    apply_stats(life.stats, option.get("stats", {}))
    # record the decision event
    resolved = LifeEvent(
        age=pd.age,
        year=pd.year,
        titulo=f"Decisión: {pd.decision_question[:50]}",
        texto=f"Elegiste: {option['texto']}. {option['consecuencia']}",
        stats_delta=option.get("stats", {}),
        emotion="good" if sum(option.get("stats", {}).values()) >= 0 else "bad",
        is_decision=True,
        decision_id=pd.decision_id,
        chosen_option_index=req.option_index,
    )
    life.events.append(resolved)
    life.pending_decision = None
    await db.lives.replace_one({"id": life.id}, life.model_dump(mode="json"))
    return life


@api_router.get("/lives", response_model=List[Life])
async def list_lives():
    docs = await db.lives.find({}, {"_id": 0}).sort("created_at", -1).to_list(50)
    return [Life(**d) for d in docs]


@api_router.delete("/life/{life_id}")
async def delete_life(life_id: str):
    await db.lives.delete_one({"id": life_id})
    return {"ok": True}


@api_router.get("/life/{life_id}/share")
async def share_life(life_id: str):
    doc = await db.lives.find_one({"id": life_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Life not found")
    life = Life(**doc)
    milestones = [e for e in life.events if e.emotion == "milestone"][:8]
    lines = [
        f"✨ La vida de {life.nombre}",
        f"{life.year_born} — {life.current_year}  ·  {life.ciudad}, {life.pais}",
        f"Vivió {life.age} años como miembro de {life.clase_desc}.",
        "",
        "Momentos clave:",
    ]
    for m in milestones:
        lines.append(f"• {m.age} años — {m.titulo}")
    if life.obituario:
        lines.append("")
        lines.append(life.obituario)
    return {"text": "\n".join(lines)}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
