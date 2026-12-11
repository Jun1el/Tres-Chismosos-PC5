"""Pixel art generado por código: personajes, Cristian musculoso, famosos, tigre, urraca y pingüino.

Cada personaje sale de una plantilla de texto (12x19 px) donde cada letra es
un "rol" de color. Así se cambian colores y accesorios sin dibujar a mano
cada sprite, y todo mantiene la misma línea gráfica.
Cristian tiene su propia plantilla más grande (16x21) porque ahora es musculoso.
"""
import math
import pygame

from . import config as C

# Plantilla base (de frente). Letras:
#  K contorno  H pelo  S piel  E ojo  C polo  P pantalón  B zapato
BASE = [
    "....KKKK....",
    "...KHHHHK...",
    "..KHHHHHHK..",
    "..KHSSSSHK..",
    "..KSESSESK..",
    "..KSSSSSSK..",
    "...KSSSSK...",
    "..KCCCCCCK..",
    ".KCCCCCCCCK.",
    ".KCCCCCCCCK.",
    ".KSCCCCCCSK.",
    ".KSCCCCCCSK.",
    "..KCCCCCCK..",
    "..KPPPPPPK..",
    "..KPPKKPPK..",
    "..KPPK.KPPK.",
    "..KPPK.KPPK.",
    "..KBBK.KBBK.",
    "..KKKK.KKKK.",
]
PASO = {16: "..KBBK.KPPK.", 17: "..KKKK.KBBK.", 18: ".......KKKK."}
PASO2 = {16: "..KPPK.KBBK.", 17: "..KBBK.KKKK.", 18: "..KKKK......"}
FALDA = {13: "..KCCCCCCK..", 14: ".KCCCCCCCCK.", 15: "..KSSK.KSSK.", 16: "..KSSK.KSSK."}

# ---------------------------------------------------------------- Cristian musculoso (16x21)
#  W = bividí blanco
MUSCULOSO = [
    "......KKKK......",
    ".....KHHHHK.....",
    "....KHHHHHHK....",
    "....KHSSSSHK....",
    "....KSESSESK....",
    "....KSSSSSSK....",
    ".....KSSSSK.....",
    "...KKSSSSSSKK...",
    "..KSSKWWWWKSSK..",
    ".KSSSKWWWWKSSSK.",
    "KSSSSKWWWWKSSSSK",
    "KSSSKWWWWWWKSSSK",
    ".KSSKWWWWWWKSSK.",
    ".KSSKWWWWWWKSSK.",
    "..KSKWWWWWWKSK..",
    "..KKKPPPPPPKKK..",
    "....KPPPPPPPK...",
    "....KPPK.KPPK...",
    "....KPPK.KPPK...",
    "....KBBK.KBBK...",
    "....KKKK.KKKK...",
]
MUSC_PASO = {18: "....KBBK.KPPK...", 19: "....KKKK.KBBK...", 20: ".........KKKK..."}
MUSC_PASO2 = {18: "....KPPK.KBBK...", 19: "....KBBK.KKKK...", 20: "....KKKK........"}
# pose de "doble bíceps": los puños arriba a los costados de la cabeza
MUSC_FLEX = {
    2: ".KK.KHHHHHHK.KK.",
    3: "KSSKKHSSSSHKKSSK",
    4: "KSSKKSESSESKKSSK",
    5: ".KSSKSSSSSSKSSK.",
    6: ".KSSSKSSSSKSSSK.",
    7: ".KSSSSSSSSSSSSK.",
    8: "..KSSKWWWWKSSK..",
    9: "...KKKWWWWKKK...",
    10: ".....KWWWWK.....",
    11: "....KWWWWWWK....",
    12: "....KWWWWWWK....",
    13: "....KWWWWWWK....",
    14: "....KWWWWWWK....",
}

ANCHO_SPR, ALTO_SPR = 12, 19
CONTORNO = (22, 16, 30)

PIELES = [(240, 196, 150), (214, 160, 112), (176, 120, 80), (140, 92, 60)]
PELOS = [(30, 22, 20), (70, 40, 24), (20, 20, 30), (120, 70, 30), (200, 170, 90)]


def _pixel(surf, x, y, color):
    if 0 <= x < surf.get_width() and 0 <= y < surf.get_height():
        surf.set_at((x, y), color)


def _aplicar(filas, cambios):
    filas = list(filas)
    for i, fila in cambios.items():
        filas[i] = fila
    return filas


def _pintar(surf, filas, mapa, ox, oy):
    for y, fila in enumerate(filas):
        for x, ch in enumerate(fila):
            if ch != "." and ch in mapa:
                _pixel(surf, x + ox, y + oy, mapa[ch])


def construir(colores, accesorios=(), paso=0, vestido=False, rayas=False, boca=False):
    """Crea un sprite 12x19 (con 2 px de margen para accesorios).

    colores: dict con H, S, C, P, B (y opcional A, F para accesorios).
    paso: 0 parado, 1 pierna izquierda arriba, 2 pierna derecha arriba.
    boca: True dibuja la boca abierta (para los retratos que hablan).
    """
    filas = list(BASE)
    if vestido:
        filas = _aplicar(filas, FALDA)
    if paso == 1:
        filas = _aplicar(filas, PASO)
    elif paso == 2:
        filas = _aplicar(filas, PASO2)
    if vestido:  # piernas descubiertas bajo la falda
        filas = filas[:15] + [f.replace("P", "S") for f in filas[15:]]

    surf = pygame.Surface((ANCHO_SPR + 4, ALTO_SPR + 3), pygame.SRCALPHA)
    ox, oy = 2, 3
    mapa = {"K": CONTORNO, "E": CONTORNO}
    mapa.update(colores)
    _pintar(surf, filas, mapa, ox, oy)
    if boca:
        _pixel(surf, 5 + ox, 5 + oy, (120, 20, 40))
        _pixel(surf, 6 + ox, 5 + oy, (120, 20, 40))

    if rayas:  # polo de tigre: el chisme ya lo poseyó
        for (x, y) in ((3, 8), (4, 9), (7, 8), (8, 9), (3, 11), (4, 12), (7, 11), (8, 12), (5, 10), (6, 10)):
            _pixel(surf, x + ox, y + oy, CONTORNO)
    _accesorios(surf, colores, accesorios, ox, oy)
    return surf


def _accesorios(surf, colores, accesorios, ox, oy):
    A = colores.get("A", C.AMARILLO)
    F = colores.get("F", C.FUCSIA)
    H = colores.get("H", PELOS[0])
    for acc in accesorios:
        if acc == "pelo_largo":
            for y in range(3, 11):
                _pixel(surf, 1 + ox, y + oy, H)
                _pixel(surf, 10 + ox, y + oy, H)
            for y in range(3, 6):
                _pixel(surf, 2 + ox, y + oy, H)
                _pixel(surf, 9 + ox, y + oy, H)
        elif acc == "rulos":
            for x in (2, 4, 6, 8):
                _pixel(surf, x + ox, 0 + oy, A)
                _pixel(surf, x + 1 + ox, 0 + oy, F)
                _pixel(surf, x + ox, 1 + oy, F)
        elif acc == "gorra":
            for x in range(3, 9):
                _pixel(surf, x + ox, 0 + oy, A)
                _pixel(surf, x + ox, 1 + oy, A)
            for x in range(3, 12):
                _pixel(surf, x + ox, 2 + oy, A)
        elif acc == "celular":
            _pixel(surf, 10 + ox, 9 + oy, C.CELESTE)
            _pixel(surf, 10 + ox, 8 + oy, C.CELESTE)
            _pixel(surf, 11 + ox, 8 + oy, CONTORNO)
        elif acc == "lentes":
            for x in range(3, 9):
                _pixel(surf, x + ox, 4 + oy, CONTORNO)
            _pixel(surf, 4 + ox, 4 + oy, (90, 90, 120))
        elif acc == "lentes_finos":
            for x in (3, 4, 7, 8):
                _pixel(surf, x + ox, 4 + oy, (200, 200, 220))
            _pixel(surf, 5 + ox, 4 + oy, CONTORNO)
            _pixel(surf, 6 + ox, 4 + oy, CONTORNO)
        elif acc == "canas":
            for x in range(3, 9):
                _pixel(surf, x + ox, 1 + oy, (225, 225, 230))
            _pixel(surf, 3 + ox, 3 + oy, (225, 225, 230))
            _pixel(surf, 8 + ox, 3 + oy, (225, 225, 230))
        elif acc == "gel":  # pelo engominado brillante
            _pixel(surf, 4 + ox, 1 + oy, (255, 255, 255))
            _pixel(surf, 5 + ox, 2 + oy, (180, 180, 220))
        elif acc == "flores":
            for (x, y, c) in ((0, 7, C.FUCSIA), (1, 6, C.AMARILLO), (-1, 6, C.ROJO), (0, 5, C.FUCSIA),
                              (0, 8, C.VERDE), (0, 9, C.VERDE), (1, 8, C.VERDE)):
                _pixel(surf, x + ox, y + oy, c)
        elif acc == "microfono":
            for (x, y, c) in ((11, 7, (60, 60, 70)), (11, 8, (60, 60, 70)), (11, 6, C.ROJO), (12, 6, C.ROJO),
                              (11, 5, (200, 200, 210)), (12, 5, (200, 200, 210))):
                _pixel(surf, x + ox, y + oy, c)
        elif acc == "corbata":
            for y in range(8, 12):
                _pixel(surf, 5 + ox, y + oy, A)
                _pixel(surf, 6 + ox, y + oy, A)
        elif acc == "saco":  # solapas del terno
            for y in range(7, 13):
                _pixel(surf, 4 + ox, y + oy, (240, 240, 245) if y < 9 else colores.get("C"))
                _pixel(surf, 7 + ox, y + oy, (240, 240, 245) if y < 9 else colores.get("C"))
            for y in range(8, 12):
                _pixel(surf, 5 + ox, y + oy, A)
                _pixel(surf, 6 + ox, y + oy, A)
        elif acc == "orejas_rata":
            for (x, y) in ((2, 0), (3, 0), (8, 0), (9, 0), (2, -1), (9, -1)):
                _pixel(surf, x + ox, y + oy, (150, 150, 160))
            _pixel(surf, 3 + ox, 0 + oy, (255, 150, 180))
            _pixel(surf, 8 + ox, 0 + oy, (255, 150, 180))
        elif acc == "orejas_gato":  # audífonos de streamer con orejitas
            for (x, y) in ((2, -1), (2, 0), (3, 0), (9, -1), (9, 0), (8, 0)):
                _pixel(surf, x + ox, y + oy, F)
            for y in range(1, 5):
                _pixel(surf, 2 + ox, y + oy, CONTORNO)
                _pixel(surf, 9 + ox, y + oy, CONTORNO)
            _pixel(surf, 1 + ox, 4 + oy, F)
            _pixel(surf, 10 + ox, 4 + oy, F)
        elif acc == "aretes":
            _pixel(surf, 2 + ox, 6 + oy, C.AMARILLO)
            _pixel(surf, 9 + ox, 6 + oy, C.AMARILLO)
        elif acc == "banda":  # banda presidencial roja y blanca
            for i in range(6):
                _pixel(surf, 3 + i + ox, 7 + i + oy, C.ROJO if i % 2 == 0 else C.BLANCO)
                _pixel(surf, 4 + i + ox, 7 + i + oy, C.ROJO if i % 2 == 0 else C.BLANCO)
        elif acc == "lagrimas":
            for (x, y) in ((4, 5), (7, 5), (4, 6), (7, 6), (3, 7)):
                _pixel(surf, x + ox, y + oy, C.CELESTE)
        elif acc == "orejas_tigre":  # se lo creyó: le salen orejitas de tigre
            for (x, y, c) in ((2, 0, C.NARANJA), (3, -1, C.NARANJA), (3, 0, CONTORNO), (8, 0, CONTORNO),
                              (8, -1, C.NARANJA), (9, 0, C.NARANJA), (2, -1, CONTORNO), (9, -1, CONTORNO)):
                _pixel(surf, x + ox, y + oy, c)


class Animacion:
    """4 cuadros (parado, paso, parado, paso) + versiones espejadas."""

    def __init__(self, colores, accesorios=(), vestido=False, rayas=False):
        f0 = construir(colores, accesorios, 0, vestido, rayas)
        f1 = construir(colores, accesorios, 1, vestido, rayas)
        f2 = construir(colores, accesorios, 2, vestido, rayas)
        self._armar([f0, f1, f0, f2])

    def _armar(self, cuadros):
        self.der = cuadros
        self.izq = [pygame.transform.flip(f, True, False) for f in cuadros]

    @classmethod
    def desde_cuadros(cls, cuadros):
        a = cls.__new__(cls)
        a._armar(cuadros)
        return a

    def cuadro(self, t, moviendo, mirando_izq):
        lista = self.izq if mirando_izq else self.der
        if not moviendo:
            return lista[0]
        return lista[int(t * 8) % 4]


def escalar(img, k):
    return pygame.transform.scale(img, (img.get_width() * k, img.get_height() * k))


def retrato(colores, accesorios=(), vestido=False, escala=6, boca=False):
    return escalar(construir(colores, accesorios, 0, vestido, boca=boca), escala)


# --------------------------------------------------------------- Cristian musculoso
def construir_cristian(paso=0, flex=False, boca=False):
    filas = list(MUSCULOSO)
    if flex:
        filas = _aplicar(filas, MUSC_FLEX)
    elif paso == 1:
        filas = _aplicar(filas, MUSC_PASO)
    elif paso == 2:
        filas = _aplicar(filas, MUSC_PASO2)
    surf = pygame.Surface((20, 25), pygame.SRCALPHA)
    ox, oy = 2, 3
    col = CRISTIAN
    mapa = {"K": CONTORNO, "E": CONTORNO, "H": col["H"], "S": col["S"], "W": (250, 250, 255),
            "P": col["P"], "B": col["B"]}
    _pintar(surf, filas, mapa, ox, oy)
    # sombreado de músculos (un tono más oscuro de piel)
    sombra = (178, 128, 88)
    marcas = ((2, 10), (13, 10), (1, 11), (14, 11), (3, 12), (12, 12)) if not flex else \
             ((2, 5), (13, 5), (3, 7), (12, 7), (6, 7), (9, 7))
    for (x, y) in marcas:
        _pixel(surf, x + ox, y + oy, sombra)
    # corazón con la "K" de Karla en el bividí
    _pixel(surf, 7 + ox, 11 + oy, C.FUCSIA)
    _pixel(surf, 8 + ox, 11 + oy, C.FUCSIA)
    _pixel(surf, 7 + ox, 12 + oy, C.FUCSIA)
    _pixel(surf, 8 + ox, 12 + oy, C.FUCSIA)
    _pixel(surf, 6 + ox, 11 + oy, C.FUCSIA)
    _pixel(surf, 9 + ox, 11 + oy, C.FUCSIA)
    # gel brillante
    _pixel(surf, 6 + ox, 1 + oy, (255, 255, 255))
    _pixel(surf, 7 + ox, 2 + oy, (190, 190, 230))
    if boca or flex:
        _pixel(surf, 7 + ox, 5 + oy, (255, 255, 255))
        _pixel(surf, 8 + ox, 5 + oy, (255, 255, 255))
    if not flex:  # ramo de flores en la mano
        for (x, y, c) in ((0, 12, C.FUCSIA), (1, 11, C.AMARILLO), (-1, 11, C.ROJO), (0, 10, C.FUCSIA),
                          (0, 13, C.VERDE), (1, 13, C.VERDE)):
            _pixel(surf, x + ox, y + oy, c)
    return surf


class AnimCristian(Animacion):
    def __init__(self):
        f0, f1, f2 = (construir_cristian(p) for p in (0, 1, 2))
        self._armar([f0, f1, f0, f2])
        self.flex_der = construir_cristian(flex=True)
        self.flex_izq = pygame.transform.flip(self.flex_der, True, False)


# --------------------------------------------------------------- paletas
def colores_al_azar(rnd):
    return {
        "H": rnd.choice(PELOS),
        "S": rnd.choice(PIELES),
        "C": rnd.choice([(70, 110, 200), (60, 160, 120), (200, 200, 210), (150, 90, 160),
                         (90, 90, 100), (200, 170, 60), (90, 160, 200), (180, 80, 80)]),
        "P": rnd.choice([(40, 50, 90), (50, 50, 60), (90, 70, 50), (30, 60, 110)]),
        "B": rnd.choice([(30, 30, 30), (240, 240, 240), (120, 60, 30)]),
    }


REPORTERA = {"H": (25, 20, 30), "S": PIELES[1], "C": C.ROJO, "P": (30, 30, 40), "B": (20, 20, 20)}
CRISTIAN = {"H": (15, 15, 25), "S": PIELES[1], "C": (245, 245, 250), "P": (30, 30, 45), "B": (20, 20, 20)}
KARLA = {"H": (235, 200, 110), "S": PIELES[0], "C": C.FUCSIA, "P": C.FUCSIA, "B": (240, 240, 240)}
CHISMOSOS = {
    "Tía Chela": ({"H": (110, 60, 40), "S": PIELES[2], "C": (150, 70, 160), "P": (60, 40, 80), "B": (30, 30, 30),
                   "A": C.CELESTE, "F": C.FUCSIA}, ("rulos", "pelo_largo"), True),
    "Brayan el Influencer": ({"H": (20, 20, 20), "S": PIELES[1], "C": C.VERDE, "P": (30, 30, 60), "B": (250, 250, 250),
                              "A": C.NARANJA}, ("gorra", "celular"), False),
    "Panelista Pelusa": ({"H": (240, 230, 220), "S": PIELES[0], "C": (30, 30, 40), "P": (30, 30, 40), "B": (20, 20, 20),
                          "A": C.FUCSIA}, ("corbata", "lentes"), False),
    "Doña Pocha del Face": ({"H": (60, 40, 30), "S": PIELES[2], "C": C.CELESTE, "P": (50, 50, 100), "B": (30, 30, 30),
                             "A": (255, 255, 255)}, ("pelo_largo", "celular", "aretes"), True),
}
RATA = {"H": (120, 120, 130), "S": PIELES[1], "C": (100, 100, 110), "P": (60, 60, 70), "B": (30, 30, 30)}

# Famosos de las noticias (caricaturas genéricas: solo los identifica su nombre)
FAMOSOS = {
    "koky": ({"H": (60, 50, 45), "S": PIELES[1], "C": (40, 60, 120), "P": (30, 30, 50), "B": (20, 20, 20),
              "A": C.ROJO}, ("canas", "saco"), False),
    "keiko": ({"H": (15, 12, 20), "S": PIELES[1], "C": (245, 245, 245), "P": (30, 30, 40), "B": (20, 20, 20)},
              ("pelo_largo", "banda"), True),
    "federico": ({"H": (70, 70, 75), "S": PIELES[0], "C": (30, 34, 50), "P": (30, 34, 50), "B": (20, 20, 20),
                  "A": (150, 30, 40)}, ("canas", "saco", "lentes_finos"), False),
    "said": ({"H": (20, 20, 20), "S": PIELES[2], "C": (40, 40, 50), "P": (30, 30, 40), "B": (250, 250, 250)},
             ("lagrimas",), False),
    "curwen": ({"H": (25, 20, 20), "S": PIELES[1], "C": (20, 20, 25), "P": (40, 40, 60), "B": (250, 250, 250),
                "A": C.ROJO}, ("gorra",), False),
    "suemi": ({"H": (255, 120, 200), "S": PIELES[0], "C": (160, 110, 255), "P": (60, 40, 110), "B": (250, 250, 250),
               "F": C.FUCSIA}, ("pelo_largo", "orejas_gato", "celular"), True),
    "hija1": ({"H": (60, 40, 30), "S": PIELES[1], "C": (240, 160, 60), "P": (60, 60, 90), "B": (30, 30, 30)},
              ("pelo_largo",), True),
    "hija2": ({"H": (30, 22, 20), "S": PIELES[1], "C": (90, 180, 160), "P": (60, 60, 90), "B": (30, 30, 30)},
              ("pelo_largo",), True),
}


def anim_reportera():
    return Animacion(REPORTERA, ("microfono", "pelo_largo"))


def anim_cristian():
    return AnimCristian()


def anim_karla():
    return Animacion(KARLA, ("pelo_largo", "aretes"), vestido=True)


def anim_chismoso(nombre):
    col, acc, vest = CHISMOSOS[nombre]
    return Animacion(col, acc, vestido=vest)


def anim_rata():
    return Animacion(RATA, ("orejas_rata",))


def anim_famoso(clave):
    col, acc, vest = FAMOSOS[clave]
    return Animacion(col, acc, vestido=vest)


def retrato_famoso(clave, escala=5, boca=False):
    col, acc, vest = FAMOSOS[clave]
    return retrato(col, acc, vest, escala, boca)


def anim_nieto():
    """Nieto pequeñito (para Koky, el abuelo)."""
    col = {"H": (60, 40, 30), "S": PIELES[0], "C": C.CELESTE, "P": C.CELESTE, "B": (240, 240, 240)}
    cuadros = [pygame.transform.scale(construir(col, (), p), (11, 15)) for p in (0, 1, 0, 2)]
    return Animacion.desde_cuadros(cuadros)


def anim_botarga():
    """Policía disfrazado de mascota: cabeza gigante redonda."""
    frames = []
    for paso in (0, 1, 0, 2):
        cuerpo = construir({"H": (40, 60, 120), "S": PIELES[1], "C": (40, 70, 50), "P": (40, 70, 50),
                            "B": (20, 20, 20)}, (), paso)
        s = pygame.Surface((22, 27), pygame.SRCALPHA)
        s.blit(cuerpo, (3, 5))
        pygame.draw.circle(s, CONTORNO, (11, 9), 9)
        pygame.draw.circle(s, C.AMARILLO, (11, 9), 8)
        pygame.draw.circle(s, CONTORNO, (8, 8), 2)
        pygame.draw.circle(s, CONTORNO, (14, 8), 2)
        pygame.draw.lines(s, CONTORNO, False, [(7, 11), (9, 13), (13, 13), (15, 11)], 1)
        pygame.draw.rect(s, (40, 60, 120), (5, 0, 12, 3))  # gorra de policía
        frames.append(s)
    return Animacion.desde_cuadros(frames)


# --------------------------------------------------------------- objetos
def cartel(texto_render, ancho=56):
    """Cartel en palo (Curwen: 'LA BODA NO VA')."""
    s = pygame.Surface((ancho + 4, 26), pygame.SRCALPHA)
    pygame.draw.rect(s, (120, 80, 40), (ancho // 2, 12, 3, 14))
    pygame.draw.rect(s, CONTORNO, (0, 0, ancho + 4, 14))
    pygame.draw.rect(s, (255, 255, 240), (1, 1, ancho + 2, 12))
    s.blit(texto_render, (ancho // 2 + 2 - texto_render.get_width() // 2, 3))
    return s


def paraguas(color):
    s = pygame.Surface((16, 9), pygame.SRCALPHA)
    pygame.draw.ellipse(s, CONTORNO, (0, 0, 16, 10))
    pygame.draw.ellipse(s, color, (1, 1, 14, 8))
    pygame.draw.rect(s, (0, 0, 0, 0), (0, 5, 16, 5))
    for x in (4, 8, 12):
        pygame.draw.line(s, CONTORNO, (x, 2), (x, 5))
    pygame.draw.line(s, CONTORNO, (8, 5), (8, 8))
    return s


# --------------------------------------------------------------- grandes
def tigre(escala=4, t=0.0):
    """Tigre chicha gigante: naranja fosforescente, rayas negras, borde fucsia."""
    w, h = 96, 64
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    nar, neg, fuc = C.NARANJA, (15, 10, 20), C.FUCSIA
    cola = [(10, 40), (4, 30), (8, 18 + int(math.sin(t * 4) * 3)), (14, 14 + int(math.sin(t * 4) * 4))]
    pygame.draw.lines(s, fuc, False, cola, 5)
    pygame.draw.lines(s, nar, False, cola, 3)
    pygame.draw.ellipse(s, fuc, (12, 24, 56, 30))
    pygame.draw.ellipse(s, nar, (14, 26, 52, 26))
    for x in range(20, 62, 8):
        pygame.draw.line(s, neg, (x, 27), (x + 3, 38), 3)
    pygame.draw.ellipse(s, (255, 240, 200), (24, 40, 30, 10))
    for k, x in enumerate((18, 30, 48, 58)):
        dy = int(abs(math.sin(t * 6 + k * 1.5)) * 2) if t else 0
        pygame.draw.rect(s, fuc, (x - 1, 44 - dy, 9, 16))
        pygame.draw.rect(s, nar, (x, 45 - dy, 7, 14))
        pygame.draw.rect(s, (255, 240, 200), (x, 56 - dy, 7, 3))
    cx, cy = 72, 26
    pygame.draw.circle(s, fuc, (cx, cy), 19)
    pygame.draw.circle(s, nar, (cx, cy), 17)
    for ox in (-11, 11):
        pygame.draw.circle(s, fuc, (cx + ox, cy - 14), 6)
        pygame.draw.circle(s, nar, (cx + ox, cy - 14), 4)
        pygame.draw.circle(s, neg, (cx + ox, cy - 14), 2)
    for dx in (-8, -3, 3, 8):
        pygame.draw.line(s, neg, (cx + dx, cy - 15), (cx + dx // 2, cy - 8), 2)
    pygame.draw.ellipse(s, (255, 240, 200), (cx - 10, cy + 1, 20, 13))
    brillo = 120 + int(120 * abs(math.sin(t * 5)))
    for ox in (-7, 7):
        pygame.draw.ellipse(s, (brillo // 3, 255, brillo // 4), (cx + ox - 4, cy - 6, 8, 6))
        pygame.draw.line(s, neg, (cx + ox, cy - 6), (cx + ox, cy - 1), 2)
    pygame.draw.polygon(s, neg, [(cx - 3, cy + 2), (cx + 3, cy + 2), (cx, cy + 5)])
    boca = 4 + int(3 * abs(math.sin(t * 3)))
    pygame.draw.ellipse(s, (120, 0, 40), (cx - 6, cy + 6, 12, boca + 2))
    pygame.draw.polygon(s, (255, 255, 255), [(cx - 5, cy + 6), (cx - 3, cy + 10), (cx - 1, cy + 6)])
    pygame.draw.polygon(s, (255, 255, 255), [(cx + 1, cy + 6), (cx + 3, cy + 10), (cx + 5, cy + 6)])
    for dy in (-1, 2):
        pygame.draw.line(s, neg, (cx - 10, cy + 5 + dy), (cx - 18, cy + 3 + dy * 2), 1)
        pygame.draw.line(s, neg, (cx + 10, cy + 5 + dy), (cx + 18, cy + 3 + dy * 2), 1)
    return pygame.transform.scale(s, (w * escala, h * escala))


def _desde_filas(filas, mapa, escala):
    s = pygame.Surface((len(filas[0]), len(filas)), pygame.SRCALPHA)
    _pintar(s, filas, mapa, 0, 0)
    return escalar(s, escala)


def urraca(escala=2):
    """La urraca, mascota de Urraca TV."""
    filas = [
        "......KKK.......",
        ".....KNNNK......",
        "....KNNENNKY....",
        "....KNNNNNKYY...",
        "...KNNNNNNK.....",
        "..KNNWWWNNNK....",
        "KKNNWWWWWNNK....",
        "KNNNWWWWWNNK....",
        ".KNNNWWWNNK.....",
        "..KKNNNNNK......",
        "....KYKYK.......",
    ]
    m = {"K": CONTORNO, "N": (30, 30, 60), "W": (240, 240, 255), "E": (255, 255, 255), "Y": C.AMARILLO}
    return _desde_filas(filas, m, escala)


def pinguino(escala=4):
    filas = [
        "...KKKK...",
        "..KNNNNK..",
        ".KNWNNWNK.",
        ".KNNYYNNK.",
        "KNNWWWWNNK",
        "KNWWWWWWNK",
        "KNWWWWWWNK",
        ".KNWWWWNK.",
        "..KYKKYK..",
    ]
    m = {"K": CONTORNO, "N": (30, 30, 50), "W": (245, 245, 255), "Y": C.NARANJA}
    return _desde_filas(filas, m, escala)


def tijera(escala=3):
    filas = [
        "KK....KK",
        "KWK..KWK",
        ".KWKKWK.",
        "..KWWK..",
        "..KRRK..",
        ".KR..RK.",
        "KR....RK",
        "KKK..KKK",
    ]
    m = {"K": CONTORNO, "W": (220, 220, 235), "R": C.ROJO}
    return _desde_filas(filas, m, escala)


def camara(escala=2):
    filas = [
        "..KKKK......",
        ".KYYYYK.....",
        "KKKKKKKKKKKK",
        "KGGGGKKKGGGK",
        "KGGGKWWWKGGK",
        "KGGKWBBBWKGK",
        "KGGKWBBBWKGK",
        "KGGGKWWWKGGK",
        "KKKKKKKKKKKK",
    ]
    m = {"K": CONTORNO, "Y": C.AMARILLO, "G": (90, 90, 110), "W": (200, 200, 220), "B": (40, 120, 220)}
    return _desde_filas(filas, m, escala)


def megafono(escala=2):
    filas = [
        "......KK",
        "....KKRK",
        "KK.KRRRK",
        "KWKRRRRK",
        "KWKRRRRK",
        "KK.KRRRK",
        "....KKRK",
        "......KK",
    ]
    m = {"K": CONTORNO, "R": C.ROJO, "W": (220, 220, 235)}
    return _desde_filas(filas, m, escala)


def icono_evento(eid):
    """Íconos grandes para las noticias que no tienen famoso (halo, llovizna, temblor)."""
    s = pygame.Surface((100, 110), pygame.SRCALPHA)
    if eid == "halo":
        for k in range(12):
            a = k * math.pi / 6
            pygame.draw.line(s, (255, 250, 200), (50 + math.cos(a) * 24, 55 + math.sin(a) * 24),
                             (50 + math.cos(a) * 44, 55 + math.sin(a) * 44), 3)
        pygame.draw.circle(s, CONTORNO, (50, 55), 19)
        pygame.draw.circle(s, C.AMARILLO, (50, 55), 17)
        pygame.draw.circle(s, (255, 255, 230), (50, 55), 34, 3)
        pygame.draw.circle(s, CONTORNO, (43, 52), 2)
        pygame.draw.circle(s, CONTORNO, (57, 52), 2)
        pygame.draw.arc(s, CONTORNO, (42, 52, 16, 10), math.pi * 1.15, math.pi * 1.85, 2)
    elif eid == "llovizna":
        for (x, y, r) in ((30, 40, 16), (50, 32, 20), (72, 42, 15), (50, 46, 18)):
            pygame.draw.circle(s, CONTORNO, (x, y), r + 2)
        for (x, y, r) in ((30, 40, 16), (50, 32, 20), (72, 42, 15), (50, 46, 18)):
            pygame.draw.circle(s, (150, 160, 180), (x, y), r)
        for k in range(8):
            x = 22 + k * 8
            pygame.draw.line(s, C.CELESTE, (x, 66 + (k % 2) * 6), (x - 3, 76 + (k % 2) * 6), 2)
        pygame.draw.ellipse(s, (90, 140, 220), (18, 92, 64, 12))
        pygame.draw.ellipse(s, (180, 210, 250), (30, 94, 30, 5), 1)
    elif eid == "temblor":
        pygame.draw.rect(s, (130, 100, 70), (6, 70, 88, 30))
        pygame.draw.lines(s, CONTORNO, False, [(48, 70), (42, 80), (54, 86), (46, 100)], 3)
        pts = [(6 + i * 4, 40 + (int(math.sin(i * 1.7) * 18) if 6 < i < 18 else 0)) for i in range(23)]
        pygame.draw.lines(s, C.ROJO, False, pts, 2)
        pygame.draw.rect(s, CONTORNO, (2, 14, 96, 50), 2)
    return pygame.transform.scale(s, (100, 110))
