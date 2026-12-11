"""Máquina de estados del juego: título → historia → reglas → misiones e interludios → final."""
import math
import os
import random
import pygame

from . import config as C
from . import recursos as R
from . import sprites
from .efectos import Polaroid, confeti
from .nivel import crear_nivel

ARCHIVO_RECORD = os.path.join(C.RAIZ, "record.txt")
GRIS_T = (150, 145, 165)
CONFIRMAR = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER)


def es_confirmar(e):
    return (e.type == pygame.KEYDOWN and e.key in CONFIRMAR) or (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1)


def leer_record():
    try:
        with open(ARCHIVO_RECORD, encoding="utf-8") as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0


def guardar_record(puntos):
    try:
        with open(ARCHIVO_RECORD, "w", encoding="utf-8") as f:
            f.write(str(puntos))
    except OSError:
        pass


def rango(puntos):
    for limite, nombre in ((700, "Practicante de chismes"), (1100, "Urraca junior"), (1500, "Panelista estrella")):
        if puntos < limite:
            return nombre
    return "¡URRACA DE ORO!"


# =================================================================== base
class Estado:
    def __init__(self, app):
        self.app = app
        self.t = 0.0

    def evento(self, e):
        pass

    def actualizar(self, dt):
        self.t += dt

    def dibujar(self, p, dt):
        pass


def fondo_chicha(p, t, oscuro=True):
    """Fondo de cartel chicha: franjas diagonales animadas sobre negro."""
    p.fill(C.NEGRO)
    for i in range(-C.ALTO, C.ANCHO + C.ALTO, 28):
        col = C.CHICHA[(i // 28) % 6]
        x = i + int(t * 20) % 28
        pygame.draw.polygon(p, col, [(x, 0), (x + 10, 0), (x + 10 - C.ALTO, C.ALTO), (x - C.ALTO, C.ALTO)])
    if oscuro:
        velo = pygame.Surface((C.ANCHO, C.ALTO), pygame.SRCALPHA)
        velo.fill((10, 8, 18, 200))
        p.blit(velo, (0, 0))


def marco(p, rect, col=C.FUCSIA):
    pygame.draw.rect(p, C.NEGRO, rect)
    pygame.draw.rect(p, col, rect, 2)
    r = pygame.Rect(rect).inflate(-6, -6)
    pygame.draw.rect(p, C.AMARILLO, r, 1)


def parpadeo(p, msg, y, t, col=C.AMARILLO):
    if int(t * 2) % 2 == 0:
        R.texto(p, msg, (C.ANCHO // 2, y), 8, col, centro=True, borde=1)


def slam(t, inicio=0.0):
    """Escala con rebote para títulos que 'caen' sobre la pantalla."""
    k = max(0.0, t - inicio)
    if k < 0.18:
        return 3 - 2 * (k / 0.18)
    return 1 + 0.12 * math.exp(-(k - 0.18) * 8) * math.sin((k - 0.18) * 30)


def texto_slam(p, msg, centro, tam, t, inicio=0.0, **kw):
    if t < inicio:
        return
    capa = pygame.Surface((C.ANCHO, tam * 2 + 20), pygame.SRCALPHA)
    R.texto_chicha(capa, msg, (C.ANCHO // 2, capa.get_height() // 2), tam, t=t, **kw)
    k = slam(t, inicio)
    img = pygame.transform.rotozoom(capa, 0, k)
    p.blit(img, img.get_rect(center=centro))


# =================================================================== título
class Titulo(Estado):
    def __init__(self, app):
        super().__init__(app)
        R.musica("cumbia_chicha")
        self.cristian = sprites.anim_cristian()
        self.karla = sprites.anim_karla()
        self.rep = sprites.anim_reportera()
        self.record = leer_record()

    def evento(self, e):
        if es_confirmar(e):
            R.sonar("blip")
            self.app.nueva_partida()
            self.app.cambiar(Historia(self.app))

    def dibujar(self, p, dt):
        fondo_chicha(p, self.t)
        R.texto(p, "PROYECTO PYGAME  ·  LIMA 2026", (C.ANCHO // 2, 24), 8, C.CELESTE, centro=True)
        texto_slam(p, "TRES CHISMOSOS", (C.ANCHO // 2, 72), 40, self.t, 0.1, ondula=3)
        texto_slam(p, "HACEN UN TIGRE", (C.ANCHO // 2, 120), 40, self.t, 0.4, colores=[C.NARANJA, C.AMARILLO],
                   sombra=C.FUCSIA, ondula=3)
        if self.t > 0.7:
            img = R.proverbio(C.AMARILLO, 18)
            p.blit(img, (C.ANCHO // 2 - img.get_width() - 4, 149))
            R.texto(p, "proverbio chino", (C.ANCHO // 2 + 4, 154), 8, C.BLANCO)
        # personajes
        flex = int(self.t / 1.5) % 2 == 1
        rep = sprites.escalar(self.rep.cuadro(self.t, True, False), 3)
        p.blit(rep, (150 - rep.get_width() // 2, 192 + int(math.sin(self.t * 4) * 3)))
        cri = self.cristian.flex_der if flex else self.cristian.cuadro(self.t, False, False)
        cri = sprites.escalar(cri, 3)
        p.blit(cri, (290 - cri.get_width() // 2, 186))
        kar = sprites.escalar(self.karla.cuadro(self.t, True, False), 3)
        p.blit(kar, (400 - kar.get_width() // 2, 192 + int(math.sin(self.t * 4 + 2) * 3)))
        for x, nombre, col in ((150, "TÚ", C.FUCSIA), (290, "CRISTIAN", C.AMARILLO), (400, "KARLA", C.FUCSIA)):
            R.texto(p, nombre, (x, 270), 8, col, centro=True, borde=1)
        if flex:
            R.texto(p, "¡FIEL Y FUERTE!", (290, 178), 6, C.AMARILLO, centro=True, borde=1)
        # el tigre se pasea
        tx = int((self.t * 50) % (C.ANCHO + 200)) - 100
        tig = sprites.tigre(1, self.t)
        p.blit(tig, (tx, 270))
        parpadeo(p, "PRESIONA ENTER", 304, self.t)
        if self.record:
            R.texto(p, f"RÉCORD: {self.record} pts", (C.ANCHO - 8 - 130, 8), 6, C.VERDE)
        R.texto(p, "Parodia sin fines de lucro. Todo es ficción... ¿o no?", (C.ANCHO // 2, 344), 6, GRIS_T,
                centro=True)


# =================================================================== historia
DIAPOSITIVAS = [
    {
        "titulo": "ANTIGUA CHINA",
        "texto": "Un ministro le pregunta a su rey: Si una persona le dice que hay un tigre en el mercado, "
                 "¿le cree? —No. ¿Y si se lo dicen dos? —Lo dudaría. ¿Y si se lo dicen TRES? "
                 "—...Entonces sí le creería.",
        "dibujo": "tigre",
    },
    {
        "titulo": "LIMA, 2 DE JUNIO DE 2026",
        "texto": "Cristian se casa con Karla. Dicen que es su TERCERA boda (sí, tercera). "
                 "En sus votos le dice: \"TE PROMETO LEALTAD\".",
        "dibujo": "boda",
    },
    {
        "titulo": "EL UNIVERSO NO LO SOPORTÓ",
        "texto": "Cristian... ¿fiel? La realidad se bugueó: ahora va al gimnasio, es puro músculo y "
                 "TODO lo que repiten TRES personas en Lima... SE VUELVE REAL.",
        "dibujo": "glitch",
    },
    {
        "titulo": "MIENTRAS TANTO, EN URRACA TV",
        "texto": "El rating se cae: ¡ya nadie es infiel! Tu misión, reportera estrella: lograr que todo Lima "
                 "crea que Cristian sigue siendo infiel. Aunque ya no lo sea.",
        "dibujo": "urraca",
    },
]


class Historia(Estado):
    def __init__(self, app):
        super().__init__(app)
        self.i = 0
        self.chars = 0.0
        self.karla = sprites.retrato(sprites.KARLA, ("pelo_largo", "aretes"), True, escala=5)
        self.rep = sprites.retrato(sprites.REPORTERA, ("microfono", "pelo_largo"), escala=5)
        self.urraca = sprites.urraca(5)

    def cristian(self, flex=False, boca=False):
        return sprites.escalar(sprites.construir_cristian(flex=flex, boca=boca), 4)

    def evento(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.cambiar(Reglas(self.app))
        elif es_confirmar(e):
            texto = DIAPOSITIVAS[self.i]["texto"]
            if self.chars < len(texto):
                self.chars = len(texto)
            else:
                R.sonar("blip")
                self.i += 1
                self.chars = 0
                self.t = 0
                if self.i >= len(DIAPOSITIVAS):
                    self.app.cambiar(Reglas(self.app))

    def actualizar(self, dt):
        super().actualizar(dt)
        self.chars += dt * 45

    def dibujar(self, p, dt):
        if self.i >= len(DIAPOSITIVAS):
            return
        d = DIAPOSITIVAS[self.i]
        p.fill(C.NEGRO)
        caja = pygame.Rect(30, 20, C.ANCHO - 60, 190)
        marco(p, caja, C.CHICHA[self.i % 6])
        cx, cy = caja.center
        if d["dibujo"] == "tigre":
            for k in range(3):  # tres personas señalando
                if self.t > 0.3 + k * 0.5:
                    img = sprites.construir(sprites.colores_al_azar(random.Random(k)), (), 0)
                    p.blit(pygame.transform.scale(img, (48, 66)), (70 + k * 60, cy - 24))
                    R.texto(p, f"{k + 1}", (94 + k * 60, cy - 34), 10, C.AMARILLO, centro=True)
            if self.t > 1.8:
                tig = sprites.tigre(2, self.t)
                tig.set_alpha(min(255, int((self.t - 1.8) * 200)))
                p.blit(tig, (cx + 30, cy - 60))
        elif d["dibujo"] == "boda":
            p.blit(self.cristian(boca=int(self.t * 6) % 2 == 0 and self.chars < len(d["texto"])), (cx - 120, cy - 60))
            p.blit(self.karla, (cx + 40, cy - 60))
            for k in range(6):
                a = self.t * 2 + k
                x = cx + int(math.cos(a) * 30)
                y = cy - 70 + int(math.sin(a * 1.3) * 10) + k * 6
                pygame.draw.circle(p, C.FUCSIA, (x - 2, y), 3)
                pygame.draw.circle(p, C.FUCSIA, (x + 2, y), 3)
                pygame.draw.polygon(p, C.FUCSIA, [(x - 5, y + 1), (x + 5, y + 1), (x, y + 7)])
            texto_slam(p, "¡LEALTAD!", (cx, caja.bottom - 26), 22, self.t, 1.0)
        elif d["dibujo"] == "glitch":
            rnd = random.Random(int(self.t * 12))
            for _ in range(18):
                y = rnd.randint(caja.top + 4, caja.bottom - 8)
                pygame.draw.rect(p, rnd.choice(C.CHICHA), (caja.left + 4 + rnd.randint(0, 40), y,
                                                           rnd.randint(40, caja.width - 60), rnd.randint(1, 5)))
            img = self.cristian(flex=int(self.t * 2) % 2 == 1)
            p.blit(img, (cx - img.get_width() // 2 + rnd.randint(-6, 6), cy - 64))
            R.texto_chicha(p, "ERROR 404", (cx + rnd.randint(-3, 3), caja.bottom - 24), 26,
                           colores=[C.VERDE, C.CELESTE], sombra=C.ROJO)
        elif d["dibujo"] == "urraca":
            p.blit(self.urraca, (cx - 150, cy - 40 + int(math.sin(self.t * 5) * 4)))
            p.blit(self.rep, (cx + 60, cy - 60))
            R.texto_chicha(p, "URRACA TV", (cx - 50, caja.bottom - 24), 22, sombra=C.MORADO)
        R.texto_chicha(p, d["titulo"], (C.ANCHO // 2, 234), 20, colores=[C.AMARILLO], sombra=C.FUCSIA)
        R.parrafo(p, d["texto"][: int(self.chars)], (50, 258), C.ANCHO - 100, 8, C.BLANCO, 6)
        parpadeo(p, "ENTER: siguiente   ESC: saltar", 346, self.t, GRIS_T)


# =================================================================== reglas
class Reglas(Estado):
    def evento(self, e):
        if es_confirmar(e) and self.t > 0.5:
            R.sonar("blip")
            self.app.siguiente()

    def dibujar(self, p, dt):
        fondo_chicha(p, self.t)
        R.texto_chicha(p, "¿CÓMO SE JUEGA?", (C.ANCHO // 2, 26), 24)
        marco(p, pygame.Rect(16, 48, 300, 270), C.CELESTE)
        marco(p, pygame.Rect(324, 48, 300, 270), C.FUCSIA)
        R.texto(p, "SOLO NECESITAS 2 COSAS", (166, 62), 8, C.CELESTE, centro=True)
        R.texto(p, "FLECHAS / WASD", (40, 84), 8, C.AMARILLO)
        R.texto(p, "para moverte", (40, 96), 6, C.BLANCO)
        R.texto(p, "ESPACIO (o clic)", (40, 116), 8, C.AMARILLO)
        R.texto(p, "para chismear con el megáfono", (40, 128), 6, C.BLANCO)
        R.texto(p, "y tomar fotos", (40, 138), 6, C.BLANCO)
        R.parrafo(p, "A los chismosos los reclutas solo con TOCARLOS. Cuando ESPACIO sirva, aparecerá "
                     "un aviso sobre tu cabeza.", (28, 160), 278, 6, C.VERDE, 5)
        R.texto(p, "LA REGLA DEL TIGRE", (166, 218), 8, C.NARANJA, centro=True)
        R.parrafo(p, "Un vecino SOLO se cree el chisme si lo oye de 3 FUENTES DISTINTAS: tú, cada chismoso "
                     "y los que ya se lo creyeron.", (28, 234), 278, 6, C.BLANCO, 5)
        for i, txt in enumerate(("0", "1", "2", "¡SE LO CREE!")):
            x = 40 + i * 64
            for k in range(3):
                col = C.COLOR_CREENCIA[i] if k < i else (50, 48, 60)
                pygame.draw.rect(p, col, (x + k * 6, 286, 4, 4))
            R.texto(p, txt, (x, 296), 6, C.COLOR_CREENCIA[i] if i else GRIS_T)
        R.texto(p, "LAS REGLAS", (474, 62), 8, C.FUCSIA, centro=True)
        reglas = [
            (C.VERDE, "GANAS si completas las 5 misiones: ensayo, Gamarra, Parque del Amor, la Boda y la "
                      "Plaza de Armas."),
            (C.ROJO, "PIERDES si se acaba el tiempo de una misión (puedes reintentarla)."),
            (C.FUCSIA, "CRISTIAN ahora es fiel y musculoso: su aura hace dudar. Con ESPACIO cerca de él "
                       "se queda posando."),
            (C.NARANJA, "KARLA grita '¡ES MI ESPOSO!' y te empuja."),
            (C.AMARILLO, "Las noticias de ÚLTIMO MINUTO traen famosos que cambian las reglas."),
        ]
        y = 80
        for col, txt in reglas:
            pygame.draw.rect(p, col, (334, y + 2, 5, 5))
            y = R.parrafo(p, txt, (346, y), 266, 6, C.BLANCO, 4) + 6
        parpadeo(p, "ENTER: ¡AL ENSAYO!", 336, self.t)


# =================================================================== tarjeta de misión
class TarjetaMision(Estado):
    def __init__(self, app, indice):
        super().__init__(app)
        self.indice = indice
        self.cfg = C.NIVELES[indice]
        R.musica("cumbia_chicha")
        self.icono = sprites.camara(4) if self.cfg["tipo"] == "fotos" else sprites.megafono(5)

    def evento(self, e):
        if es_confirmar(e) and self.t > 0.6:
            self.empezar()

    def empezar(self):
        R.sonar("blip")
        self.app.cambiar(Jugando(self.app, self.indice))

    def actualizar(self, dt):
        super().actualizar(dt)
        if self.t > 7:
            self.empezar()

    def dibujar(self, p, dt):
        fondo_chicha(p, self.t)
        total = len([x for x in C.FLUJO if isinstance(x, int)])
        R.texto(p, f"MISIÓN {self.indice + 1} DE {total}", (C.ANCHO // 2, 46), 10, C.CELESTE, centro=True)
        texto_slam(p, self.cfg["nombre"], (C.ANCHO // 2, 96), 34, self.t, 0.1, ondula=2)
        R.texto(p, self.cfg["subtitulo"], (C.ANCHO // 2, 136), 8, C.BLANCO, centro=True)
        if self.t > 0.4:
            r = pygame.Rect(90, 160, 460, 118)
            marco(p, r, C.AMARILLO)
            p.blit(self.icono, (r.x + 16, r.y + 30 + int(math.sin(self.t * 4) * 3)))
            R.texto(p, "OBJETIVO", (r.x + 100, r.y + 16), 8, C.NARANJA)
            R.parrafo(p, self.cfg["objetivo"], (r.x + 100, r.y + 32), 340, 8, C.VERDE, 6)
            if self.cfg["tipo"] != "tutorial":
                R.texto(p, f"TIEMPO: {self.cfg['duracion']} s", (r.x + 100, r.y + 64), 8, C.AMARILLO)
            R.parrafo(p, "TIP: " + self.cfg["consejo"], (r.x + 100, r.y + 82), 340, 6, C.BLANCO, 5)
        parpadeo(p, "ENTER: empezar", 314, self.t)


# =================================================================== jugando
class Jugando(Estado):
    def __init__(self, app, indice):
        super().__init__(app)
        self.indice = indice
        self.nivel = crear_nivel(indice, titular=app.titular)
        self.pausa = False
        self.tension = False
        self.fin_timer = 0.0

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and not self.pausa:
            self.nivel.clic()
            return
        if e.type != pygame.KEYDOWN:
            return
        if self.pausa:
            if e.key in (pygame.K_p, pygame.K_RETURN):
                self.pausa = False
            elif e.key == pygame.K_ESCAPE:
                self.app.cambiar(Titulo(self.app))
            elif e.key == pygame.K_r:
                self.app.cambiar(Jugando(self.app, self.indice))
            return
        if e.key in (pygame.K_p, pygame.K_ESCAPE):
            self.pausa = True
        elif not self.nivel.terminado:
            self.nivel.tecla(e.key)

    def actualizar(self, dt):
        if self.pausa:
            return
        super().actualizar(dt)
        n = self.nivel
        res = n.actualizar(dt, pygame.key.get_pressed())
        if not self.tension and n.tipo != "tutorial" and n.tiempo < 15 and not res:
            self.tension = True
            R.musica("cumbia_tension", 0.5)
        if res:
            self.fin_timer += dt
            if self.fin_timer > 1.3:
                st = self.app.stats_totales
                for k, v in n.stats.items():
                    st[k] = st.get(k, 0) + v
                if n.tipo != "tutorial":
                    st["tiempo"] = st.get("tiempo", 0) + (n.cfg["duracion"] - n.tiempo)
                if res == "victoria":
                    puntos = n.puntos()
                    self.app.puntaje += puntos
                    self.app.cambiar(MisionSuperada(self.app, n, puntos))
                else:
                    self.app.cambiar(Derrota(self.app, self.indice, n))

    def dibujar(self, p, dt):
        self.nivel.dibujar(p, 0 if self.pausa else dt)
        if self.nivel.terminado:
            if self.nivel.terminado == "victoria":
                msg = "¡ENSAYO COMPLETO!" if self.nivel.tipo == "tutorial" else "¡MISIÓN CUMPLIDA!"
            else:
                msg = "¡SE ACABÓ EL TIEMPO!"
            texto_slam(p, msg, (C.ANCHO // 2, C.ALTO // 2), 30, self.fin_timer, 0, ondula=3)
        if self.pausa:
            velo = pygame.Surface((C.ANCHO, C.ALTO), pygame.SRCALPHA)
            velo.fill((0, 0, 0, 170))
            p.blit(velo, (0, 0))
            R.texto_chicha(p, "PAUSA", (C.ANCHO // 2, 130), 36)
            R.texto(p, "P / ENTER: seguir    R: reiniciar misión    ESC: menú", (C.ANCHO // 2, 190), 8,
                    C.BLANCO, centro=True)


# =================================================================== entre misiones
class MisionSuperada(Estado):
    def __init__(self, app, nivel, puntos):
        super().__init__(app)
        self.nivel = nivel
        self.puntos = puntos
        self.particulas = []
        R.sonar("victoria")
        R.musica("cumbia_chicha")

    def evento(self, e):
        if es_confirmar(e) and self.t > 0.8:
            self.app.siguiente()

    def actualizar(self, dt):
        super().actualizar(dt)
        if random.random() < 0.3:
            confeti(self.particulas, (random.randint(0, C.ANCHO), -5), 3)
        self.particulas = [x for x in self.particulas if x.actualizar(dt)]
        if self.t > 8:
            self.app.siguiente()

    def dibujar(self, p, dt):
        fondo_chicha(p, self.t)
        n = self.nivel
        titulo = "¡ENSAYO APROBADO!" if n.tipo == "tutorial" else "¡AMPAY CONSEGUIDO!"
        texto_slam(p, titulo, (C.ANCHO // 2, 70), 30, self.t, 0.05, ondula=3)
        st = n.stats
        if n.tipo == "fotos":
            lineas = [f"Fotos sacadas de contexto: {st['fotos']}", f"Disparos de cámara: {st['ampays']}"]
            for i, (foto, tit, ver) in enumerate(n.fotos):  # las fotos, en fila
                img = Polaroid.tarjeta(foto, tit, ver, 110)
                img = pygame.transform.rotozoom(img, (-1) ** i * 5, 0.8)
                p.blit(img, (60 + i * 180, 186))
        elif n.tipo == "tutorial":
            lineas = ["Ya sabes reclutar, chismear y hacer posar a Cristian.", "Ahora, a la calle."]
        else:
            lineas = [f"Se lo creyó el {int(n.porcentaje * 100)}% de {n.cfg['nombre'].title()}",
                      f"Vecinos convencidos: {st['convertidos']}",
                      f"Veces que Cristian posó para la foto: {st['cristian_aturdido']}"]
        lineas.append(f"Tiempo que sobró: {int(n.tiempo)} s" if n.tipo != "tutorial" else "")
        marco(p, pygame.Rect(110, 108, 420, 70 if n.tipo == "fotos" else 120), C.VERDE)
        for i, ln in enumerate(lineas):
            R.texto(p, ln, (C.ANCHO // 2, 124 + i * 18), 8, C.BLANCO if i else C.AMARILLO, centro=True)
        if self.t > 0.6:
            k = min(1, (self.t - 0.6) / 0.8)
            R.texto_chicha(p, f"+{int(self.puntos * k)} PTS", (C.ANCHO // 2, 270 if n.tipo != "fotos" else 330),
                           22, colores=[C.VERDE, C.AMARILLO], sombra=C.NEGRO)
        for x in self.particulas:
            x.dibujar(p)
        parpadeo(p, "ENTER: continuar", 316 if n.tipo != "fotos" else 348, self.t)


class Derrota(Estado):
    def __init__(self, app, indice, nivel):
        super().__init__(app)
        self.indice = indice
        self.nivel = nivel
        self.ping = sprites.pinguino(5)
        R.musica(None)
        R.sonar("derrota")

    def evento(self, e):
        if self.t < 0.8:
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.cambiar(Titulo(self.app))
        elif es_confirmar(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_r):
            self.app.cambiar(TarjetaMision(self.app, self.indice))

    def dibujar(self, p, dt):
        p.fill((14, 18, 40))
        for i in range(40):  # nieve antártica
            x = (i * 53 + int(self.t * 20 * (1 + i % 3))) % C.ANCHO
            y = (i * 37 + int(self.t * 30 * (1 + i % 2))) % C.ALTO
            pygame.draw.rect(p, (220, 230, 255), (x, y, 2, 2))
        texto_slam(p, "URRACA TV CANCELADO", (C.ANCHO // 2, 60), 28, self.t, 0, colores=[C.ROJO, C.BLANCO],
                   sombra=C.NEGRO)
        n = self.nivel
        if n.tipo == "fotos":
            msg = f"Solo conseguiste {len(n.fotos)} de {n.meta} fotos"
        else:
            msg = f"Solo se lo creyó el {int(n.porcentaje * 100)}% (meta: {int(n.cfg['meta'] * 100)}%)"
        R.texto(p, msg, (C.ANCHO // 2, 100), 8, C.BLANCO, centro=True)
        R.texto(p, "En su lugar, el canal transmitirá:", (C.ANCHO // 2, 130), 8, GRIS_T, centro=True)
        for k in range(3):
            p.blit(self.ping, (200 + k * 90, 160 + int(abs(math.sin(self.t * 3 + k)) * -8)))
        R.texto_chicha(p, "DOCUMENTALES DE PINGÜINOS", (C.ANCHO // 2, 236), 20, colores=[C.CELESTE, C.BLANCO],
                       sombra=C.MORADO)
        R.texto(p, "Cristian sigue fiel. Karla, feliz. El universo, bugueado.", (C.ANCHO // 2, 270), 6, C.BLANCO,
                centro=True)
        parpadeo(p, "ENTER / R: reintentar misión     ESC: menú", 310, self.t)


# =================================================================== interludio: arma el titular
class ArmaTitular(Estado):
    PASOS = [
        ("1. ¿QUIÉN?", ["CRISTIAN", "EL CUMBIAMBERO MUSCULOSO", "EL ESPOSO DE KARLA"]),
        ("2. ¿QUÉ HIZO?", ["FUE VISTO CON", "LE GUIÑÓ EL OJO A", "COMPARTIÓ SU CHICHA MORADA CON"]),
        ("3. ¿CON QUIÉN?", ["UNA SEÑORA EN GAMARRA", "SU PROPIA SOMBRA", "EL MANIQUÍ DE UN PUESTO"]),
    ]

    def __init__(self, app):
        super().__init__(app)
        self.paso = 0
        self.sel = 0
        self.elegidas = []
        self.t_final = None
        R.musica("cumbia_chicha", 0.3)

    @property
    def titular(self):
        return " ".join(self.elegidas)

    def elegir(self):
        R.sonar("chisme")
        self.elegidas.append(self.PASOS[self.paso][1][self.sel])
        self.paso += 1
        self.sel = 0
        if self.paso >= len(self.PASOS):
            self.t_final = 0.0
            self.app.titular = self.titular
            self.app.puntaje += 50

    def evento(self, e):
        if self.t_final is not None:
            if es_confirmar(e) and self.t_final > 3.2:
                self.app.siguiente()
            return
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % 3
                R.sonar("blip")
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % 3
                R.sonar("blip")
            elif e.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.sel = e.key - pygame.K_1
                self.elegir()
            elif e.key in CONFIRMAR:
                self.elegir()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i in range(3):
                if self.caja(i).collidepoint(e.pos):
                    self.sel = i
                    self.elegir()

    def caja(self, i):
        return pygame.Rect(110, 96 + i * 40, 420, 30)

    def actualizar(self, dt):
        super().actualizar(dt)
        if self.t_final is not None:
            antes = self.t_final
            self.t_final += dt
            if antes < 1.6 <= self.t_final:
                R.sonar("ampay")

    def dibujar(self, p, dt):
        p.fill((16, 12, 26))
        for k in range(4):  # monitores de la sala de edición
            x = 20 + k * 156
            pygame.draw.rect(p, (40, 36, 56), (x, 296, 132, 34))
            pygame.draw.rect(p, C.CHICHA[k], (x + 4, 300, 124, 24))
            for y in range(300, 324, 3):
                pygame.draw.line(p, (0, 0, 0), (x + 4, y), (x + 127, y))
        R.texto_chicha(p, "ARMA EL TITULAR", (C.ANCHO // 2, 28), 26)
        R.texto(p, "SALA DE EDICIÓN DE URRACA TV", (C.ANCHO // 2, 56), 8, C.CELESTE, centro=True)
        if self.t_final is None:
            etiqueta, opciones = self.PASOS[self.paso]
            R.texto(p, etiqueta, (C.ANCHO // 2, 78), 10, C.AMARILLO, centro=True)
            for i, op in enumerate(opciones):
                r = self.caja(i)
                sel = i == self.sel
                pygame.draw.rect(p, C.FUCSIA if sel else (40, 36, 56), r)
                pygame.draw.rect(p, C.AMARILLO if sel else GRIS_T, r, 2)
                R.texto(p, f"{i + 1}. {op}", (r.x + 14, r.y + 11), 8, C.BLANCO)
                if sel:
                    R.texto(p, "<", (r.right - 16 - int(abs(math.sin(self.t * 6)) * 4), r.y + 11), 8, C.AMARILLO)
            R.texto(p, "FLECHAS + ENTER, o las teclas 1 2 3, o clic", (C.ANCHO // 2, 226), 6, GRIS_T, centro=True)
            # vista previa en el ticker
            prev = " ".join(self.elegidas + ["..."])
            pygame.draw.rect(p, C.AMARILLO, (0, 250, C.ANCHO, 22))
            pygame.draw.rect(p, C.ROJO, (0, 250, 120, 22))
            R.texto(p, "EXCLUSIVA", (60, 261), 8, C.BLANCO, centro=True, sombra=None)
            R.texto(p, prev, (128, 257), 6, C.NEGRO, sombra=None)
        else:
            t = self.t_final
            r = pygame.Rect(60, 84, 520, 150)
            pygame.draw.rect(p, C.NEGRO, r)
            pygame.draw.rect(p, C.ROJO, r, 3)
            R.texto(p, "ÚLTIMO MINUTO", (r.x + 10, r.y + 10), 8, C.ROJO)
            n = int(t * 40)
            R.parrafo(p, self.titular[:n], (r.x + 16, r.y + 32), r.width - 32, 10, C.AMARILLO, 8)
            if t > 1.6:  # sello que cae
                k = slam(t, 1.6)
                sello = pygame.Surface((180, 40), pygame.SRCALPHA)
                pygame.draw.rect(sello, C.ROJO, (0, 0, 180, 40), 4)
                R.texto_chicha(sello, "¡EXCLUSIVA!", (90, 20), 20, colores=[C.ROJO], sombra=C.NEGRO)
                img = pygame.transform.rotozoom(sello, 12, k)
                p.blit(img, img.get_rect(center=(r.right - 110, r.bottom - 24)))
            if t > 2.4:
                R.texto(p, "FUENTE: 'me dijeron'", (r.x + 16, r.bottom - 22), 6, GRIS_T)
            if t > 3.0:
                R.parrafo(p, "Lo que pasó de verdad: Cristian le preguntó la hora a alguien. "
                             "Este titular saldrá en el ticker de las próximas misiones.",
                          (C.ANCHO // 2, 248), 520, 6, C.BLANCO, 5, centro=True)
                parpadeo(p, "ENTER: continuar", 344, self.t)


# =================================================================== interludio: la entrevista editada
class Entrevista(Estado):
    PREGUNTAS = [
        ("¿Le eres infiel a Karla?",
         [("Yo", False), ("NO", True), ("le soy infiel a Karla,", False), ("jamás.", True)]),
        ("¿Qué hacías en el Parque del Amor?",
         [("Fui a correr.", True), ("NO", True), ("estaba con otra mujer,", False), ("estaba con mi entrenador.", True)]),
        ("¿Por qué estás tan musculoso?",
         [("Entreno por Karla.", True), ("Ya", False), ("NO", True), ("tengo tiempo para andar con otras.", False)]),
    ]

    def __init__(self, app):
        super().__init__(app)
        self.fase = 0          # 0 elegir, 1 pregunta, 2 respuesta, 3 edición, 4 al aire
        self.sel = 0
        self.tf = 0.0
        self.fondo = None
        self.rep = [sprites.retrato(sprites.REPORTERA, ("microfono", "pelo_largo"), escala=5, boca=b) for b in (0, 1)]
        self.cri = [sprites.escalar(sprites.construir_cristian(boca=b), 5) for b in (0, 1)]
        self.cri_flex = sprites.escalar(sprites.construir_cristian(flex=True), 5)
        self.tijera = sprites.tijera(3)
        self.cortes_hechos = 0
        self.t_corte = 0.0
        R.musica("cumbia_chicha", 0.25)

    @property
    def tokens(self):
        return self.PREGUNTAS[self.sel][1]

    def respuesta(self):
        return " ".join(t for t, _ in self.tokens)

    def al_aire(self):
        partes, cortado = [], False
        for t, cortar in self.tokens:
            if cortar:
                if not cortado:
                    partes.append("...")
                cortado = True
            else:
                partes.append(t)
                cortado = False
        return " ".join(partes)

    def evento(self, e):
        if self.fase == 0:
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % 3
                R.sonar("blip")
            elif e.type == pygame.KEYDOWN and e.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % 3
                R.sonar("blip")
            elif e.type == pygame.KEYDOWN and e.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.sel = e.key - pygame.K_1
                self.pasar(1)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for i in range(3):
                    if pygame.Rect(90, 230 + i * 34, 460, 26).collidepoint(e.pos):
                        self.sel = i
                        self.pasar(1)
            elif es_confirmar(e):
                self.pasar(1)
        elif es_confirmar(e):
            if self.fase in (1, 2) and self.tf > 0.6:
                self.pasar(self.fase + 1)
            elif self.fase == 4 and self.tf > 2.0:
                self.app.puntaje += 50
                self.app.siguiente()

    def pasar(self, fase):
        R.sonar("blip")
        self.fase = fase
        self.tf = 0.0

    def actualizar(self, dt):
        super().actualizar(dt)
        self.tf += dt
        if self.fase in (1, 2) and self.tf > 4.5:
            self.pasar(self.fase + 1)
        if self.fase == 3:
            cortes = [i for i, (_, c) in enumerate(self.tokens) if c]
            self.t_corte += dt
            if self.t_corte > 0.75 and self.cortes_hechos < len(cortes):
                self.t_corte = 0
                self.cortes_hechos += 1
                R.sonar("tijera")
            if self.cortes_hechos >= len(cortes) and self.t_corte > 1.0:
                self.pasar(4)
                R.sonar("se_lo_creyo")

    def dibujar_set(self, p):
        if self.fondo is None:
            from .escenarios import Escenario
            self.fondo = Escenario("set").fondo.copy()
            velo = pygame.Surface((C.ANCHO, C.ALTO), pygame.SRCALPHA)
            velo.fill((0, 0, 0, 120))
            self.fondo.blit(velo, (0, 0))
        p.blit(self.fondo, (0, 0))

    def dibujar(self, p, dt):
        self.dibujar_set(p)
        R.texto_chicha(p, "ENTREVISTA EXCLUSIVA", (C.ANCHO // 2, 92), 22)
        habla_rep = self.fase in (0, 1)
        habla_cri = self.fase == 2
        boca = int(self.t * 8) % 2
        p.blit(self.rep[boca if habla_rep and self.fase == 1 else 0], (60, 110 + (0 if habla_rep else 6)))
        cri = self.cri_flex if (self.fase == 2 and self.tf > 3.2) else self.cri[boca if habla_cri else 0]
        p.blit(cri, (C.ANCHO - 60 - cri.get_width(), 104))
        R.texto(p, "TÚ", (100, 228), 8, C.FUCSIA, centro=True, borde=1)
        R.texto(p, "CRISTIAN", (C.ANCHO - 110, 228), 8, C.AMARILLO, centro=True, borde=1)
        caja = pygame.Rect(40, 238, C.ANCHO - 80, 96)
        if self.fase == 0:
            R.texto(p, "Elige tu pregunta (la que sea, igual la vamos a editar):", (C.ANCHO // 2, 222), 6,
                    C.BLANCO, centro=True, borde=1)
            for i, (q, _) in enumerate(self.PREGUNTAS):
                r = pygame.Rect(90, 236 + i * 34, 460, 26)
                sel = i == self.sel
                pygame.draw.rect(p, C.FUCSIA if sel else (30, 26, 44), r)
                pygame.draw.rect(p, C.AMARILLO if sel else GRIS_T, r, 2)
                R.texto(p, f"{i + 1}. {q}", (r.x + 12, r.y + 9), 8, C.BLANCO)
            return
        marco(p, caja, C.CELESTE)
        if self.fase == 1:
            q = self.PREGUNTAS[self.sel][0]
            R.texto(p, "TÚ:", (caja.x + 12, caja.y + 12), 8, C.FUCSIA)
            R.parrafo(p, q[: int(self.tf * 40)], (caja.x + 12, caja.y + 30), caja.width - 24, 10, C.BLANCO, 6)
        elif self.fase == 2:
            R.texto(p, "CRISTIAN:", (caja.x + 12, caja.y + 12), 8, C.AMARILLO)
            R.parrafo(p, self.respuesta()[: int(self.tf * 30)], (caja.x + 12, caja.y + 30), caja.width - 24, 10,
                      C.BLANCO, 6)
        elif self.fase == 3:
            R.texto(p, "SALA DE EDICIÓN: cortando lo que no sirve...", (caja.x + 12, caja.y + 10), 8, C.ROJO)
            self.dibujar_tokens(p, caja)
        elif self.fase == 4:
            pygame.draw.rect(p, C.NEGRO, caja)
            pygame.draw.rect(p, C.ROJO, caja, 3)
            if int(self.t * 2) % 2:
                pygame.draw.rect(p, C.ROJO, (caja.right - 74, caja.y + 6, 66, 14))
                R.texto(p, "AL AIRE", (caja.right - 41, caja.y + 13), 6, C.BLANCO, centro=True, sombra=None)
            R.texto(p, "ASÍ SALIÓ EN URRACA TV:", (caja.x + 12, caja.y + 10), 8, C.ROJO)
            R.parrafo(p, f"CRISTIAN: \"{self.al_aire()}\"", (caja.x + 12, caja.y + 30), caja.width - 24, 10,
                      C.AMARILLO, 6)
            if self.tf > 1.2:
                R.texto(p, "No hizo falta mentir. Bastó con cortar.", (caja.centerx, caja.bottom - 12), 6, C.VERDE,
                        centro=True)
            if self.tf > 0.3:
                texto_slam(p, "¡¡ESCÁNDALO!!", (C.ANCHO // 2, 160), 30, self.tf, 0.3, ondula=3)
            if self.tf > 2.0:
                parpadeo(p, "ENTER: continuar", 350, self.t)

    def dibujar_tokens(self, p, caja):
        f = R.fuente("pixel", 10)
        x, y = caja.x + 12, caja.y + 32
        corte_idx = 0
        objetivo = None
        for texto_t, cortar in self.tokens:
            w = f.size(texto_t + " ")[0]
            if x + w > caja.right - 12:
                x, y = caja.x + 12, y + 20
            if cortar:
                corte_idx += 1
                hecho = corte_idx <= self.cortes_hechos
                if hecho:
                    R.texto(p, texto_t, (x, y), 10, (120, 40, 50))
                    pygame.draw.line(p, C.ROJO, (x - 2, y + 5), (x + w - 8, y + 5), 2)
                else:
                    R.texto(p, texto_t, (x, y), 10, C.BLANCO)
                    if objetivo is None:
                        objetivo = (x + w // 2, y - 6)
            else:
                R.texto(p, texto_t, (x, y), 10, C.AMARILLO)
            x += w
        if objetivo:  # la tijera viaja hasta la palabra que va a cortar
            abre = int(abs(math.sin(self.t * 14)) * 3)
            p.blit(self.tijera, (objetivo[0] - 12, objetivo[1] - 26 - abre))


# =================================================================== victoria final
class VictoriaFinal(Estado):
    def __init__(self, app):
        super().__init__(app)
        R.musica(None)
        self.particulas = []
        self.fase = 0
        self.burbujas = []
        for _ in range(40):  # los chismes de todo Lima vuelan al centro
            a = random.uniform(0, math.tau)
            d = random.uniform(380, 520)
            self.burbujas.append([pygame.Vector2(C.ANCHO / 2 + math.cos(a) * d, C.ALTO / 2 + math.sin(a) * d),
                                  random.choice(["¡INFIEL!", "DICEN...", "¡AMPAY!", "LO VI", "¡YO SABÍA!"]),
                                  random.choice(C.CHICHA), random.uniform(0, 0.8)])
        self.rugio = False
        self.cristian = sprites.escalar(sprites.construir_cristian(flex=True), 4)
        puntos = app.puntaje
        self.record_anterior = leer_record()
        self.nuevo_record = puntos > self.record_anterior
        if self.nuevo_record:
            guardar_record(puntos)

    def evento(self, e):
        if es_confirmar(e):
            if self.fase == 0:
                self.t = max(self.t, 6.0)
            elif self.t > 6:
                self.app.cambiar(Creditos(self.app))

    def actualizar(self, dt):
        super().actualizar(dt)
        if self.fase == 0:
            for b in self.burbujas:
                if self.t > b[3]:
                    centro = pygame.Vector2(C.ANCHO / 2, C.ALTO / 2 + 20)
                    b[0] += (centro - b[0]) * min(1, dt * 2.2)
            if self.t > 2.6 and not self.rugio:
                self.rugio = True
                R.sonar("rugido")
                confeti(self.particulas, (C.ANCHO / 2, C.ALTO / 2), 60)
            if self.t >= 6.0:
                self.fase = 1
                self.t = 0
                R.sonar("victoria")
                R.musica("cumbia_chicha")
        if random.random() < (0.6 if self.fase == 0 and self.rugio else 0.2):
            confeti(self.particulas, (random.randint(0, C.ANCHO), random.randint(0, 60)), 4)
        self.particulas = [x for x in self.particulas if x.actualizar(dt)]

    def dibujar(self, p, dt):
        if self.fase == 0:
            if self.t < 2.6:
                p.fill((12, 8, 20))
                for b in self.burbujas:
                    if self.t > b[3]:
                        R.texto(p, b[1], (int(b[0].x), int(b[0].y)), 8, b[2], centro=True, borde=1)
                r = int(max(0, self.t - 1.2) * 40)
                if r:
                    pygame.draw.circle(p, C.NARANJA, (C.ANCHO // 2, C.ALTO // 2 + 20), r)
                R.texto(p, "TODO LIMA LO ESTÁ REPITIENDO...", (C.ANCHO // 2, 30), 8, C.BLANCO, centro=True)
            else:
                k = self.t - 2.6
                fondo_chicha(p, self.t * 3, oscuro=False)
                velo = pygame.Surface((C.ANCHO, C.ALTO), pygame.SRCALPHA)
                velo.fill((10, 8, 18, 120))
                p.blit(velo, (0, 0))
                escala = min(1.0, k / 0.35) * (1 + 0.15 * math.exp(-k * 4) * math.sin(k * 25))
                tig = sprites.tigre(4, self.t)
                tig = pygame.transform.rotozoom(tig, 0, max(0.05, escala))
                off = random.randint(-5, 5) if k < 0.8 else 0
                p.blit(tig, tig.get_rect(center=(C.ANCHO // 2 + off, C.ALTO // 2 + 50)))
                if k < 0.15:
                    blanco = pygame.Surface((C.ANCHO, C.ALTO))
                    blanco.fill((255, 255, 255))
                    blanco.set_alpha(int(255 * (1 - k / 0.15)))
                    p.blit(blanco, (0, 0))
                texto_slam(p, "¡AMPAY!", (C.ANCHO // 2, 46), 44, k, 0.3, ondula=4)
                if k > 1.2:
                    R.texto(p, "EL CHISME SE HIZO REALIDAD", (C.ANCHO // 2, 90), 10, C.AMARILLO, centro=True, borde=1)
        else:
            fondo_chicha(p, self.t)
            R.texto_chicha(p, "¡TODO LIMA SE LO CREYÓ!", (C.ANCHO // 2, 30), 26, t=self.t, ondula=2)
            p.blit(sprites.tigre(2, self.t), (24, 56))
            p.blit(self.cristian, (C.ANCHO - 120, 62))
            R.texto(p, "*sigue siendo fiel*", (C.ANCHO - 80, 168), 6, C.CELESTE, centro=True)
            marco(p, pygame.Rect(40, 184, C.ANCHO - 80, 92), C.FUCSIA)
            lineas = [
                (C.BLANCO, "Cristian sigue siendo fiel. Pero ya nadie le cree."),
                (C.AMARILLO, "Tres personas hicieron un tigre... y tú fuiste las tres."),
                (C.NARANJA, "MORALEJA: antes de compartir, pregunta"),
                (C.VERDE, "¿Y LA FUENTE?"),
            ]
            for i, (col, ln) in enumerate(lineas):
                R.texto(p, ln, (C.ANCHO // 2, 200 + i * 19), 8 if i < 3 else 12, col, centro=True, borde=1)
            pts = self.app.puntaje
            k = min(1, self.t / 1.5)
            R.texto_chicha(p, f"RATING: {int(pts * k)} PTS", (C.ANCHO // 2, 296), 18, colores=[C.VERDE, C.AMARILLO],
                           sombra=C.NEGRO)
            if self.t > 1.5:
                R.texto(p, f"Rango: {rango(pts)}", (C.ANCHO // 2, 318), 8, C.FUCSIA, centro=True, borde=1)
                if self.nuevo_record and int(self.t * 3) % 2:
                    R.texto(p, "¡NUEVO RÉCORD!", (C.ANCHO - 70, 296), 8, C.ROJO, centro=True, borde=1)
            if self.t > 6:
                parpadeo(p, "ENTER: créditos", 342, self.t)
        for x in self.particulas:
            x.dibujar(p)


class Creditos(Estado):
    def evento(self, e):
        if es_confirmar(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            self.app.cambiar(Titulo(self.app))

    def dibujar(self, p, dt):
        fondo_chicha(p, self.t)
        R.texto_chicha(p, "CRÉDITOS", (C.ANCHO // 2, 40), 30)
        y = 84
        R.texto(p, C.CURSO + " · Videojuego en PyGame", (C.ANCHO // 2, y), 8, C.CELESTE, centro=True)
        y += 26
        for nombre in C.CREDITOS:
            R.texto(p, nombre, (C.ANCHO // 2, y), 10, C.AMARILLO, centro=True, borde=1)
            y += 20
        y += 10
        for ln in ("Gráficos: pixel art generado por código (pygame.draw)",
                   "Música y sonidos: sintetizados por código (herramientas/generar_sonidos.py)",
                   "Fuentes: Bungee y Press Start 2P (SIL Open Font License)",
                   "Inspirado en el proverbio chino Tres personas hacen un tigre y en la farándula 2026",
                   "Parodia sin fines de lucro: los personajes son caricaturas de ficción."):
            R.texto(p, ln, (C.ANCHO // 2, y), 6, C.BLANCO, centro=True)
            y += 16
        parpadeo(p, "ENTER: volver al inicio", 336, self.t)


# =================================================================== app
class App:
    def __init__(self, pantalla):
        self.pantalla = pantalla
        self.reloj = pygame.time.Clock()
        self.nueva_partida()
        self.estado = Titulo(self)
        self.corriendo = True

    def nueva_partida(self):
        self.stats_totales = {"reclutados": 0, "ampays": 0, "convertidos": 0, "cristian_aturdido": 0, "fotos": 0,
                              "chismeados": 0, "tiempo": 0.0}
        self.puntaje = 0
        self.titular = None
        self.paso = -1

    def siguiente(self):
        """Avanza al siguiente elemento de config.FLUJO."""
        self.paso += 1
        if self.paso >= len(C.FLUJO):
            self.cambiar(VictoriaFinal(self))
            return
        item = C.FLUJO[self.paso]
        if item == "titular":
            self.cambiar(ArmaTitular(self))
        elif item == "entrevista":
            self.cambiar(Entrevista(self))
        else:
            self.cambiar(TarjetaMision(self, item))

    def cambiar(self, nuevo):
        self.estado = nuevo

    def bucle(self):
        while self.corriendo:
            dt = min(0.05, self.reloj.tick(C.FPS) / 1000)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.corriendo = False
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                else:
                    self.estado.evento(e)
            self.estado.actualizar(dt)
            self.estado.dibujar(self.pantalla, dt)
            pygame.display.flip()
