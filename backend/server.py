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
    {"pais": "México", "ciudad": "Guadalajara", "cultura": "tapatía"},
    {"pais": "México", "ciudad": "Monterrey", "cultura": "regiomontana"},
    {"pais": "España", "ciudad": "Madrid", "cultura": "ibérica europea"},
    {"pais": "España", "ciudad": "Barcelona", "cultura": "catalana"},
    {"pais": "España", "ciudad": "Valencia", "cultura": "valenciana"},
    {"pais": "Argentina", "ciudad": "Buenos Aires", "cultura": "rioplatense"},
    {"pais": "Argentina", "ciudad": "Córdoba", "cultura": "cordobesa"},
    {"pais": "Colombia", "ciudad": "Bogotá", "cultura": "cachaca andina"},
    {"pais": "Colombia", "ciudad": "Medellín", "cultura": "paisa"},
    {"pais": "Colombia", "ciudad": "Cali", "cultura": "caleña caribeña"},
    {"pais": "Chile", "ciudad": "Santiago", "cultura": "chilena"},
    {"pais": "Chile", "ciudad": "Valparaíso", "cultura": "costera chilena"},
    {"pais": "Perú", "ciudad": "Lima", "cultura": "limeña"},
    {"pais": "Perú", "ciudad": "Cusco", "cultura": "andina quechua"},
    {"pais": "Ecuador", "ciudad": "Quito", "cultura": "quiteña andina"},
    {"pais": "Venezuela", "ciudad": "Caracas", "cultura": "caraqueña"},
    {"pais": "Bolivia", "ciudad": "La Paz", "cultura": "altiplánica aymara"},
    {"pais": "Paraguay", "ciudad": "Asunción", "cultura": "guaraní-española"},
    {"pais": "Uruguay", "ciudad": "Montevideo", "cultura": "oriental del plata"},
    {"pais": "Brasil", "ciudad": "São Paulo", "cultura": "paulista"},
    {"pais": "Brasil", "ciudad": "Río de Janeiro", "cultura": "carioca"},
    {"pais": "Brasil", "ciudad": "Salvador", "cultura": "afrobrasileña"},
    {"pais": "Estados Unidos", "ciudad": "Nueva York", "cultura": "neoyorkina"},
    {"pais": "Estados Unidos", "ciudad": "Los Ángeles", "cultura": "angelina"},
    {"pais": "Estados Unidos", "ciudad": "Nueva Orleans", "cultura": "sureña criolla"},
    {"pais": "Estados Unidos", "ciudad": "Chicago", "cultura": "midwest industrial"},
    {"pais": "Canadá", "ciudad": "Toronto", "cultura": "anglocanadiense"},
    {"pais": "Canadá", "ciudad": "Montreal", "cultura": "francocanadiense"},
    {"pais": "Guatemala", "ciudad": "Ciudad de Guatemala", "cultura": "chapina maya"},
    {"pais": "Honduras", "ciudad": "Tegucigalpa", "cultura": "catracha"},
    {"pais": "El Salvador", "ciudad": "San Salvador", "cultura": "salvadoreña"},
    {"pais": "Nicaragua", "ciudad": "Managua", "cultura": "nicaragüense"},
    {"pais": "Costa Rica", "ciudad": "San José", "cultura": "tica"},
    {"pais": "Panamá", "ciudad": "Ciudad de Panamá", "cultura": "canalera"},
    {"pais": "Cuba", "ciudad": "La Habana", "cultura": "habanera caribeña"},
    {"pais": "República Dominicana", "ciudad": "Santo Domingo", "cultura": "dominicana"},
    {"pais": "Puerto Rico", "ciudad": "San Juan", "cultura": "boricua"},
    {"pais": "Haití", "ciudad": "Puerto Príncipe", "cultura": "haitiana criolla"},
    {"pais": "Jamaica", "ciudad": "Kingston", "cultura": "jamaicana rasta"},
    {"pais": "Francia", "ciudad": "París", "cultura": "parisina"},
    {"pais": "Francia", "ciudad": "Lyon", "cultura": "lionesa"},
    {"pais": "Francia", "ciudad": "Marsella", "cultura": "mediterránea francesa"},
    {"pais": "Italia", "ciudad": "Roma", "cultura": "romana"},
    {"pais": "Italia", "ciudad": "Milán", "cultura": "milanesa lombarda"},
    {"pais": "Italia", "ciudad": "Nápoles", "cultura": "napolitana"},
    {"pais": "Italia", "ciudad": "Florencia", "cultura": "toscana"},
    {"pais": "Portugal", "ciudad": "Lisboa", "cultura": "lisboeta"},
    {"pais": "Portugal", "ciudad": "Oporto", "cultura": "portuense"},
    {"pais": "Alemania", "ciudad": "Berlín", "cultura": "berlinesa"},
    {"pais": "Alemania", "ciudad": "Múnich", "cultura": "bávara"},
    {"pais": "Alemania", "ciudad": "Hamburgo", "cultura": "hanseática"},
    {"pais": "Reino Unido", "ciudad": "Londres", "cultura": "londinense"},
    {"pais": "Reino Unido", "ciudad": "Manchester", "cultura": "mancuniana"},
    {"pais": "Reino Unido", "ciudad": "Edimburgo", "cultura": "escocesa"},
    {"pais": "Irlanda", "ciudad": "Dublín", "cultura": "irlandesa"},
    {"pais": "Irlanda", "ciudad": "Galway", "cultura": "celta atlántica"},
    {"pais": "Países Bajos", "ciudad": "Ámsterdam", "cultura": "neerlandesa"},
    {"pais": "Bélgica", "ciudad": "Bruselas", "cultura": "belga"},
    {"pais": "Suiza", "ciudad": "Zúrich", "cultura": "suizo-alemana"},
    {"pais": "Suiza", "ciudad": "Ginebra", "cultura": "ginebrina francófona"},
    {"pais": "Austria", "ciudad": "Viena", "cultura": "vienesa"},
    {"pais": "Suecia", "ciudad": "Estocolmo", "cultura": "sueca"},
    {"pais": "Noruega", "ciudad": "Oslo", "cultura": "noruega"},
    {"pais": "Dinamarca", "ciudad": "Copenhague", "cultura": "danesa"},
    {"pais": "Finlandia", "ciudad": "Helsinki", "cultura": "finlandesa"},
    {"pais": "Islandia", "ciudad": "Reikiavik", "cultura": "islandesa nórdica"},
    {"pais": "Polonia", "ciudad": "Varsovia", "cultura": "polaca"},
    {"pais": "República Checa", "ciudad": "Praga", "cultura": "bohemia"},
    {"pais": "Hungría", "ciudad": "Budapest", "cultura": "magiar"},
    {"pais": "Rumanía", "ciudad": "Bucarest", "cultura": "rumana"},
    {"pais": "Grecia", "ciudad": "Atenas", "cultura": "helénica"},
    {"pais": "Turquía", "ciudad": "Estambul", "cultura": "turca"},
    {"pais": "Rusia", "ciudad": "Moscú", "cultura": "rusa"},
    {"pais": "Rusia", "ciudad": "San Petersburgo", "cultura": "petersburguesa"},
    {"pais": "Ucrania", "ciudad": "Kiev", "cultura": "ucraniana"},
    {"pais": "Serbia", "ciudad": "Belgrado", "cultura": "serbia"},
    {"pais": "Croacia", "ciudad": "Zagreb", "cultura": "croata"},
    {"pais": "Bulgaria", "ciudad": "Sofía", "cultura": "búlgara"},
    {"pais": "Japón", "ciudad": "Tokio", "cultura": "tokiota"},
    {"pais": "Japón", "ciudad": "Kioto", "cultura": "tradicional japonesa"},
    {"pais": "Japón", "ciudad": "Osaka", "cultura": "osaka-kansai"},
    {"pais": "Corea del Sur", "ciudad": "Seúl", "cultura": "coreana urbana"},
    {"pais": "China", "ciudad": "Pekín", "cultura": "pequinesa"},
    {"pais": "China", "ciudad": "Shanghái", "cultura": "shanghainesa"},
    {"pais": "Taiwán", "ciudad": "Taipéi", "cultura": "taiwanesa"},
    {"pais": "Hong Kong", "ciudad": "Hong Kong", "cultura": "cantonesa urbana"},
    {"pais": "Vietnam", "ciudad": "Hanói", "cultura": "vietnamita"},
    {"pais": "Tailandia", "ciudad": "Bangkok", "cultura": "tailandesa"},
    {"pais": "Indonesia", "ciudad": "Yakarta", "cultura": "javanesa"},
    {"pais": "Filipinas", "ciudad": "Manila", "cultura": "filipina"},
    {"pais": "Singapur", "ciudad": "Singapur", "cultura": "singapurense"},
    {"pais": "Malasia", "ciudad": "Kuala Lumpur", "cultura": "malaya"},
    {"pais": "India", "ciudad": "Bombay", "cultura": "marathi"},
    {"pais": "India", "ciudad": "Nueva Delhi", "cultura": "norteña india"},
    {"pais": "India", "ciudad": "Jaipur", "cultura": "rajasthaní"},
    {"pais": "India", "ciudad": "Bangalore", "cultura": "karnataka"},
    {"pais": "Pakistán", "ciudad": "Karachi", "cultura": "sindhi urbana"},
    {"pais": "Bangladés", "ciudad": "Daca", "cultura": "bengalí"},
    {"pais": "Nepal", "ciudad": "Katmandú", "cultura": "nepalí himalaya"},
    {"pais": "Sri Lanka", "ciudad": "Colombo", "cultura": "cingalesa"},
    {"pais": "Irán", "ciudad": "Teherán", "cultura": "persa"},
    {"pais": "Irak", "ciudad": "Bagdad", "cultura": "árabe mesopotámica"},
    {"pais": "Arabia Saudita", "ciudad": "Riad", "cultura": "saudí wahabí"},
    {"pais": "Emiratos Árabes Unidos", "ciudad": "Dubái", "cultura": "emiratí moderna"},
    {"pais": "Qatar", "ciudad": "Doha", "cultura": "qatarí"},
    {"pais": "Líbano", "ciudad": "Beirut", "cultura": "libanesa levantina"},
    {"pais": "Israel", "ciudad": "Tel Aviv", "cultura": "israelí moderna"},
    {"pais": "Israel", "ciudad": "Jerusalén", "cultura": "religiosa mixta"},
    {"pais": "Jordania", "ciudad": "Amán", "cultura": "jordana"},
    {"pais": "Palestina", "ciudad": "Ramala", "cultura": "palestina"},
    {"pais": "Egipto", "ciudad": "El Cairo", "cultura": "egipcia árabe"},
    {"pais": "Marruecos", "ciudad": "Marrakech", "cultura": "marroquí bereber"},
    {"pais": "Marruecos", "ciudad": "Fez", "cultura": "magrebí árabe"},
    {"pais": "Argelia", "ciudad": "Argel", "cultura": "argelina magrebí"},
    {"pais": "Túnez", "ciudad": "Túnez", "cultura": "tunecina"},
    {"pais": "Sudáfrica", "ciudad": "Ciudad del Cabo", "cultura": "sudafricana diversa"},
    {"pais": "Sudáfrica", "ciudad": "Johannesburgo", "cultura": "jozi urbana"},
    {"pais": "Nigeria", "ciudad": "Lagos", "cultura": "yoruba urbana"},
    {"pais": "Kenia", "ciudad": "Nairobi", "cultura": "kikuyu swahili"},
    {"pais": "Etiopía", "ciudad": "Adís Abeba", "cultura": "amhara"},
    {"pais": "Ghana", "ciudad": "Acra", "cultura": "ashanti akán"},
    {"pais": "Senegal", "ciudad": "Dakar", "cultura": "wólof"},
    {"pais": "Australia", "ciudad": "Sídney", "cultura": "australiana costera"},
    {"pais": "Australia", "ciudad": "Melbourne", "cultura": "melburnesa"},
    {"pais": "Nueva Zelanda", "ciudad": "Auckland", "cultura": "kiwi maorí"},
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
        "karma": 0,
        "fama": 0,
        "reputacion": 50,
        "notoriedad_criminal": 0,
    })
    flags: Dict[str, Any] = Field(default_factory=lambda: {
        "en_prision": False,
        "anios_prision_restantes": 0,
        "multas_pendientes": 0,
        "trabajo": None,
        "salario": 0,
        "estudios": "ninguno",
        "en_universidad": False,
        "coches": [],
        "artes_marciales": None,
        "followers": 0,
        "acciones_este_anio": 0,
    })
    events: List[LifeEvent] = Field(default_factory=list)
    pending_decision: Optional[LifeEvent] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CreateLifeRequest(BaseModel):
    nombre: Optional[str] = None
    genero: Optional[str] = None  # "m" | "f" | "random"


class DecisionRequest(BaseModel):
    option_index: int


class ActionRequest(BaseModel):
    action_id: str


# ============================================================
# ACTIONS (BitLife-style) — each year player can do several
# ============================================================

# An action returns a list of possible outcomes (each with weight)
# Outcomes: {texto, stats, emotion, flags_update}
ACTIONS: List[Dict[str, Any]] = [
    # ---------- RELACIONES ----------
    {"id": "hablar_padres", "categoria": "Relaciones", "label": "Hablar con tus padres", "emoji": "💬",
     "min_age": 3, "cost": 0,
     "outcomes": [
         {"w": 6, "texto": "Charlas largas con tus padres. Te sientes escuchado.", "stats": {"felicidad": 4, "salud_mental": 3, "reputacion": 1}, "emotion": "good"},
         {"w": 3, "texto": "Discuten por tonterías. Te encierras en tu cuarto.", "stats": {"felicidad": -4, "salud_mental": -3}, "emotion": "bad"},
         {"w": 1, "texto": "Te confiesan un secreto familiar que te cambia la forma de verlos.", "stats": {"inteligencia": 3, "salud_mental": -2}, "emotion": "milestone"},
     ]},
    {"id": "pedir_dinero_padres", "categoria": "Relaciones", "label": "Pedir dinero a tus padres", "emoji": "💸",
     "min_age": 5, "max_age": 28, "cost": 0,
     "outcomes": [
         {"w": 4, "texto": "Te dan algo de dinero sin problema.", "stats": {"dinero": 200, "felicidad": 3}, "emotion": "good"},
         {"w": 3, "texto": "Te dan una pequeña mesada.", "stats": {"dinero": 50}, "emotion": "neutral"},
         {"w": 3, "texto": "Te regañan por pedir dinero sin haberlo ganado.", "stats": {"felicidad": -3, "reputacion": -2}, "emotion": "bad"},
     ]},
    {"id": "hacer_amigo", "categoria": "Relaciones", "label": "Intentar hacer un amigo", "emoji": "🤝",
     "min_age": 5, "cost": 0,
     "outcomes": [
         {"w": 5, "texto": "Conoces a alguien que parece sincero. Empiezan a hablar cada día.", "stats": {"felicidad": 5, "salud_mental": 2, "reputacion": 2}, "emotion": "milestone"},
         {"w": 3, "texto": "Hablas con alguien pero no conectáis mucho.", "stats": {"felicidad": 1}, "emotion": "neutral"},
         {"w": 2, "texto": "Te rechazan delante de todos. Vergüenza pura.", "stats": {"felicidad": -5, "salud_mental": -3}, "emotion": "bad"},
     ]},
    {"id": "ligar", "categoria": "Relaciones", "label": "Intentar ligar", "emoji": "💘",
     "min_age": 13, "cost": 0,
     "outcomes": [
         {"w": 4, "texto": "Consigues una cita. Intercambiáis números.", "stats": {"felicidad": 6, "apariencia": 1, "reputacion": 2}, "emotion": "good"},
         {"w": 3, "texto": "Te rechazan con elegancia. Sobrevives.", "stats": {"felicidad": -2}, "emotion": "neutral"},
         {"w": 2, "texto": "Haces el ridículo. Tus amigos no te dejarán olvidarlo.", "stats": {"felicidad": -5, "reputacion": -3}, "emotion": "bad"},
         {"w": 1, "texto": "Empiezas una relación seria.", "stats": {"felicidad": 10, "salud_mental": 4}, "emotion": "milestone"},
     ]},
    {"id": "casarse", "categoria": "Relaciones", "label": "Proponer matrimonio", "emoji": "💍",
     "min_age": 18, "cost": 3000,
     "outcomes": [
         {"w": 6, "texto": "Dice que sí. Una boda íntima con familia cercana.", "stats": {"felicidad": 15, "reputacion": 5}, "emotion": "milestone"},
         {"w": 2, "texto": "Dice que aún no. La relación se enfría.", "stats": {"felicidad": -8, "salud_mental": -4}, "emotion": "bad"},
     ]},

    # ---------- EDUCACIÓN / TRABAJO ----------
    {"id": "estudiar_mas", "categoria": "Educación", "label": "Estudiar más fuerte", "emoji": "📚",
     "min_age": 6, "cost": 0,
     "outcomes": [
         {"w": 6, "texto": "Pasas semanas estudiando. Tus notas suben.", "stats": {"inteligencia": 5, "felicidad": -1}, "emotion": "good"},
         {"w": 3, "texto": "Te esfuerzas pero el profesor no lo valora.", "stats": {"inteligencia": 2, "salud_mental": -2}, "emotion": "neutral"},
         {"w": 1, "texto": "Burnout académico: lloras encima de un libro.", "stats": {"inteligencia": 3, "salud_mental": -5}, "emotion": "bad"},
     ]},
    {"id": "pedir_beca", "categoria": "Educación", "label": "Solicitar una beca", "emoji": "🎓",
     "min_age": 14, "require_stat": {"inteligencia": 55}, "cost": 0,
     "outcomes": [
         {"w": 4, "texto": "¡Te conceden la beca! Matrícula y libros cubiertos.", "stats": {"dinero": 6000, "felicidad": 8, "reputacion": 4}, "emotion": "milestone"},
         {"w": 5, "texto": "Te la deniegan. Sigue intentándolo.", "stats": {"felicidad": -3}, "emotion": "bad"},
     ]},
    {"id": "buscar_empleo", "categoria": "Trabajo", "label": "Buscar empleo", "emoji": "💼",
     "min_age": 16, "cost": 0,
     "outcomes": [
         {"w": 4, "texto": "Consigues un trabajo de camarero. Horarios duros, propinas decentes.", "stats": {"dinero": 1200, "felicidad": 2}, "emotion": "good", "flags": {"trabajo": "camarero", "salario": 1200}},
         {"w": 3, "texto": "Te contratan como dependiente en una tienda.", "stats": {"dinero": 1400}, "emotion": "good", "flags": {"trabajo": "dependiente", "salario": 1400}},
         {"w": 2, "texto": "Rechazan tu CV en todas partes.", "stats": {"felicidad": -4, "salud_mental": -2}, "emotion": "bad"},
         {"w": 1, "texto": "Consigues una oferta junior en una oficina.", "stats": {"dinero": 2500, "reputacion": 2}, "emotion": "milestone", "flags": {"trabajo": "administrativo", "salario": 2500}},
     ]},
    {"id": "pedir_ascenso", "categoria": "Trabajo", "label": "Pedir ascenso", "emoji": "📈",
     "min_age": 18, "require_flag": "trabajo", "cost": 0,
     "outcomes": [
         {"w": 4, "texto": "Te suben el sueldo. La vida cambia un poco.", "stats": {"dinero": 3000, "felicidad": 6, "reputacion": 3}, "emotion": "milestone", "flags": {"salario_delta": 500}},
         {"w": 5, "texto": "Te dicen que 'el próximo trimestre'. No te lo crees.", "stats": {"felicidad": -3}, "emotion": "neutral"},
         {"w": 1, "texto": "Tu jefe se ofende. Te despiden al día siguiente.", "stats": {"felicidad": -8, "dinero": -500}, "emotion": "trauma", "flags": {"trabajo": None, "salario": 0}},
     ]},

    # ---------- SALUD / DEPORTE ----------
    {"id": "ir_gym", "categoria": "Salud", "label": "Ir al gimnasio", "emoji": "🏋️",
     "min_age": 14, "cost": 40,
     "outcomes": [
         {"w": 7, "texto": "Sudor, constancia, músculos. Te sientes mejor.", "stats": {"salud": 4, "apariencia": 3, "felicidad": 2}, "emotion": "good"},
         {"w": 2, "texto": "Te lesionas haciendo peso mal.", "stats": {"salud": -6}, "emotion": "bad"},
     ]},
    {"id": "artes_marciales", "categoria": "Salud", "label": "Apuntarte a artes marciales", "emoji": "🥋",
     "min_age": 7, "cost": 300,
     "outcomes": [
         {"w": 5, "texto": "Aprendes los fundamentos del jiu-jitsu. Disciplina y respeto.", "stats": {"salud": 5, "talento": 6, "salud_mental": 3}, "emotion": "milestone", "flags": {"artes_marciales": "jiu-jitsu"}},
         {"w": 3, "texto": "Empiezas boxeo. Te lo tomas muy en serio.", "stats": {"salud": 6, "talento": 5, "apariencia": 2}, "emotion": "milestone", "flags": {"artes_marciales": "boxeo"}},
         {"w": 2, "texto": "Karate. Tu sensei cree en ti.", "stats": {"salud": 4, "talento": 4, "salud_mental": 4}, "emotion": "good", "flags": {"artes_marciales": "karate"}},
     ]},
    {"id": "meditar", "categoria": "Salud", "label": "Meditar", "emoji": "🧘",
     "min_age": 10, "cost": 0,
     "outcomes": [
         {"w": 8, "texto": "Respiras. El ruido baja un poco.", "stats": {"salud_mental": 5, "felicidad": 2}, "emotion": "good"},
         {"w": 2, "texto": "No consigues concentrarte y te frustras.", "stats": {"salud_mental": -1}, "emotion": "neutral"},
     ]},
    {"id": "ir_medico", "categoria": "Salud", "label": "Ir al médico", "emoji": "🩺",
     "min_age": 5, "cost": 80,
     "outcomes": [
         {"w": 5, "texto": "Chequeo rutinario. Estás bien.", "stats": {"salud": 3, "salud_mental": 2}, "emotion": "neutral"},
         {"w": 2, "texto": "Te detectan algo a tiempo. Tratamiento exitoso.", "stats": {"salud": 8, "dinero": -500}, "emotion": "milestone"},
         {"w": 1, "texto": "Mala noticia: algo crónico.", "stats": {"salud": -6, "salud_mental": -4}, "emotion": "trauma"},
     ]},

    # ---------- COMPRAS ----------
    {"id": "comprar_coche_usado", "categoria": "Compras", "label": "Comprar coche usado", "emoji": "🚗",
     "min_age": 18, "cost": 3500,
     "outcomes": [
         {"w": 7, "texto": "Un compacto usado. Huele a aire fresco y a independencia.", "stats": {"felicidad": 6, "apariencia": 1}, "emotion": "milestone", "flags": {"coche_add": "compacto usado"}},
         {"w": 2, "texto": "Te venden un limón. Se avería en una semana.", "stats": {"felicidad": -6, "dinero": -800}, "emotion": "bad"},
     ]},
    {"id": "comprar_coche_lujo", "categoria": "Compras", "label": "Comprar coche de lujo", "emoji": "🏎️",
     "min_age": 25, "cost": 80000,
     "outcomes": [
         {"w": 8, "texto": "Un deportivo. Los vecinos miran. Tú finges que no lo notas.", "stats": {"felicidad": 10, "apariencia": 5, "reputacion": 5, "fama": 3}, "emotion": "milestone", "flags": {"coche_add": "deportivo de lujo"}},
         {"w": 2, "texto": "Tienes el coche pero te arrepientes del gasto.", "stats": {"felicidad": -3, "salud_mental": -3}, "emotion": "bad", "flags": {"coche_add": "deportivo de lujo"}},
     ]},
    {"id": "comprar_casa", "categoria": "Compras", "label": "Comprar una casa", "emoji": "🏠",
     "min_age": 21, "cost": 60000,
     "outcomes": [
         {"w": 8, "texto": "Firmas la hipoteca. Las llaves pesan más de lo que parecía.", "stats": {"felicidad": 12, "reputacion": 4}, "emotion": "milestone"},
         {"w": 2, "texto": "Encuentras humedades tras firmar. Pesadilla burocrática.", "stats": {"felicidad": -4, "dinero": -5000}, "emotion": "bad"},
     ]},
    {"id": "adoptar_mascota", "categoria": "Compras", "label": "Adoptar una mascota", "emoji": "🐶",
     "min_age": 10, "cost": 150,
     "outcomes": [
         {"w": 9, "texto": "Un perro rescatado. Te cambia la vida.", "stats": {"felicidad": 10, "salud_mental": 6}, "emotion": "milestone"},
         {"w": 1, "texto": "Un gato antisocial que te odia pero lo quieres igual.", "stats": {"felicidad": 4}, "emotion": "good"},
     ]},

    # ---------- CRIMEN ----------
    {"id": "hurtar_tienda", "categoria": "Crimen", "label": "Hurtar en una tienda", "emoji": "🧤",
     "min_age": 12, "cost": 0,
     "outcomes": [
         {"w": 5, "texto": "Te llevas algo pequeño. Adrenalina pura.", "stats": {"dinero": 80, "karma": -3, "notoriedad_criminal": 3, "felicidad": 2}, "emotion": "neutral"},
         {"w": 4, "texto": "Te pilla el guardia. Advertencia fuerte. Llaman a tus padres.", "stats": {"reputacion": -5, "karma": -3, "felicidad": -5}, "emotion": "bad"},
         {"w": 1, "texto": "Te detienen. Multa y fichaje.", "stats": {"dinero": -300, "karma": -5, "notoriedad_criminal": 10, "reputacion": -8}, "emotion": "trauma", "flags": {"multas_add": 300}},
     ]},
    {"id": "estafar", "categoria": "Crimen", "label": "Hacer una estafa online", "emoji": "💻",
     "min_age": 15, "require_stat": {"inteligencia": 55}, "cost": 0,
     "outcomes": [
         {"w": 4, "texto": "Sacas dinero rápido. Nadie te detecta.", "stats": {"dinero": 2500, "karma": -6, "notoriedad_criminal": 8}, "emotion": "good"},
         {"w": 4, "texto": "Te rastrean el IP. Te queda una demanda encima.", "stats": {"dinero": -1000, "karma": -6, "notoriedad_criminal": 20, "reputacion": -10}, "emotion": "trauma", "flags": {"multas_add": 2000}},
         {"w": 2, "texto": "Operación fallida. Cero beneficios, cero rastro.", "stats": {"felicidad": -2}, "emotion": "neutral"},
     ]},
    {"id": "robar_coche", "categoria": "Crimen", "label": "Robar un coche", "emoji": "🚘",
     "min_age": 16, "cost": 0,
     "outcomes": [
         {"w": 3, "texto": "Te lo llevas limpio. Lo vendes a un desguace.", "stats": {"dinero": 4000, "karma": -10, "notoriedad_criminal": 18}, "emotion": "good"},
         {"w": 5, "texto": "La policía te persigue. Te atrapan. Cárcel preventiva.", "stats": {"felicidad": -15, "reputacion": -20, "karma": -10, "notoriedad_criminal": 35}, "emotion": "trauma", "flags": {"prision": 2}},
         {"w": 2, "texto": "La alarma te delata. Huyes a pie, aterrado.", "stats": {"salud_mental": -6}, "emotion": "bad"},
     ]},
    {"id": "unirse_banda", "categoria": "Crimen", "label": "Unirte a una banda", "emoji": "🩸",
     "min_age": 17, "cost": 0,
     "outcomes": [
         {"w": 4, "texto": "Te aceptan. Encargos pequeños al principio. Dinero rápido.", "stats": {"dinero": 3000, "karma": -8, "notoriedad_criminal": 20, "reputacion": -8}, "emotion": "neutral"},
         {"w": 3, "texto": "Te delatan. Redada. Te llevan esposado.", "stats": {"felicidad": -20, "karma": -10, "notoriedad_criminal": 40, "reputacion": -25}, "emotion": "trauma", "flags": {"prision": 4}},
         {"w": 2, "texto": "Te hieren en una pelea de territorio.", "stats": {"salud": -25, "salud_mental": -10}, "emotion": "trauma"},
     ]},

    # ---------- LEGAL ----------
    {"id": "pagar_multas", "categoria": "Legal", "label": "Pagar multas pendientes", "emoji": "⚖️",
     "min_age": 18, "require_flag": "multas_pendientes", "cost": 0,
     "outcomes": [
         {"w": 10, "texto": "Saldas las multas. Respiras tranquilo.", "stats": {"felicidad": 4, "reputacion": 3}, "emotion": "good", "flags": {"multas_clear": True}},
     ]},
    {"id": "abogado", "categoria": "Legal", "label": "Contratar un abogado", "emoji": "👨\u200d⚖️",
     "min_age": 16, "cost": 1500,
     "outcomes": [
         {"w": 6, "texto": "El abogado limpia parte de tus problemas legales.", "stats": {"notoriedad_criminal": -15, "reputacion": 4}, "emotion": "good"},
         {"w": 4, "texto": "El abogado te lleva el dinero y apenas hace nada.", "stats": {"felicidad": -4}, "emotion": "bad"},
     ]},

    # ---------- FAMA ----------
    {"id": "subir_video", "categoria": "Fama", "label": "Subir un vídeo viral", "emoji": "📱",
     "min_age": 12, "cost": 0,
     "outcomes": [
         {"w": 3, "texto": "¡Se hace viral! Miles de seguidores en un día.", "stats": {"fama": 12, "felicidad": 8, "reputacion": 4}, "emotion": "milestone", "flags": {"followers_add": 15000}},
         {"w": 5, "texto": "Pocas vistas, pocos likes. Mañana será otro día.", "stats": {"fama": 1}, "emotion": "neutral", "flags": {"followers_add": 200}},
         {"w": 2, "texto": "Cancelación total: un comentario viejo resurge.", "stats": {"fama": -5, "reputacion": -8, "salud_mental": -6}, "emotion": "trauma"},
     ]},
    {"id": "streaming", "categoria": "Fama", "label": "Hacer streaming", "emoji": "🎥",
     "min_age": 13, "cost": 0,
     "outcomes": [
         {"w": 6, "texto": "Tres horas frente a cámara. Crecen los suscriptores.", "stats": {"fama": 4, "dinero": 150}, "emotion": "good", "flags": {"followers_add": 500}},
         {"w": 3, "texto": "Trolls en el chat. Desanimado.", "stats": {"salud_mental": -3, "fama": 1}, "emotion": "bad"},
         {"w": 1, "texto": "Un clip tuyo explota en redes.", "stats": {"fama": 10, "dinero": 600}, "emotion": "milestone", "flags": {"followers_add": 8000}},
     ]},
    {"id": "lanzar_cancion", "categoria": "Fama", "label": "Lanzar una canción", "emoji": "🎵",
     "min_age": 15, "cost": 500,
     "outcomes": [
         {"w": 4, "texto": "Algunos la escuchan. Críticas mixtas.", "stats": {"fama": 3, "talento": 2}, "emotion": "neutral"},
         {"w": 2, "texto": "¡Hit! Entra en listas locales.", "stats": {"fama": 15, "dinero": 5000, "talento": 5}, "emotion": "milestone", "flags": {"followers_add": 20000}},
         {"w": 4, "texto": "Nadie la escucha. Silencio vergonzoso.", "stats": {"fama": -2, "felicidad": -3}, "emotion": "bad"},
     ]},
]


def list_actions_for(life: Life) -> List[Dict[str, Any]]:
    out = []
    flags = life.flags or {}
    in_jail = flags.get("en_prision", False)
    for a in ACTIONS:
        if life.age < a.get("min_age", 0):
            continue
        if "max_age" in a and life.age > a["max_age"]:
            continue
        if a.get("cost", 0) > 0 and life.stats.get("dinero", 0) < a["cost"]:
            continue
        if "require_stat" in a:
            ok = True
            for k, v in a["require_stat"].items():
                if life.stats.get(k, 0) < v:
                    ok = False
                    break
            if not ok:
                continue
        if "require_flag" in a:
            rf = a["require_flag"]
            if rf == "trabajo" and not flags.get("trabajo"):
                continue
            if rf == "multas_pendientes" and flags.get("multas_pendientes", 0) <= 0:
                continue
        # block most actions if in jail except legal ones
        if in_jail and a["categoria"] not in ("Legal",):
            continue
        out.append({"id": a["id"], "categoria": a["categoria"], "label": a["label"], "emoji": a["emoji"], "cost": a.get("cost", 0)})
    return out


def apply_flags_update(life: Life, flags_update: Dict[str, Any]):
    f = life.flags or {}
    if "trabajo" in flags_update:
        f["trabajo"] = flags_update["trabajo"]
    if "salario" in flags_update:
        f["salario"] = flags_update["salario"]
    if "salario_delta" in flags_update:
        f["salario"] = f.get("salario", 0) + flags_update["salario_delta"]
    if "coche_add" in flags_update:
        lista = f.get("coches", []) or []
        lista.append(flags_update["coche_add"])
        f["coches"] = lista
    if "artes_marciales" in flags_update:
        f["artes_marciales"] = flags_update["artes_marciales"]
    if "followers_add" in flags_update:
        f["followers"] = f.get("followers", 0) + flags_update["followers_add"]
    if "multas_add" in flags_update:
        f["multas_pendientes"] = f.get("multas_pendientes", 0) + flags_update["multas_add"]
    if flags_update.get("multas_clear"):
        f["multas_pendientes"] = 0
    if "prision" in flags_update:
        f["en_prision"] = True
        f["anios_prision_restantes"] = max(f.get("anios_prision_restantes", 0), flags_update["prision"])
    life.flags = f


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

    # reset per-year counter
    life.flags["acciones_este_anio"] = 0

    # prison decrement
    if life.flags.get("en_prision"):
        life.flags["anios_prision_restantes"] = max(0, life.flags.get("anios_prision_restantes", 0) - 1)
        if life.flags["anios_prision_restantes"] == 0:
            life.flags["en_prision"] = False
            life.events.append(LifeEvent(
                age=new_age, year=new_year,
                titulo="Libertad", texto="Sales de prisión. El aire de fuera sabe distinto.",
                emotion="milestone",
            ))

    # annual salary income
    sal = life.flags.get("salario", 0) or 0
    if sal and not life.flags.get("en_prision"):
        life.stats["dinero"] = life.stats.get("dinero", 0) + sal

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


@api_router.get("/life/{life_id}/actions")
async def get_actions(life_id: str):
    doc = await db.lives.find_one({"id": life_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Life not found")
    life = Life(**doc)
    if not life.alive:
        return {"actions": []}
    return {"actions": list_actions_for(life)}


@api_router.post("/life/{life_id}/action", response_model=Life)
async def do_action(life_id: str, req: ActionRequest):
    doc = await db.lives.find_one({"id": life_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Life not found")
    life = Life(**doc)
    if not life.alive:
        raise HTTPException(400, "Esta vida ya terminó")
    if life.pending_decision:
        raise HTTPException(400, "Hay una decisión pendiente")
    action = next((a for a in ACTIONS if a["id"] == req.action_id), None)
    if not action:
        raise HTTPException(404, "Acción no encontrada")
    # validate availability
    if list_actions_for(life) and not any(a["id"] == action["id"] for a in list_actions_for(life)):
        raise HTTPException(400, "Acción no disponible en este momento")
    # limit actions per year
    if life.flags.get("acciones_este_anio", 0) >= 4:
        raise HTTPException(400, "Ya has hecho suficiente este año. Avanza un año.")
    # pay cost
    cost = action.get("cost", 0)
    if cost > 0:
        life.stats["dinero"] = life.stats.get("dinero", 0) - cost
    # pick outcome
    outcomes = action["outcomes"]
    weights = [o.get("w", 1) for o in outcomes]
    chosen = random.choices(outcomes, weights=weights, k=1)[0]
    apply_stats(life.stats, chosen.get("stats", {}))
    if "flags" in chosen:
        apply_flags_update(life, chosen["flags"])
    life.events.append(LifeEvent(
        age=life.age, year=life.current_year,
        titulo=f"{action['emoji']} {action['label']}",
        texto=chosen["texto"],
        stats_delta=chosen.get("stats", {}),
        emotion=chosen.get("emotion", "neutral"),
    ))
    life.flags["acciones_este_anio"] = life.flags.get("acciones_este_anio", 0) + 1
    await db.lives.replace_one({"id": life.id}, life.model_dump(mode="json"))
    return life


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
