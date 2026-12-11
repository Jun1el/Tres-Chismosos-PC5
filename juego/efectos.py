"""Efectos visuales: ondas, partículas, textos flotantes, cut-ins estilo anime, la pantalla
de ÚLTIMO MINUTO, polaroids, lluvia con charcos, grietas del temblor y fuegos artificiales."""
import math
import random
import pygame

from . import config as C
from . import recursos as R


class Onda:
    def __init__(self, pos, radio, color, dur=0.35, grosor=2):
        self.pos, self.radio, self.color, self.dur, self.t, self.grosor = pygame.Vector2(pos), radio, color, dur, 0.0, grosor

    def actualizar(self, dt):
        self.t += dt
        return self.t < self.dur

    def dibujar(self, s):
        k = self.t / self.dur
        r = max(1, int(self.radio * (0.2 + 0.8 * k)))
        pygame.draw.circle(s, self.color, (int(self.pos.x), int(self.pos.y) - 6), r, self.grosor)


class OndaChisme:
    """El megáfono de la reportera: arcos de sonido + palabras 'bla' que salen volando."""
    PALABRAS = ["BLA", "BLA", "¡INFIEL!", "DICEN", "BLA", "¡AMPAY!", "OYE", "BLA"]

    def __init__(self, pos, radio, color=C.AMARILLO, dur=0.45):
        self.pos, self.radio, self.color, self.dur, self.t = pygame.Vector2(pos), radio, color, dur, 0.0
        self.angulos = [random.uniform(0, math.tau) for _ in range(6)]
        self.textos = [random.choice(self.PALABRAS) for _ in range(6)]

    def actualizar(self, dt):
        self.t += dt
        return self.t < self.dur

    def dibujar(self, s):
        k = self.t / self.dur
        cx, cy = int(self.pos.x), int(self.pos.y) - 8
        for i in range(3):
            kk = k - i * 0.15
            if 0 < kk < 1:
                r = int(self.radio * kk)
                pygame.draw.circle(s, self.color if i != 1 else C.BLANCO, (cx, cy), max(2, r), 2 if i == 0 else 1)
        for a, txt in zip(self.angulos, self.textos):
            r = self.radio * min(1, k * 1.2)
            R.texto(s, txt, (cx + int(math.cos(a) * r), cy + int(math.sin(a) * r * 0.7)), 6,
                    C.CHICHA[int(a * 3) % 6], centro=True, borde=1)


class Particula:
    def __init__(self, pos, vel, color, vida=0.6, tam=2, gravedad=120):
        self.pos, self.vel, self.color, self.vida, self.tam = pygame.Vector2(pos), pygame.Vector2(vel), color, vida, tam
        self.gravedad = gravedad

    def actualizar(self, dt):
        self.vida -= dt
        self.pos += self.vel * dt
        self.vel.y += self.gravedad * dt
        return self.vida > 0

    def dibujar(self, s):
        pygame.draw.rect(s, self.color, (int(self.pos.x), int(self.pos.y), self.tam, self.tam))


class Simbolo(Particula):
    """Partícula con texto (signos de interrogación de Koky, corazones, notas...)."""

    def __init__(self, pos, vel, txt, color, vida=1.0, tam=8):
        super().__init__(pos, vel, color, vida, tam, gravedad=-20)
        self.txt = txt

    def dibujar(self, s):
        R.texto(s, self.txt, (int(self.pos.x), int(self.pos.y)), self.tam, self.color, centro=True, borde=1)


class TextoFlotante:
    def __init__(self, pos, txt, color=C.AMARILLO, dur=1.0, tam=8):
        self.pos, self.txt, self.color, self.dur, self.t, self.tam = pygame.Vector2(pos), txt, color, dur, 0.0, tam

    def actualizar(self, dt):
        self.t += dt
        self.pos.y -= 18 * dt
        return self.t < self.dur

    def dibujar(self, s):
        R.texto(s, self.txt, (int(self.pos.x), int(self.pos.y)), self.tam, self.color, centro=True, borde=1)


def confeti(lista, pos, n=14, colores=None):
    colores = colores or C.CHICHA
    for _ in range(n):
        ang = random.uniform(0, math.tau)
        v = random.uniform(40, 110)
        lista.append(Particula(pos, (math.cos(ang) * v, math.sin(ang) * v - 50), random.choice(colores),
                               random.uniform(0.4, 0.9)))


def fuego_artificial(lista, pos, colores):
    for k in range(24):
        ang = k / 24 * math.tau
        v = random.uniform(60, 90)
        lista.append(Particula(pos, (math.cos(ang) * v, math.sin(ang) * v), random.choice(colores), 0.9, 2, 40))


class CutIn:
    """Panel diagonal con líneas de velocidad, al estilo de un anime shōnen."""

    def __init__(self, texto, retrato=None, color=C.FUCSIA, dur=1.0):
        self.texto, self.retrato, self.color, self.dur, self.t = texto, retrato, color, dur, 0.0

    def actualizar(self, dt):
        self.t += dt
        return self.t < self.dur

    def dibujar(self, s):
        k = self.t / self.dur
        entrada = min(1, self.t / 0.12)
        salida = 1 if k < 0.8 else 1 - (k - 0.8) / 0.2
        alto = int(70 * entrada * salida)
        if alto <= 2:
            return
        cy = C.ALTO // 2 - 10
        banda = pygame.Surface((C.ANCHO, alto), pygame.SRCALPHA)
        banda.fill((*C.NEGRO, 235))
        rnd = random.Random(int(self.t * 30))
        for _ in range(26):  # líneas de velocidad
            y = rnd.randint(0, alto)
            x = rnd.randint(-100, C.ANCHO)
            pygame.draw.line(banda, (*self.color, 160), (x, y), (x + rnd.randint(60, 200), y), 1)
        s.blit(banda, (0, cy - alto // 2))
        pygame.draw.line(s, self.color, (0, cy - alto // 2), (C.ANCHO, cy - alto // 2), 3)
        pygame.draw.line(s, self.color, (0, cy + alto // 2), (C.ANCHO, cy + alto // 2), 3)
        if self.retrato is not None:
            rx = int(-60 + 140 * min(1, self.t / 0.15))
            s.blit(self.retrato, (rx, cy - self.retrato.get_height() // 2))
        if alto > 40:
            desliz = int((1 - min(1, self.t / 0.15)) * 200)
            R.texto_chicha(s, self.texto, (C.ANCHO // 2 + 50 + desliz, cy), 30, t=self.t, ondula=2)


# ------------------------------------------------------------------ ÚLTIMO MINUTO
_ESTATICA = []


def estatica(i):
    """Cuadros de 'nieve' de televisión (se generan una vez y se reciclan)."""
    if not _ESTATICA:
        rnd = random.Random(4)
        for _ in range(4):
            s = pygame.Surface((160, 90))
            for y in range(90):
                for x in range(160):
                    v = rnd.randint(0, 255)
                    s.set_at((x, y), (v, v, v))
            _ESTATICA.append(pygame.transform.scale(s, (C.ANCHO, C.ALTO)))
    return _ESTATICA[i % 4]


class NoticiaFlash:
    """Pantalla completa de ÚLTIMO MINUTO: estática → franja roja → retrato del famoso → titular."""

    def __init__(self, info, retrato, dur=C.TRANSICION_NOTICIA):
        self.info, self.retrato, self.dur, self.t = info, retrato, dur, 0.0

    @property
    def vivo(self):
        return self.t < self.dur

    def saltar(self):
        if self.t > 1.0:
            self.t = self.dur

    def actualizar(self, dt):
        self.t += dt
        return self.vivo

    def dibujar(self, s):
        t = self.t
        if t < 0.3:  # nieve de TV
            s.blit(estatica(int(t * 30)), (0, 0))
            R.texto_chicha(s, "SEÑAL INTERRUMPIDA", (C.ANCHO // 2, C.ALTO // 2), 22,
                           colores=[C.BLANCO], sombra=C.ROJO)
            return
        velo = pygame.Surface((C.ANCHO, C.ALTO), pygame.SRCALPHA)
        velo.fill((10, 4, 16, 225))
        s.blit(velo, (0, 0))
        col = self.info.get("color", C.ROJO)
        # rayos girando detrás del retrato
        cx, cy = 150, 190
        for k in range(12):
            a = t * 1.5 + k * math.pi / 6
            p1 = (cx + math.cos(a) * 300, cy + math.sin(a) * 300)
            p2 = (cx + math.cos(a + 0.18) * 300, cy + math.sin(a + 0.18) * 300)
            pygame.draw.polygon(s, col if k % 2 else C.GRIS_OSCURO, [(cx, cy), p1, p2])
        # franja roja que entra de golpe
        k = min(1, (t - 0.3) / 0.15)
        y = 34
        pygame.draw.rect(s, C.ROJO, (0, y, int(C.ANCHO * k), 40))
        pygame.draw.rect(s, C.AMARILLO, (0, y + 40, int(C.ANCHO * k), 4))
        if k >= 1:
            sacudida = int(math.sin(t * 50) * 3) if t < 0.6 else 0
            R.texto_chicha(s, "¡ÚLTIMO MINUTO!", (C.ANCHO // 2 + sacudida, y + 20), 30,
                           colores=[C.BLANCO, C.AMARILLO], sombra=C.NEGRO)
        # retrato del famoso
        if self.retrato is not None and t > 0.45:
            kk = min(1, (t - 0.45) / 0.2)
            x = int(-120 + (cx - self.retrato.get_width() // 2 + 120) * kk)
            rebote = int(abs(math.sin(t * 5)) * 4)
            s.blit(self.retrato, (x, cy - self.retrato.get_height() // 2 - rebote))
            R.texto(s, self.info.get("nombre", ""), (cx, cy + self.retrato.get_height() // 2 + 8), 10, col,
                    centro=True, borde=2)
        # titular que se escribe solo
        if t > 0.6:
            caja = pygame.Rect(270, 100, 350, 170)
            pygame.draw.rect(s, C.NEGRO, caja)
            pygame.draw.rect(s, col, caja, 2)
            n = int((t - 0.6) * 90)
            txt = self.info["titular"][:n]
            y2 = R.parrafo(s, txt, (284, 114), 322, 10, C.AMARILLO, 8)
            if n > len(self.info["titular"]):
                pygame.draw.line(s, col, (284, y2 + 4), (606, y2 + 4), 1)
                R.parrafo(s, "> " + self.info["efecto"], (284, y2 + 14), 322, 8,
                          C.VERDE if self.info["bueno"] else C.NARANJA, 6)
        R.texto(s, "URRACA TV · EN VIVO", (C.ANCHO - 90, C.ALTO - 14), 6, C.BLANCO)
        if t > 1.0:
            R.texto(s, "ENTER: seguir", (14, C.ALTO - 14), 6, (150, 145, 165))
        if int(t * 3) % 2:
            pygame.draw.circle(s, C.ROJO, (C.ANCHO - 162, C.ALTO - 11), 3)


# ------------------------------------------------------------------ fotos
class Polaroid:
    """La foto sacada de contexto: aparece grande en el centro y vuela a su casilla del HUD."""

    def __init__(self, imagen, titulo, verdad, destino):
        self.foto = imagen
        self.titulo, self.verdad = titulo, verdad
        self.destino = pygame.Vector2(destino)
        self.t = 0.0
        self.dur = 2.6

    def actualizar(self, dt):
        self.t += dt
        return self.t < self.dur

    @staticmethod
    def tarjeta(foto, titulo, verdad, ancho=170):
        alto = int(foto.get_height() * ancho / foto.get_width())
        s = pygame.Surface((ancho + 12, alto + 40), pygame.SRCALPHA)
        s.fill((250, 250, 245))
        pygame.draw.rect(s, C.NEGRO, s.get_rect(), 1)
        s.blit(pygame.transform.scale(foto, (ancho, alto)), (6, 6))
        R.texto(s, titulo, (s.get_width() // 2, alto + 16), 8, C.ROJO, centro=True, sombra=None)
        R.texto(s, verdad, (s.get_width() // 2, alto + 30), 6, (110, 110, 120), centro=True, sombra=None)
        return s

    def dibujar(self, s):
        if self.t < 0.12:  # flash blanco
            blanco = pygame.Surface((C.ANCHO, C.ALTO))
            blanco.fill((255, 255, 255))
            blanco.set_alpha(int(255 * (1 - self.t / 0.12)))
            s.blit(blanco, (0, 0))
            return
        tarjeta = self.tarjeta(self.foto, self.titulo, self.verdad)
        k = 0 if self.t < 1.9 else min(1, (self.t - 1.9) / 0.7)
        escala = 1 - 0.85 * k
        ang = -6 + 6 * math.sin(self.t * 2) * (1 - k)
        img = pygame.transform.rotozoom(tarjeta, ang, escala)
        centro = pygame.Vector2(C.ANCHO / 2, C.ALTO / 2).lerp(self.destino, k)
        s.blit(img, img.get_rect(center=(int(centro.x), int(centro.y))))
        if self.t < 1.9 and int(self.t * 4) % 2:
            R.texto_chicha(s, "¡AMPAY!", (C.ANCHO // 2 + 110, C.ALTO // 2 - 70), 20, sombra=C.ROJO)


# ------------------------------------------------------------------ clima y desastres
class Lluvia:
    def __init__(self):
        self.gotas = [[random.uniform(0, C.ANCHO), random.uniform(0, C.ALTO)] for _ in range(160)]
        self.charcos = []

    def reiniciar(self, limites):
        self.charcos = [[random.randint(limites.left + 20, limites.right - 20),
                         random.randint(limites.top + 10, limites.bottom - 10), 0.0, random.randint(10, 22)]
                        for _ in range(10)]

    def dibujar(self, s, dt, t):
        capa = pygame.Surface((C.ANCHO, C.ALTO), pygame.SRCALPHA)
        capa.fill((40, 60, 110, 50))
        s.blit(capa, (0, 0))
        for c in self.charcos:  # los charcos crecen poco a poco
            c[2] = min(1.0, c[2] + dt * 0.4)
            w = int(c[3] * c[2]) * 2
            if w > 2:
                pygame.draw.ellipse(s, (110, 150, 210), (c[0] - w // 2, c[1] - w // 6, w, max(2, w // 3)))
                pygame.draw.ellipse(s, (180, 210, 250), (c[0] - w // 4, c[1] - w // 10, w // 2, max(1, w // 6)), 1)
                if int(t * 4 + c[0]) % 5 == 0:
                    pygame.draw.circle(s, (210, 230, 255), (c[0] + int(math.sin(t * 7 + c[1]) * w / 3), c[1]), 2, 1)
        for g in self.gotas:
            g[0] -= 40 * dt
            g[1] += 260 * dt
            if g[1] > C.ALTO:
                g[0], g[1] = random.uniform(0, C.ANCHO + 60), C.HUD_ALTO
            pygame.draw.line(s, (170, 200, 255), (int(g[0]), int(g[1])), (int(g[0]) - 2, int(g[1]) + 6), 1)


class Grietas:
    def __init__(self, limites):
        self.lineas = []
        for _ in range(7):
            x = random.randint(limites.left + 20, limites.right - 20)
            y = random.randint(limites.top + 10, limites.bottom - 10)
            pts = [(x, y)]
            for _ in range(6):
                x += random.randint(-14, 14)
                y += random.randint(4, 12)
                pts.append((x, y))
            self.lineas.append(pts)

    def dibujar(self, s, avance):
        for pts in self.lineas:
            n = max(2, int(len(pts) * min(1, avance)))
            pygame.draw.lines(s, (30, 20, 20), False, pts[:n], 3)
            pygame.draw.lines(s, (90, 70, 60), False, pts[:n], 1)
