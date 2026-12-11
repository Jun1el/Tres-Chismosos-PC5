"""Los tres escenarios del juego: Gamarra, el set de Urraca TV y la Plaza de Armas.

Cada escenario dibuja un fondo estático una sola vez (para que sea rápido),
define sus obstáculos (rectángulos de colisión) y tiene una capa animada.
"""
import math
import random
import pygame

from . import config as C
from . import recursos as R
from . import sprites

Y0 = C.HUD_ALTO
Y1 = C.ALTO - C.TICKER_ALTO


def _franjas(surf, rect, colores, ancho=6):
    x, y, w, h = rect
    for i in range(0, w, ancho):
        pygame.draw.rect(surf, colores[(i // ancho) % len(colores)], (x + i, y, min(ancho, w - i), h))


class Escenario:
    def __init__(self, nivel_id):
        self.id = nivel_id
        self.fondo = pygame.Surface((C.ANCHO, C.ALTO))
        self.fondo.fill(C.NEGRO)
        self.obstaculos = []
        self.palomas = []
        self.parapentes = []
        self.banda = (0, 0)
        self.pileta = (0, 0)
        self.techo = Y0 + 50
        getattr(self, "_crear_" + nivel_id)()
        self.limites = pygame.Rect(6, self.techo, C.ANCHO - 12, Y1 - self.techo - 2)

    # ------------------------------------------------------------ utilidades
    def libre(self, rect):
        if not self.limites.contains(rect):
            return False
        return rect.collidelist(self.obstaculos) == -1

    def punto_libre(self, rnd, margen=8):
        for _ in range(300):
            x = rnd.randint(self.limites.left + margen, self.limites.right - margen)
            y = rnd.randint(self.limites.top + margen, self.limites.bottom - margen)
            if self.libre(pygame.Rect(x - 6, y - 4, 12, 8)):
                return pygame.Vector2(x, y)
        return pygame.Vector2(C.ANCHO / 2, (self.limites.top + self.limites.bottom) / 2)

    # ------------------------------------------------------------ GAMARRA
    def _crear_gamarra(self):
        f = self.fondo
        self.techo = Y0 + 48
        # piso de cemento con losetas
        f.fill((78, 74, 86), (0, Y0, C.ANCHO, Y1 - Y0))
        for x in range(0, C.ANCHO, 20):
            pygame.draw.line(f, (66, 62, 74), (x, Y0), (x, Y1))
        for y in range(Y0, Y1, 20):
            pygame.draw.line(f, (66, 62, 74), (0, y), (C.ANCHO, y))
        # fachadas de galerías
        letreros = [("GALERÍA LA MODA", C.FUCSIA), ("JEANS S/25", C.AMARILLO), ("POR MAYOR", C.VERDE),
                    ("TODO A S/10", C.NARANJA), ("POLOS 3x S/20", C.CELESTE)]
        x = 0
        for i, (txt, col) in enumerate(letreros):
            w = 128
            pygame.draw.rect(f, (50 + i * 12, 44, 70), (x, Y0, w, 48))
            for wx in range(x + 8, x + w - 10, 18):  # ventanas
                pygame.draw.rect(f, (30, 40, 70), (wx, Y0 + 4, 12, 10))
                pygame.draw.rect(f, (120, 150, 200), (wx + 1, Y0 + 5, 4, 3))
            pygame.draw.rect(f, C.NEGRO, (x + 4, Y0 + 18, w - 8, 14))
            pygame.draw.rect(f, col, (x + 4, Y0 + 18, w - 8, 14), 1)
            R.texto(f, txt, (x + w // 2, Y0 + 25), 6, col, centro=True)
            _franjas(f, (x, Y0 + 36, w, 8), [col, C.BLANCO], 8)  # toldo
            pygame.draw.rect(f, (40, 30, 40), (x + w // 2 - 10, Y0 + 44, 20, 4))
            x += w
        self.obstaculos.append(pygame.Rect(0, Y0, C.ANCHO, 48))
        # puestos con toldos de colores y ropa
        rnd = random.Random(7)
        for fila, y in enumerate((106, 178, 250)):
            for col, x in enumerate((60, 250, 440)):
                xx = x + (18 if fila == 1 else 0)
                w = 92
                toldo = [C.CHICHA[(fila * 3 + col) % 6], C.BLANCO]
                pygame.draw.rect(f, (20, 16, 26), (xx - 1, y - 1, w + 2, 30))
                pygame.draw.rect(f, (120, 80, 50), (xx, y + 10, w, 18))  # mesa
                for k in range(10):  # ropa doblada
                    c = rnd.choice(C.CHICHA + [(40, 60, 140), (230, 230, 230)])
                    pygame.draw.rect(f, c, (xx + 4 + k * 9, y + 14, 7, 4))
                    pygame.draw.rect(f, rnd.choice(C.CHICHA), (xx + 4 + k * 9, y + 20, 7, 4))
                _franjas(f, (xx, y, w, 10), toldo, 6)
                pygame.draw.line(f, (20, 16, 26), (xx, y + 10), (xx + w, y + 10))
                self.obstaculos.append(pygame.Rect(xx, y + 4, w, 24))
                if rnd.random() < 0.6:  # maniquí
                    mx = xx + w + 4
                    pygame.draw.circle(f, (220, 200, 180), (mx, y + 4), 3)
                    pygame.draw.rect(f, rnd.choice(C.CHICHA), (mx - 3, y + 7, 7, 9))
                    pygame.draw.line(f, (60, 60, 60), (mx, y + 16), (mx, y + 24))
        # combi estacionada
        cx, cy = 548, 300
        pygame.draw.rect(f, C.NEGRO, (cx - 1, cy - 1, 78, 32))
        pygame.draw.rect(f, (240, 240, 230), (cx, cy, 76, 22))
        pygame.draw.rect(f, C.ROJO, (cx, cy + 14, 76, 4))
        pygame.draw.rect(f, C.AMARILLO, (cx, cy + 18, 76, 4))
        for wx in range(cx + 4, cx + 70, 12):
            pygame.draw.rect(f, (60, 90, 140), (wx, cy + 3, 9, 8))
        R.texto(f, "SJL-GAMARRA", (cx + 38, cy - 6), 6, C.AMARILLO, centro=True)
        for wx in (cx + 12, cx + 62):
            pygame.draw.circle(f, C.NEGRO, (wx, cy + 24), 5)
            pygame.draw.circle(f, GRIS_RUEDA, (wx, cy + 24), 2)
        self.obstaculos.append(pygame.Rect(cx, cy, 76, 28))

    # ------------------------------------------------------------ SET URRACA TV
    def _crear_set(self):
        f = self.fondo
        self.techo = Y0 + 58
        f.fill((34, 18, 52), (0, Y0, C.ANCHO, Y1 - Y0))
        for i in range(-C.ALTO, C.ANCHO, 26):  # piso brillante con reflejos
            pygame.draw.line(f, (46, 26, 70), (i, Y1), (i + 120, Y0 + 58), 6)
        # pared LED
        pygame.draw.rect(f, (14, 10, 24), (0, Y0, C.ANCHO, 58))
        for x in range(0, C.ANCHO, 8):
            for y in range(Y0 + 2, Y0 + 56, 8):
                pygame.draw.rect(f, (30, 14, 50) if (x // 8 + y // 8) % 2 else (24, 10, 40), (x, y, 7, 7))
        pygame.draw.rect(f, C.FUCSIA, (150, Y0 + 4, 340, 50), 2)
        R.texto_chicha(f, "URRACA TV", (340, Y0 + 26), 26, sombra=C.MORADO)
        f.blit(sprites.urraca(2), (176, Y0 + 14))
        R.texto(f, "ESPECTÁCULOS SIN FILTRO", (320, Y0 + 46), 6, C.CELESTE, centro=True)
        self.obstaculos.append(pygame.Rect(0, Y0, C.ANCHO, 58))
        # mesa de panelistas (curva)
        mx, my, mw = 220, 98, 200
        pygame.draw.ellipse(f, C.NEGRO, (mx - 2, my - 2, mw + 4, 34))
        pygame.draw.ellipse(f, (200, 20, 110), (mx, my, mw, 30))
        pygame.draw.ellipse(f, (255, 80, 170), (mx + 8, my + 3, mw - 16, 12))
        R.texto(f, "U", (mx + mw // 2, my + 20), 8, C.AMARILLO, centro=True)
        self.obstaculos.append(pygame.Rect(mx + 6, my + 2, mw - 12, 26))
        for sx in (mx + 30, mx + 90, mx + 150):  # sillas
            pygame.draw.rect(f, (20, 20, 30), (sx, my - 10, 18, 10))
        # cámaras de TV
        for (x, y) in ((70, 170), (540, 170), (300, 236)):
            pygame.draw.line(f, (90, 90, 100), (x + 8, y + 14), (x + 2, y + 26), 2)
            pygame.draw.line(f, (90, 90, 100), (x + 8, y + 14), (x + 14, y + 26), 2)
            pygame.draw.rect(f, C.NEGRO, (x - 1, y - 1, 20, 14))
            pygame.draw.rect(f, (60, 60, 70), (x, y, 18, 12))
            pygame.draw.rect(f, (20, 20, 30), (x + 14, y + 3, 6, 6))
            pygame.draw.circle(f, C.ROJO, (x + 3, y + 3), 1)
            self.obstaculos.append(pygame.Rect(x, y, 18, 24))
        # graderías del público
        for k, y in enumerate((300, 316, 330)):
            pygame.draw.rect(f, (60, 30, 90) if k % 2 else (80, 40, 110), (0, y, C.ANCHO, 16))
            for sx in range(6, C.ANCHO, 16):
                pygame.draw.rect(f, (30, 14, 50), (sx, y + 3, 10, 6))
        self.obstaculos.append(pygame.Rect(0, 300, C.ANCHO, Y1 - 300))

    # ------------------------------------------------------------ PLAZA DE ARMAS
    def _crear_plaza(self):
        f = self.fondo
        self.techo = Y0 + 62
        f.fill((196, 178, 148), (0, Y0, C.ANCHO, Y1 - Y0))
        for y in range(Y0, Y1, 10):  # adoquines
            off = 5 if (y // 10) % 2 else 0
            for x in range(-10, C.ANCHO, 10):
                pygame.draw.rect(f, (182, 164, 134), (x + off, y, 10, 10), 1)
        # jardines en las cuatro esquinas
        for (x, y, w, h) in ((14, 100, 200, 90), (426, 100, 200, 90), (14, 250, 200, 76), (426, 250, 200, 76)):
            pygame.draw.rect(f, (40, 110, 50), (x, y, w, h))
            pygame.draw.rect(f, (30, 90, 40), (x, y, w, h), 2)
            for k in range(30):
                fx = x + (k * 37) % w
                fy = y + (k * 23) % h
                f.set_at((fx, fy), random.choice([C.FUCSIA, C.AMARILLO, C.BLANCO]))
        # Catedral (izquierda)
        pygame.draw.rect(f, (180, 150, 110), (0, Y0, 150, 62))
        for tx in (8, 112):
            pygame.draw.rect(f, (165, 135, 95), (tx, Y0, 30, 62))
            pygame.draw.rect(f, (60, 40, 30), (tx + 10, Y0 + 12, 10, 14))
            pygame.draw.polygon(f, (120, 140, 140), [(tx, Y0 + 8), (tx + 15, Y0), (tx + 30, Y0 + 8)])
        pygame.draw.rect(f, (70, 45, 30), (60, Y0 + 30, 30, 32))
        pygame.draw.circle(f, (70, 45, 30), (75, Y0 + 30), 15)
        R.texto(f, "CATEDRAL", (75, Y0 + 20), 6, C.NEGRO, centro=True, sombra=None)
        # Palacio de Gobierno
        pygame.draw.rect(f, (214, 196, 150), (150, Y0, 490, 62))
        pygame.draw.rect(f, (160, 140, 100), (150, Y0, 490, 6))
        for wx in range(164, 630, 26):
            pygame.draw.rect(f, (60, 50, 50), (wx, Y0 + 14, 12, 16))
            pygame.draw.rect(f, (40, 30, 30), (wx - 2, Y0 + 30, 16, 3))  # balcón
            pygame.draw.rect(f, (190, 170, 125), (wx + 15, Y0 + 8, 4, 54))  # columnas
        pygame.draw.rect(f, (30, 30, 34), (365, Y0 + 36, 50, 26))  # reja
        for rx in range(367, 414, 4):
            pygame.draw.line(f, (90, 90, 90), (rx, Y0 + 36), (rx, Y0 + 62))
        pygame.draw.rect(f, C.NEGRO, (300, Y0 + 40, 60, 10))
        R.texto(f, "PALACIO", (330, Y0 + 45), 6, C.AMARILLO, centro=True, sombra=None)
        self.obstaculos.append(pygame.Rect(0, Y0, C.ANCHO, 62))
        # pileta central
        px, py = 320, 210
        pygame.draw.circle(f, (120, 110, 100), (px, py), 32)
        pygame.draw.circle(f, (60, 130, 200), (px, py), 27)
        pygame.draw.circle(f, (150, 140, 120), (px, py), 8)
        pygame.draw.rect(f, (150, 140, 120), (px - 3, py - 22, 6, 18))
        self.obstaculos.append(pygame.Rect(px - 28, py - 26, 56, 52))
        self.pileta = (px, py)
        # bancas
        for (x, y) in ((240, 120), (380, 120), (240, 300), (380, 300)):
            pygame.draw.rect(f, (100, 60, 30), (x, y, 22, 6))
            pygame.draw.rect(f, (60, 40, 20), (x, y + 6, 22, 2))
            self.obstaculos.append(pygame.Rect(x, y, 22, 8))
        rnd = random.Random(11)
        for _ in range(14):
            self.palomas.append({"pos": pygame.Vector2(rnd.randint(30, 610), rnd.randint(110, 330)),
                                 "vel": pygame.Vector2(), "vuela": 0.0})

    # ------------------------------------------------------------ PARQUE DEL AMOR
    def _crear_parque(self):
        f = self.fondo
        self.techo = Y0 + 60
        # mar (arriba) y acantilado
        for y in range(Y0, Y0 + 46):
            k = (y - Y0) / 46
            f.fill((int(20 + 30 * k), int(70 + 60 * k), int(140 + 60 * k)), (0, y, C.ANCHO, 1))
        pygame.draw.rect(f, (150, 120, 90), (0, Y0 + 46, C.ANCHO, 8))
        pygame.draw.rect(f, (120, 95, 70), (0, Y0 + 52, C.ANCHO, 4))
        # baranda del malecón
        pygame.draw.line(f, (240, 240, 240), (0, Y0 + 44), (C.ANCHO, Y0 + 44), 2)
        for x in range(0, C.ANCHO, 12):
            pygame.draw.line(f, (240, 240, 240), (x, Y0 + 44), (x, Y0 + 52), 1)
        # césped
        f.fill((70, 150, 70), (0, Y0 + 56, C.ANCHO, Y1 - Y0 - 56))
        rnd = random.Random(21)
        for _ in range(900):
            f.set_at((rnd.randint(0, C.ANCHO - 1), rnd.randint(Y0 + 56, Y1 - 1)),
                     rnd.choice([(60, 135, 60), (85, 170, 80), (60, 140, 65)]))
        # sendero de piedra en curva
        for x in range(0, C.ANCHO, 2):
            y = int(250 + math.sin(x / 70) * 28)
            pygame.draw.rect(f, (210, 195, 160), (x, y, 2, 22))
        # bancas de mosaico de colores (el clásico "trencadís" del parque)
        tramos = [(30, 96, 150, 14), (460, 96, 150, 14), (60, 300, 120, 12), (470, 300, 120, 12)]
        frases = ["TE AMO", "AMOR ES AMOR", "FIEL", "PARA SIEMPRE"]
        for (x, y, w, h), fr in zip(tramos, frases):
            for tx in range(x, x + w, 5):
                for ty in range(y, y + h, 4):
                    pygame.draw.rect(f, rnd.choice(C.CHICHA + [(255, 255, 255)]), (tx, ty, 5, 4))
            pygame.draw.rect(f, C.NEGRO, (x, y, w, h), 1)
            pygame.draw.rect(f, (250, 250, 240), (x + w // 2 - 36, y + h // 2 - 4, 72, 9))
            R.texto(f, fr, (x + w // 2, y + h // 2 + 1), 6, C.ROJO, centro=True, sombra=None)
            self.obstaculos.append(pygame.Rect(x, y, w, h))
        # escultura: un corazón gigante sobre un pedestal
        cx, cy = 320, 150
        pygame.draw.rect(f, (130, 120, 115), (cx - 26, cy + 14, 52, 16))
        pygame.draw.circle(f, C.NEGRO, (cx - 11, cy - 6), 15)
        pygame.draw.circle(f, C.NEGRO, (cx + 11, cy - 6), 15)
        pygame.draw.polygon(f, C.NEGRO, [(cx - 26, cy - 2), (cx + 26, cy - 2), (cx, cy + 22)])
        pygame.draw.circle(f, C.ROJO, (cx - 11, cy - 6), 13)
        pygame.draw.circle(f, C.ROJO, (cx + 11, cy - 6), 13)
        pygame.draw.polygon(f, C.ROJO, [(cx - 23, cy - 1), (cx + 23, cy - 1), (cx, cy + 19)])
        pygame.draw.circle(f, (255, 140, 160), (cx - 15, cy - 11), 4)
        self.obstaculos.append(pygame.Rect(cx - 26, cy - 18, 52, 48))
        # faroles
        for x in (150, 490, 250, 390):
            y = 200 if x in (150, 490) else 320
            pygame.draw.rect(f, (40, 40, 50), (x, y - 26, 2, 26))
            pygame.draw.rect(f, (255, 230, 150), (x - 2, y - 30, 6, 5))
            self.obstaculos.append(pygame.Rect(x - 2, y - 4, 6, 4))
        # flores
        for _ in range(60):
            x, y = rnd.randint(0, C.ANCHO - 2), rnd.randint(Y0 + 60, Y1 - 4)
            pygame.draw.rect(f, rnd.choice([C.FUCSIA, C.AMARILLO, (255, 255, 255)]), (x, y, 2, 2))
        self.obstaculos.append(pygame.Rect(0, Y0, C.ANCHO, 60))
        self.parapentes = [[rnd.uniform(0, C.ANCHO), Y0 + 6 + i * 12, rnd.choice(C.CHICHA), rnd.uniform(14, 26)]
                           for i in range(3)]

    # ------------------------------------------------------------ LA BODA
    def _crear_boda(self):
        f = self.fondo
        self.techo = Y0 + 56
        # piso de mármol crema
        f.fill((238, 228, 214), (0, Y0, C.ANCHO, Y1 - Y0))
        for x in range(0, C.ANCHO, 24):
            for y in range(Y0, Y1, 24):
                if (x // 24 + y // 24) % 2:
                    pygame.draw.rect(f, (226, 214, 198), (x, y, 24, 24))
        # pared con cortinas y el altar
        pygame.draw.rect(f, (90, 30, 60), (0, Y0, C.ANCHO, 56))
        for x in range(0, C.ANCHO, 16):
            pygame.draw.rect(f, (120, 40, 80), (x, Y0, 8, 56))
        ax = C.ANCHO // 2
        pygame.draw.rect(f, (250, 250, 250), (ax - 70, Y0 + 30, 140, 26))
        for a in range(0, 181, 12):  # arco de flores
            rad = math.radians(a)
            x = ax + int(math.cos(rad) * 62)
            y = Y0 + 34 - int(math.sin(rad) * 30)
            pygame.draw.circle(f, C.FUCSIA if (a // 12) % 2 else (255, 255, 255), (x, y), 5)
            pygame.draw.circle(f, C.VERDE, (x + 3, y + 3), 2)
        pygame.draw.rect(f, C.NEGRO, (ax - 92, Y0 + 2, 184, 14))
        R.texto(f, "CRISTIAN & KARLA", (ax, Y0 + 9), 6, C.AMARILLO, centro=True, sombra=None)
        R.texto(f, "¡3RA BODA!", (ax, Y0 + 44), 6, C.FUCSIA, centro=True, sombra=None)
        self.obstaculos.append(pygame.Rect(0, Y0, C.ANCHO, 56))
        # alfombra roja del pasillo
        pygame.draw.rect(f, (190, 20, 60), (ax - 14, Y0 + 56, 28, Y1 - Y0 - 56))
        for y in range(Y0 + 60, Y1, 18):
            pygame.draw.circle(f, (255, 170, 200), (ax - 8, y), 1)
            pygame.draw.circle(f, (255, 255, 255), (ax + 7, y + 9), 1)
        # mesas redondas de invitados
        for (x, y) in ((90, 110), (190, 110), (450, 110), (550, 110), (90, 196), (190, 196), (450, 196), (550, 196)):
            pygame.draw.ellipse(f, C.NEGRO, (x - 21, y - 12, 42, 26))
            pygame.draw.ellipse(f, (255, 255, 255), (x - 20, y - 11, 40, 24))
            pygame.draw.ellipse(f, (235, 235, 240), (x - 20, y + 3, 40, 10))
            pygame.draw.circle(f, C.FUCSIA, (x, y - 2), 4)  # centro de mesa
            pygame.draw.circle(f, C.VERDE, (x - 3, y), 2)
            for k in range(6):  # sillas doradas
                a = k * math.pi / 3
                pygame.draw.rect(f, (220, 180, 80), (x + int(math.cos(a) * 26) - 2, y + int(math.sin(a) * 16) - 2, 4, 4))
            self.obstaculos.append(pygame.Rect(x - 18, y - 9, 36, 20))
        # torta de TRES pisos (tercera boda)
        tx, ty = 590, 262
        pygame.draw.rect(f, (120, 80, 50), (tx - 24, ty + 10, 48, 18))
        for k, (w, h) in enumerate(((36, 10), (26, 9), (16, 8))):
            yy = ty + 2 - k * 9
            pygame.draw.rect(f, C.NEGRO, (tx - w // 2 - 1, yy - 1, w + 2, h + 2))
            pygame.draw.rect(f, (255, 250, 245), (tx - w // 2, yy, w, h))
            pygame.draw.line(f, C.FUCSIA, (tx - w // 2, yy + 2), (tx + w // 2 - 1, yy + 2))
        pygame.draw.rect(f, C.AMARILLO, (tx - 1, ty - 24, 3, 5))
        self.obstaculos.append(pygame.Rect(tx - 24, ty - 20, 48, 48))
        # pista de baile
        for i in range(6):
            for j in range(4):
                col = C.CHICHA[(i + j) % 6] if (i + j) % 2 else (40, 30, 50)
                pygame.draw.rect(f, col, (30 + i * 16, 258 + j * 16, 16, 16))
        # escenario de la banda
        bx, by = 420, 290
        pygame.draw.rect(f, (40, 30, 50), (bx, by, 110, 40))
        pygame.draw.rect(f, C.MORADO, (bx, by, 110, 40), 2)
        R.texto(f, "LA BANDA", (bx + 55, by + 32), 6, C.AMARILLO, centro=True, sombra=None)
        pygame.draw.circle(f, (200, 60, 60), (bx + 20, by + 16), 8)   # bombo
        pygame.draw.circle(f, (230, 200, 60), (bx + 40, by + 10), 5)  # platillo
        pygame.draw.rect(f, (200, 150, 60), (bx + 70, by + 8, 4, 16))  # guitarra
        pygame.draw.ellipse(f, (200, 150, 60), (bx + 64, by + 18, 16, 10))
        self.obstaculos.append(pygame.Rect(bx, by, 110, 40))
        self.banda = (bx + 55, by)

    # ------------------------------------------------------------ capa animada
    def actualizar(self, dt, pos_jugador):
        for p in self.palomas:
            if p["vuela"] > 0:
                p["vuela"] -= dt
                p["pos"] += p["vel"] * dt
                if p["vuela"] <= 0:
                    p["pos"].update(random.randint(30, 610), random.randint(110, 330))
            elif p["pos"].distance_to(pos_jugador) < 22:
                p["vuela"] = 1.6
                p["vel"] = (p["pos"] - pos_jugador).normalize() * 90 + pygame.Vector2(0, -60) \
                    if p["pos"] != pos_jugador else pygame.Vector2(0, -90)

    def dibujar_overlay(self, s, t):
        if self.id == "set":
            # luces de estudio que barren el set
            capa = pygame.Surface((C.ANCHO, C.ALTO), pygame.SRCALPHA)
            for k, base in enumerate((120, 320, 520)):
                ang = math.sin(t * 0.8 + k * 2) * 80
                pts = [(base, Y0 + 58), (base + ang - 40, Y1), (base + ang + 40, Y1)]
                col = (*C.CHICHA[k * 2 % 6], 28)
                pygame.draw.polygon(capa, col, pts)
            s.blit(capa, (0, 0))
            if int(t * 2) % 2 == 0:
                pygame.draw.rect(s, C.ROJO, (560, Y0 + 6, 70, 14))
                R.texto(s, "AL AIRE", (595, Y0 + 13), 6, C.BLANCO, centro=True, sombra=None)
        elif self.id == "plaza":
            # bandera del Perú flameando en Palacio
            bx, by = 380, Y0 + 2
            pygame.draw.line(s, (60, 60, 60), (bx, by), (bx, by + 30), 1)
            for i in range(24):
                dy = int(math.sin(t * 6 + i * 0.4) * 2)
                col = C.ROJO if i < 8 or i >= 16 else C.BLANCO
                pygame.draw.line(s, col, (bx + 1 + i, by + 1 + dy), (bx + 1 + i, by + 13 + dy))
            # agua de la pileta
            px, py = self.pileta
            for k in range(6):
                a = t * 3 + k
                pygame.draw.circle(s, (180, 220, 255), (px + int(math.cos(a) * 14), py - 20 + int(abs(math.sin(a * 2)) * 14)), 1)
            for p in self.palomas:
                x, y = int(p["pos"].x), int(p["pos"].y)
                ala = 2 if p["vuela"] > 0 and int(t * 12) % 2 else 0
                pygame.draw.rect(s, (110, 110, 125), (x - 2, y - 1, 5, 3))
                pygame.draw.rect(s, (90, 90, 110), (x - 3, y - 2 - ala, 2, 2))
                pygame.draw.rect(s, (90, 90, 110), (x + 2, y - 2 - ala, 2, 2))
                s.set_at((x + 3, y - 1), (60, 160, 90))
        elif self.id == "gamarra":
            # letrero de neón que parpadea
            if int(t * 3) % 3:
                R.texto(s, "¡OFERTA!", (320, Y0 + 54), 6, C.VERDE, centro=True)
        elif self.id == "parque":
            # olas del Pacífico
            for k in range(5):
                y = Y0 + 8 + k * 8
                for x in range(-20, C.ANCHO, 40):
                    xx = x + int((t * (12 + k * 4)) % 40)
                    pygame.draw.line(s, (170, 210, 240), (xx, y), (xx + 10, y), 1)
            # espuma contra el acantilado
            for x in range(0, C.ANCHO, 10):
                if (x // 10 + int(t * 3)) % 3 == 0:
                    pygame.draw.circle(s, (240, 250, 255), (x, Y0 + 45), 2)
            # parapentes de Miraflores
            for p in self.parapentes:
                p[0] = (p[0] + p[3] * (1 / 60)) % (C.ANCHO + 40)
                x, y = int(p[0]) - 20, int(p[1] + math.sin(t + p[3]) * 3)
                pygame.draw.arc(s, p[2], (x - 10, y - 4, 20, 10), 0, math.pi, 3)
                pygame.draw.line(s, (60, 60, 60), (x - 9, y + 1), (x, y + 9))
                pygame.draw.line(s, (60, 60, 60), (x + 9, y + 1), (x, y + 9))
                pygame.draw.rect(s, C.ROJO, (x - 1, y + 9, 3, 3))
        elif self.id == "boda":
            # bola de disco: manchas de luz que giran sobre la pista
            for k in range(10):
                a = t * 1.5 + k * 0.63
                x = 78 + int(math.cos(a) * (20 + k * 3))
                y = 290 + int(math.sin(a * 1.3) * 22)
                pygame.draw.circle(s, C.CHICHA[k % 6], (x, y), 2)
            pygame.draw.line(s, (200, 200, 200), (78, Y0 + 56), (78, 236), 1)
            pygame.draw.circle(s, (210, 210, 230), (78, 240), 6)
            for k in range(4):
                if int(t * 6 + k) % 2:
                    pygame.draw.rect(s, (255, 255, 255), (74 + (k % 2) * 5, 236 + (k // 2) * 5, 2, 2))
            # notas musicales que salen de la banda
            bx, by = self.banda
            for k in range(3):
                fase = (t * 0.6 + k / 3) % 1
                x = bx - 30 + k * 30 + int(math.sin(fase * 6) * 6)
                y = by - int(fase * 40)
                col = C.CHICHA[(k * 2) % 6]
                pygame.draw.circle(s, col, (x, y), 2)
                pygame.draw.line(s, col, (x + 2, y), (x + 2, y - 7))


GRIS_RUEDA = (150, 150, 160)
