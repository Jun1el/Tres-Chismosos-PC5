"""'Glitches del multiverso': noticias de Lima 2026 convertidas en eventos.

Cada evento:
  1. pausa el juego con una pantalla de ÚLTIMO MINUTO (estática de TV + retrato del famoso),
  2. hace entrar al famoso al mapa con su propia animación,
  3. cambia las reglas durante unos segundos (con una tarjeta y temporizador en pantalla).
El efecto concreto lo aplica el nivel (nivel.py) según el id.
"""
import random

EVENTOS = {
    "halo": {
        "titular": "HALO SOLAR SOBRE LIMA: TODOS SACAN SU CELULAR",
        "efecto": "Todos se congelan tomando fotos al cielo. ¡Aprovecha!",
        "duracion": 7.0, "bueno": True, "famoso": None, "nombre": "HALO SOLAR", "color": (255, 230, 0),
    },
    "llovizna": {
        "titular": "LLOVIZNA 'INTENSA' DEJA ANIEGOS EN TODA LIMA",
        "efecto": "Charcos por todos lados: ¡te resbalas!",
        "duracion": 11.0, "bueno": False, "famoso": None, "nombre": "LLOVIZNA", "color": (0, 229, 255),
    },
    "temblor": {
        "titular": "HOMBRE PREDICE TEMBLOR LEYENDO LOS CUATES",
        "efecto": "¡Temblor! El piso se raja y todos corren en pánico",
        "duracion": 6.0, "bueno": False, "famoso": None, "nombre": "TEMBLOR", "color": (255, 122, 0),
    },
    "botarga": {
        "titular": "POLICÍAS DISFRAZADOS DE MASCOTA CAPTURAN A 'PICHICHI'",
        "efecto": "La Poli-Botarga baja del cielo y va tras Cristian",
        "duracion": 13.0, "bueno": True, "famoso": None, "nombre": "POLI-BOTARGA", "color": (0, 229, 255),
    },
    "rata": {
        "titular": "SUJETO 'THERIAN RATA' ANDA ROBANDO CELULARES",
        "efecto": "¡Que no te alcance o te quedas sin celular!",
        "duracion": 12.0, "bueno": False, "famoso": None, "nombre": "THERIAN RATA", "color": (200, 200, 210),
    },
    "koky": {
        "titular": "KOKY REVELA QUE ES CASADO, TIENE 2 HIJAS Y YA ES ABUELO",
        "efecto": "Llegó con su familia. Cerca de él, todos dudan de todo",
        "duracion": 12.0, "bueno": False, "famoso": "koky", "nombre": "KOKY", "color": (90, 130, 255),
        "frases": ["Les presento a mi familia", "¿Ven? Soy abuelo", "Que piensen lo que quieran"],
    },
    "federico": {
        "titular": "FEDERICO Y KATIA SE SEPARAN TRAS 30 AÑOS",
        "efecto": "Shock nacional: noticiero en blanco y negro, todos lentos",
        "duracion": 9.0, "bueno": True, "famoso": "federico", "nombre": "FEDERICO", "color": (200, 200, 200),
        "frases": ["Buenas noches, Perú", "Les informo en vivo...", "Ni el noticiero lo vio venir"],
    },
    "said": {
        "titular": "SAID LLORA EN VIVO Y LE PIDE PERDÓN A ALEJANDRA",
        "efecto": "¡Todos corren a ver el drama! Junta a la gente",
        "duracion": 12.0, "bueno": True, "famoso": "said", "nombre": "SAID", "color": (0, 229, 255),
        "frases": ["Perdóname, Ale ;_;", "*llora en vivo*", "Snif... snif..."],
    },
    "curwen": {
        "titular": "CURWEN: 'LA BODA NO VA'. INTERNET YA LO SHIPPEA CON SUEMI",
        "efecto": "Cristian se distrae mirando el live: pierde su aura",
        "duracion": 12.0, "bueno": True, "famoso": "curwen", "nombre": "CURWEN", "color": (255, 26, 140),
        "frases": ["¡LA BODA NO VA!", "Sin comentarios", "Saluden al live"],
    },
    "keiko": {
        "titular": "AL CUARTO INTENTO, KEIKO LLEGA A PALACIO. EL MULTIVERSO SE RINDE",
        "efecto": "Si eso pasó, ¡todo es posible! Chismes x2",
        "duracion": 12.0, "bueno": True, "famoso": "keiko", "nombre": "KEIKO", "color": (235, 30, 45),
        "frases": ["¡A la cuarta va la vencida!", "Todo es posible", "*saluda desde el balcón*"],
    },
}

# Titulares de relleno que pasan por el ticker entre evento y evento
RELLENO = [
    "CRISTIAN CUMPLE 6 MESES SIENDO FIEL. LA NASA, PREOCUPADA",
    "CIENTÍFICOS: EL UNIVERSO SE BUGUEÓ EL 2 DE JUNIO",
    "'TE PROMETO LEALTAD', DIJO CRISTIAN. EL UNIVERSO: ERROR 404",
    "TÍA CHELA YA LO COMPARTIÓ 47 VECES EN EL GRUPO FAMILIAR",
    "TOCARON 'LA INCONDICIONAL' EN LA BODA. ¿INDIRECTA?",
    "PROVERBIO CHINO: TRES PERSONAS HACEN UN TIGRE. LIMA: ¿Y CUATRO?",
    "RATING DE URRACA TV CAE 80%. LA URRACA PIDE AMPAYS URGENTE",
    "CRISTIAN AHORA VA AL GIMNASIO 3 VECES AL DÍA. 'ES POR KARLA'",
    "EXPERTOS: 'SI LO DICEN TRES, ES VERDAD' (NO, NO ES VERDAD)",
]


class GestorEventos:
    def __init__(self, nivel_cfg, primer=6.0, intervalo=17.0, extra_ticker=None):
        self.pool = list(nivel_cfg["eventos"])
        self.inicial = nivel_cfg.get("evento_inicial")
        self.timer = primer
        self.intervalo = intervalo
        self.activos = {}            # id -> segundos restantes
        self.pendiente = None        # evento anunciado (pantalla de ÚLTIMO MINUTO) aún sin empezar
        self.ultimo = None
        relleno = random.sample(RELLENO, len(RELLENO))
        if extra_ticker:
            relleno.insert(0, "EXCLUSIVA: " + extra_ticker)
        self.ticker_txt = "   +++   ".join(relleno)
        self.ticker_x = 640.0

    def actualizar(self, dt):
        """Devuelve (evento_a_anunciar o None, eventos_que_terminan)."""
        fin = []
        for eid in list(self.activos):
            self.activos[eid] -= dt
            if self.activos[eid] <= 0:
                del self.activos[eid]
                fin.append(eid)
        self.ticker_x -= 45 * dt
        if not self.pool:
            return None, fin
        self.timer -= dt
        anuncio = None
        if self.timer <= 0:
            self.timer = self.intervalo + random.uniform(-2, 2)
            if self.inicial:
                eid, self.inicial = self.inicial, None
            else:
                opciones = [e for e in self.pool if e != self.ultimo and e not in self.activos] or self.pool
                eid = random.choice(opciones)
            self.ultimo = eid
            anuncio = eid
        return anuncio, fin

    def empezar(self, eid):
        self.activos[eid] = EVENTOS[eid]["duracion"]

    def activo(self, eid):
        return eid in self.activos

    def fraccion(self, eid):
        return max(0.0, self.activos.get(eid, 0) / EVENTOS[eid]["duracion"])
