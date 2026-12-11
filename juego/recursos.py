"""Carga de fuentes y sonidos, y utilidades para dibujar texto con estilo chicha."""
import math
import os
import pygame

from . import config as C

_fuentes = {}
_SIN_TILDE = str.maketrans("ÁÉÍÓÚ", "AEIOU")
_sonidos = {}
_audio_ok = False


# ------------------------------------------------------------------ fuentes
def fuente(nombre, tam):
    """nombre: 'titulo' (Bungee) o 'pixel' (Press Start 2P)."""
    clave = (nombre, tam)
    if clave not in _fuentes:
        archivo = "Bungee-Regular.ttf" if nombre == "titulo" else "PressStart2P-Regular.ttf"
        ruta = os.path.join(C.FUENTES, archivo)
        try:
            _fuentes[clave] = pygame.font.Font(ruta, tam)
        except (FileNotFoundError, OSError):
            _fuentes[clave] = pygame.font.Font(None, tam + 6)
    return _fuentes[clave]


def texto(superficie, msg, pos, tam=8, color=C.BLANCO, nombre="pixel", centro=False,
          sombra=C.NEGRO, borde=0):
    """Texto simple con sombra opcional. Devuelve el rect dibujado."""
    f = fuente(nombre, tam)
    if nombre == "pixel":  # la fuente pixel dibuja las mayúsculas tildadas como minúsculas
        msg = msg.translate(_SIN_TILDE)
    img = f.render(msg, False, color)
    r = img.get_rect()
    if centro:
        r.center = pos
    else:
        r.topleft = pos
    if borde:
        bimg = f.render(msg, False, sombra)
        for dx in range(-borde, borde + 1):
            for dy in range(-borde, borde + 1):
                if dx or dy:
                    superficie.blit(bimg, r.move(dx, dy))
    elif sombra is not None:
        superficie.blit(f.render(msg, False, sombra), r.move(1, 1))
    superficie.blit(img, r)
    return r


def texto_chicha(superficie, msg, centro, tam=28, colores=None, borde=C.NEGRO,
                 sombra=C.FUCSIA, t=0.0, ondula=0.0):
    """Texto estilo cartel chicha: cada letra de un color fosforescente,
    con borde negro grueso y sombra de color desplazada."""
    colores = colores or C.CHICHA
    f = fuente("titulo", tam)
    letras = [f.render(ch, True, colores[i % len(colores)]) for i, ch in enumerate(msg)]
    ancho = sum(l.get_width() for l in letras)
    x = centro[0] - ancho // 2
    y0 = centro[1] - f.get_height() // 2
    for i, (ch, img) in enumerate(zip(msg, letras)):
        dy = int(ondula * math.sin(t * 6 + i * 0.7)) if ondula else 0
        if ch.strip():
            sb = f.render(ch, True, sombra)
            superficie.blit(sb, (x + 3, y0 + dy + 3))
            bb = f.render(ch, True, borde)
            for dx, ddy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)):
                superficie.blit(bb, (x + dx, y0 + dy + ddy))
            superficie.blit(img, (x, y0 + dy))
        x += img.get_width()
    return pygame.Rect(centro[0] - ancho // 2, y0, ancho, f.get_height())


def envolver(msg, tam, ancho_max, nombre="pixel"):
    """Parte un texto en líneas que entren en ancho_max."""
    f = fuente(nombre, tam)
    lineas = []
    for parrafo in msg.split("\n"):
        actual = ""
        for palabra in parrafo.split(" "):
            prueba = (actual + " " + palabra).strip()
            if f.size(prueba)[0] <= ancho_max:
                actual = prueba
            else:
                if actual:
                    lineas.append(actual)
                actual = palabra
        lineas.append(actual)
    return lineas


def parrafo(superficie, msg, pos, ancho_max, tam=8, color=C.BLANCO, interlineado=4, centro=False):
    lineas = envolver(msg, tam, ancho_max)
    x, y = pos
    for linea in lineas:
        if centro:
            texto(superficie, linea, (x, y + tam // 2), tam, color, centro=True)
        else:
            texto(superficie, linea, (x, y), tam, color)
        y += tam + interlineado
    return y


# ------------------------------------------------------------------ imágenes
_imgs = {}


def proverbio(color=C.AMARILLO, alto=20):
    """Los caracteres del proverbio (pre-renderizados desde Noto Sans CJK, licencia OFL)."""
    clave = (color, alto)
    if clave not in _imgs:
        ruta = os.path.join(C.RAIZ, "assets", "img", "sanrenchenghu.png")
        try:
            base = pygame.image.load(ruta).convert_alpha()
        except (pygame.error, FileNotFoundError):
            base = pygame.Surface((1, 1), pygame.SRCALPHA)
        w = max(1, int(base.get_width() * alto / max(1, base.get_height())))
        img = pygame.transform.smoothscale(base, (w, alto))
        img.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
        _imgs[clave] = img
    return _imgs[clave]


# ------------------------------------------------------------------ sonido
def iniciar_audio():
    global _audio_ok
    try:
        pygame.mixer.init(22050, -16, 1, 512)
        _audio_ok = True
    except pygame.error:
        _audio_ok = False
        return
    for archivo in os.listdir(C.SONIDOS):
        if archivo.endswith(".wav") and not archivo.startswith("cumbia"):
            try:
                _sonidos[archivo[:-4]] = pygame.mixer.Sound(os.path.join(C.SONIDOS, archivo))
            except pygame.error:
                pass
    for nombre, vol in (("ampay", 0.5), ("chisme", 0.35), ("blip", 0.3), ("se_lo_creyo", 0.45), ("estatica", 0.35),
                        ("sirena", 0.35), ("flex", 0.5), ("camara", 0.6), ("lealtad", 0.4)):
        if nombre in _sonidos:
            _sonidos[nombre].set_volume(vol)


def sonar(nombre):
    if _audio_ok and nombre in _sonidos:
        _sonidos[nombre].play()


def musica(nombre, volumen=0.45):
    """nombre: 'cumbia_chicha', 'cumbia_tension' o None para parar."""
    if not _audio_ok:
        return
    if nombre is None:
        pygame.mixer.music.fadeout(400)
        return
    try:
        pygame.mixer.music.load(os.path.join(C.SONIDOS, nombre + ".wav"))
        pygame.mixer.music.set_volume(volumen)
        pygame.mixer.music.play(-1)
    except pygame.error:
        pass
