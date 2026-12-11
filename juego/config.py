"""Constantes globales: pantalla, paleta chicha, tiempos y reglas del juego."""
import os

# ---------------------------------------------------------------- pantalla
# Se dibuja todo en una resolución baja (pixel art) y pygame la escala a la ventana.
ANCHO, ALTO = 640, 360
FPS = 60
TITULO = "Tres Chismosos Hacen un Tigre"

HUD_ALTO = 26          # barra superior
TICKER_ALTO = 18       # barra de noticias inferior
ZONA_JUEGO = (0, HUD_ALTO, ANCHO, ALTO - HUD_ALTO - TICKER_ALTO)  # x, y, w, h

# ---------------------------------------------------------------- rutas
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTES = os.path.join(RAIZ, "assets", "fonts")
SONIDOS = os.path.join(RAIZ, "assets", "sonidos")

# ---------------------------------------------------------------- paleta chicha
# Inspirada en los carteles chicha de Lima: colores fosforescentes sobre negro.
NEGRO = (10, 8, 18)
BLANCO = (250, 248, 240)
FUCSIA = (255, 26, 140)
AMARILLO = (255, 230, 0)
VERDE = (57, 255, 20)
NARANJA = (255, 122, 0)
CELESTE = (0, 229, 255)
MORADO = (155, 48, 255)
ROJO = (235, 30, 45)
GRIS = (120, 118, 130)
GRIS_OSCURO = (40, 38, 52)
CHICHA = [FUCSIA, AMARILLO, VERDE, NARANJA, CELESTE, MORADO]

# Colores de creencia (0, 1, 2, 3 fuentes)
COLOR_CREENCIA = [GRIS, AMARILLO, NARANJA, FUCSIA]

# ---------------------------------------------------------------- reglas
FUENTES_PARA_CREER = 3        # ¡el proverbio! tres fuentes = tigre
VEL_REPORTERA = 105
VEL_VECINO = 28
VEL_CHISMOSO = 70
VEL_CRISTIAN = 34
RADIO_AMPAY = 46
ENFRIAMIENTO_AMPAY = 1.1
RADIO_CHISMOSO = 26
INTERVALO_CHISMOSO = 0.55
RADIO_CREYENTE = 20
INTERVALO_CREYENTE = 1.6
RADIO_LEALTAD = 38
INTERVALO_LEALTAD = 0.75
ATURDIDO_CRISTIAN = 2.6
INTERVALO_KARLA = 7.5
RADIO_KARLA = 64
PRIMER_EVENTO = 6.0
INTERVALO_EVENTOS = 17.0
RADIO_RECLUTAR = 18           # al tocar a un chismoso se une solo
TRANSICION_NOTICIA = 3.6      # segundos de la pantalla de ÚLTIMO MINUTO (el juego se pausa; ENTER la salta)
FLEX_CADA = (6.0, 9.0)        # cada cuánto Cristian saca músculo
FLEX_DURA = 1.4
FLEX_RADIO_EXTRA = 1.35       # mientras flexiona, su aura crece
FOTO_MOMENTO = 2.4            # segundos que dura un "momento sospechoso" en la misión de fotos

# ---------------------------------------------------------------- misiones
# tipo: "tutorial", "contagio" (que X% se lo crea) o "fotos" (consigue N fotos sacadas de contexto)
# Duración: ~45 s de tutorial + 60 + 60 + 65 + 70 s como máximo + historia e interludios ≈ 5.5 a 7.5 min.
NIVELES = [
    {
        "id": "tutorial", "mapa": "set", "tipo": "tutorial",
        "nombre": "ENSAYO EN URRACA TV",
        "subtitulo": "Tu primer día como reportera",
        "objetivo": "Aprende a chismear siguiendo los pasos",
        "duracion": 120, "meta": 1.0, "vecinos": 7,
        "chismosos": ["Tía Chela", "Brayan el Influencer"],
        "karla": False, "eventos": [], "evento_inicial": None,
        "consejo": "Aquí no hay apuro. Sigue las instrucciones de la derecha.",
    },
    {
        "id": "gamarra", "mapa": "gamarra", "tipo": "contagio",
        "nombre": "GAMARRA",
        "subtitulo": "Emporio comercial, La Victoria",
        "objetivo": "Que el 50% del emporio se lo crea",
        "duracion": 60, "meta": 0.5, "vecinos": 14,
        "chismosos": ["Tía Chela", "Brayan el Influencer"],
        "karla": False,
        "eventos": ["halo", "llovizna", "temblor", "botarga", "rata"], "evento_inicial": "halo",
        "consejo": "Junta a tus chismosos y metete donde haya más gente.",
    },
    {
        "id": "parque", "mapa": "parque", "tipo": "fotos",
        "nombre": "PARQUE DEL AMOR",
        "subtitulo": "Malecón de Miraflores",
        "objetivo": "Toma 3 fotos 'comprometedoras' de Cristian",
        "duracion": 60, "meta": 3, "vecinos": 13,
        "chismosos": [],
        "karla": True,
        "eventos": ["said", "llovizna", "rata", "halo"], "evento_inicial": "said",
        "consejo": "Cuando Cristian salude a una señora aparece un ?♥. ¡Ahí presiona ESPACIO!",
    },
    {
        "id": "boda", "mapa": "boda", "tipo": "contagio",
        "nombre": "LA BODA",
        "subtitulo": "La tercera boda de Cristian y Karla",
        "objetivo": "Que el 65% de los invitados se lo crea",
        "duracion": 65, "meta": 0.65, "vecinos": 16,
        "chismosos": ["Tía Chela", "Brayan el Influencer", "Panelista Pelusa"],
        "karla": True,
        "eventos": ["koky", "federico", "curwen", "said"], "evento_inicial": "koky",
        "consejo": "Los famosos también vinieron a la boda... y traen problemas.",
    },
    {
        "id": "plaza", "mapa": "plaza", "tipo": "contagio",
        "nombre": "PLAZA DE ARMAS",
        "subtitulo": "Frente a Palacio de Gobierno",
        "objetivo": "Que el 75% del Perú se lo crea",
        "duracion": 70, "meta": 0.75, "vecinos": 18,
        "chismosos": ["Tía Chela", "Brayan el Influencer", "Doña Pocha del Face"],
        "karla": True,
        "eventos": ["keiko", "curwen", "temblor", "rata", "botarga", "federico", "llovizna"],
        "evento_inicial": "keiko",
        "consejo": "Última misión. Si lo logras, el chisme se vuelve un TIGRE de verdad.",
    },
]

# Orden completo del juego: misiones (índice) e interludios
FLUJO = [0, 1, "titular", 2, "entrevista", 3, 4]

# ---------------------------------------------------------------- créditos
# Cambien estos nombres por los de su grupo :)
CREDITOS = [
    "Andres La Torre"
]
CURSO = "Computación Gráfica"
