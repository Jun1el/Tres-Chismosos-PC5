"""Personajes del juego y su comportamiento (IA sencilla)."""
import math
import random
import pygame

from . import config as C
from . import recursos as R
from . import sprites

SOMBRA = (20, 16, 26)


class Entidad:
    radio_pies = (10, 6)

    def __init__(self, pos, anim, nombre=""):
        self.pos = pygame.Vector2(pos)
        self.anim = anim
        self.nombre = nombre
        self.mirando_izq = False
        self.moviendo = False
        self.t = random.random() * 3
        self.burbuja = None          # [texto, segundos restantes, color]
        self.congelado = 0.0          # halo solar, etc.
        self.altura = 0.0             # para saltos y entradas desde el cielo

    # --------------------------------------------------------------- físicas
    def rect_pies(self, pos=None):
        p = pos or self.pos
        w, h = self.radio_pies
        return pygame.Rect(int(p.x - w / 2), int(p.y - h / 2), w, h)

    def mover(self, delta, escenario):
        """Mueve con colisión separando ejes. Devuelve True si chocó."""
        choco = False
        if delta.x:
            nueva = pygame.Vector2(self.pos.x + delta.x, self.pos.y)
            if escenario.libre(self.rect_pies(nueva)):
                self.pos = nueva
            else:
                choco = True
        if delta.y:
            nueva = pygame.Vector2(self.pos.x, self.pos.y + delta.y)
            if escenario.libre(self.rect_pies(nueva)):
                self.pos = nueva
            else:
                choco = True
        if abs(delta.x) > 0.01:
            self.mirando_izq = delta.x < 0
        self.moviendo = delta.length_squared() > 0.0001
        return choco

    def decir(self, texto, seg=1.8, color=C.BLANCO):
        self.burbuja = [texto, seg, color]

    def actualizar_base(self, dt):
        self.t += dt
        if self.burbuja:
            self.burbuja[1] -= dt
            if self.burbuja[1] <= 0:
                self.burbuja = None
        if self.congelado > 0:
            self.congelado -= dt

    # --------------------------------------------------------------- dibujo
    def imagen(self):
        return self.anim.cuadro(self.t, self.moviendo, self.mirando_izq)

    def dibujar(self, s):
        img = self.imagen()
        x = int(self.pos.x - img.get_width() / 2)
        y = int(self.pos.y - img.get_height() + 2 - self.altura)
        ancho = 12 if self.altura < 20 else 8
        pygame.draw.ellipse(s, SOMBRA, (int(self.pos.x) - ancho // 2, int(self.pos.y) - 2, ancho, 4))
        s.blit(img, (x, y))
        return x, y, img

    def etiqueta(self, s, y, txt, color):
        R.texto(s, txt, (int(self.pos.x), y - 4), 6, color, centro=True, borde=1)

    def dibujar_burbuja(self, s):
        if not self.burbuja:
            return
        txt, _, color = self.burbuja
        f = R.fuente("pixel", 6)
        w, h = f.size(txt)
        x = int(self.pos.x - w / 2 - 3)
        y = int(self.pos.y - 36 - h - self.altura)
        x = max(2, min(C.ANCHO - w - 8, x))
        y = max(C.HUD_ALTO + 2, y)
        pygame.draw.rect(s, C.NEGRO, (x - 1, y - 1, w + 8, h + 6))
        pygame.draw.rect(s, (255, 255, 250), (x, y, w + 6, h + 4))
        pygame.draw.polygon(s, (255, 255, 250), [(self.pos.x - 3, y + h + 4), (self.pos.x + 3, y + h + 4),
                                                 (self.pos.x, y + h + 8)])
        R.texto(s, txt, (x + 3, y + 2), 6, color if color != C.BLANCO else C.NEGRO, sombra=None)


# =============================================================== REPORTERA
class Reportera(Entidad):
    def __init__(self, pos):
        super().__init__(pos, sprites.anim_reportera(), "Tú")
        self.vel = pygame.Vector2()
        self.enfriamiento = 0.0
        self.sin_celular = 0.0
        self.resbaloso = False
        self.grito = 0.0          # animación del megáfono
        self.empujon = pygame.Vector2()
        self.megafono = sprites.megafono(1)
        self.recorrido = 0.0

    def actualizar(self, dt, teclas, escenario):
        self.actualizar_base(dt)
        self.enfriamiento = max(0.0, self.enfriamiento - dt)
        self.sin_celular = max(0.0, self.sin_celular - dt)
        self.grito = max(0.0, self.grito - dt)
        d = pygame.Vector2(
            (teclas[pygame.K_d] or teclas[pygame.K_RIGHT]) - (teclas[pygame.K_a] or teclas[pygame.K_LEFT]),
            (teclas[pygame.K_s] or teclas[pygame.K_DOWN]) - (teclas[pygame.K_w] or teclas[pygame.K_UP]),
        )
        if d.length_squared():
            d = d.normalize()
        objetivo = d * C.VEL_REPORTERA
        if self.resbaloso:   # llovizna: el piso patina
            self.vel += (objetivo - self.vel) * min(1, dt * 1.6)
        else:
            self.vel = objetivo
        antes = pygame.Vector2(self.pos)
        choco = self.mover(self.vel * dt + self.empujon * dt, escenario)
        self.empujon *= max(0, 1 - dt * 6)
        if choco and self.resbaloso:
            self.vel *= -0.4
        self.recorrido += self.pos.distance_to(antes)
        self.moviendo = d.length_squared() > 0 or self.vel.length() > 10

    def puede_ampay(self):
        return self.enfriamiento <= 0 and self.sin_celular <= 0

    def dibujar(self, s):
        x, y, img = super().dibujar(s)
        if self.grito > 0:  # pose con megáfono
            m = self.megafono if not self.mirando_izq else pygame.transform.flip(self.megafono, True, False)
            mx = int(self.pos.x) + (6 if not self.mirando_izq else -6 - m.get_width())
            s.blit(m, (mx, y + 6))
        return x, y, img


# =============================================================== VECINO
class Vecino(Entidad):
    """Persona común. Necesita oír el chisme de 3 fuentes distintas para creerlo."""

    def __init__(self, pos, rnd, idx, prob_mujer=0.35):
        colores = sprites.colores_al_azar(rnd)
        self.mujer = rnd.random() < prob_mujer
        acc = ("pelo_largo",) if self.mujer else ()
        super().__init__(pos, sprites.Animacion(colores, acc, self.mujer), f"vecino{idx}")
        self.anim_creyente = sprites.Animacion({**colores, "C": C.NARANJA}, acc + ("orejas_tigre",), self.mujer,
                                               rayas=True)
        self.color_paraguas = rnd.choice(C.CHICHA)
        self.paraguas = None
        self.idx = idx
        self.fuentes = set()
        self.creyente = False
        self.objetivo = None
        self.espera = rnd.random() * 2
        self.rnd = rnd
        self.timer_contagio = rnd.random() * C.INTERVALO_CREYENTE
        self.atraccion = None   # punto que atrae (ej. Said llorando)
        self.vel_extra = 1.0
        self.panico = 0.0       # temblor
        self.destello = 0.0
        self.salto = 0.0        # animación al creérselo
        self.mostrar_medidor = True
        self.lloviendo = False
        self.saludado = 0.0     # misión de fotos: Cristian lo está saludando

    @property
    def creencia(self):
        return min(C.FUENTES_PARA_CREER, len(self.fuentes))

    def imagen(self):
        a = self.anim_creyente if self.creyente else self.anim
        return a.cuadro(self.t, self.moviendo, self.mirando_izq)

    def oir(self, fuente_id):
        """Devuelve True si ESTE chisme lo convirtió en creyente."""
        if fuente_id in self.fuentes or fuente_id == ("creyente", self.idx):
            return False
        self.fuentes.add(fuente_id)
        self.destello = 0.3
        n = len(self.fuentes)
        if n == 1:
            self.decir(self.rnd.choice(["¿En serio?", "¿Qué dices?", "Nooo...", "¿Cristian?"]), 1.4)
        elif n == 2:
            self.decir(self.rnd.choice(["Ya van dos...", "Mmm... sospechoso", "¿Otra vez?", "Dicen, dicen..."]), 1.4)
        if n >= C.FUENTES_PARA_CREER and not self.creyente:
            self.creyente = True
            self.salto = 0.5
            self.decir(self.rnd.choice(["¡¡YO SABÍA!!", "¡LO VI EN TIKTOK!", "¡FUENTE: CONFÍA!",
                                        "¡INFIEL!", "¡MI TÍA LO COMPARTIÓ!"]), 2.0, C.FUCSIA)
            return True
        return False

    def dudar(self):
        """Cristian/Karla/eventos le quitan una fuente. True si dejó de creer."""
        if not self.fuentes:
            return False
        self.fuentes.discard(self.rnd.choice(list(self.fuentes)))
        if self.creyente and len(self.fuentes) < C.FUENTES_PARA_CREER:
            self.creyente = False
            self.decir(self.rnd.choice(["Bueno... se ve fiel", "Ay, qué lindo", "Me equivoqué", "Qué músculos..."]),
                       1.6, C.CELESTE)
            return True
        return False

    def actualizar(self, dt, escenario):
        self.actualizar_base(dt)
        self.destello = max(0, self.destello - dt)
        self.saludado = max(0, self.saludado - dt)
        if self.salto > 0:
            self.salto -= dt
            self.altura = abs(math.sin(self.salto / 0.5 * math.pi)) * 8
        else:
            self.altura = 0
        if self.congelado > 0 or self.saludado > 0:
            self.moviendo = False
            return
        vel = C.VEL_VECINO * self.vel_extra
        if self.panico > 0:
            self.panico -= dt
            vel *= 3
        if self.atraccion is not None:
            self.objetivo = pygame.Vector2(self.atraccion) + pygame.Vector2(
                math.cos(self.idx) * 26, math.sin(self.idx) * 18)
            vel *= 1.8
        if self.objetivo is None:
            self.espera -= dt
            self.moviendo = False
            if self.espera <= 0:
                self.objetivo = escenario.punto_libre(self.rnd)
            return
        dif = self.objetivo - self.pos
        if dif.length() < 3:
            self.objetivo = None
            self.espera = 0.5 + self.rnd.random() * 2.5 if self.atraccion is None else 0.3
            self.moviendo = False
            return
        if self.mover(dif.normalize() * vel * dt, escenario):
            self.objetivo = None
            self.espera = 0.2

    def dibujar(self, s):
        x, y, img = super().dibujar(s)
        cx = int(self.pos.x)
        if self.lloviendo:  # abre su paraguas de colores
            if self.paraguas is None:
                self.paraguas = sprites.paraguas(self.color_paraguas)
            pygame.draw.line(s, SOMBRA, (cx + 1, y - 6), (cx + 1, y + 6))
            s.blit(self.paraguas, (cx - 7, y - 15))
        if self.congelado > 0 and not self.lloviendo:  # celular en alto: foto al cielo
            pygame.draw.rect(s, C.NEGRO, (cx + 4, y - 6, 4, 7))
            pygame.draw.rect(s, C.CELESTE, (cx + 5, y - 5, 2, 4))
        if self.mostrar_medidor:
            # medidor de creencia: 3 puntitos sobre la cabeza
            cy = y - 4
            for i in range(C.FUENTES_PARA_CREER):
                col = C.COLOR_CREENCIA[self.creencia] if i < self.creencia else (50, 48, 60)
                pygame.draw.rect(s, C.NEGRO, (cx - 7 + i * 5, cy - 1, 5, 5))
                pygame.draw.rect(s, col, (cx - 6 + i * 5, cy, 3, 3))
        if self.destello > 0:
            pygame.draw.circle(s, C.AMARILLO, (cx, y + 8), int(14 * (1 - self.destello / 0.3)) + 4, 1)
        if self.salto > 0.25:  # destello blanco al transformarse
            pygame.draw.circle(s, C.BLANCO, (cx, y + 10), int((0.5 - self.salto) * 60) + 2, 2)


# =============================================================== CHISMOSO
class Chismoso(Entidad):
    CORTO = {"Tía Chela": "Tía Chela", "Brayan el Influencer": "Brayan",
             "Panelista Pelusa": "Pelusa", "Doña Pocha del Face": "Doña Pocha"}
    FRASES = {
        "Tía Chela": ["¡Ay, no sabes!", "Me contó mi comadre...", "¡Te juro por mi madre!"],
        "Brayan el Influencer": ["¡Link en mi bio!", "Like si es infiel", "Esto es exclusivo, causa"],
        "Panelista Pelusa": ["¡AMPAY, señores!", "Yo nunca me equivoco", "¡Qué escándalo!"],
        "Doña Pocha del Face": ["Lo compartí 47 veces", "Lo leí en un grupo", "¡Compartan!"],
    }

    def __init__(self, pos, nombre, idx):
        super().__init__(pos, sprites.anim_chismoso(nombre), nombre)
        self.idx = idx
        self.activo = False
        self.timer = 0.0
        self.casa = pygame.Vector2(pos)
        self.objetivo = None
        self.corto = self.CORTO[nombre]
        self.frases = self.FRASES[nombre]

    def actualizar(self, dt, escenario, reportera, rnd):
        self.actualizar_base(dt)
        if self.salto_union():
            self.altura = abs(math.sin(self.t * 12)) * 5
        else:
            self.altura = 0
        if self.congelado > 0:
            self.moviendo = False
            return
        if self.activo:
            # sigue a la reportera en formación, como su séquito
            ang = self.idx * 2.1 + self.t * 0.4
            destino = reportera.pos + pygame.Vector2(math.cos(ang) * 22, math.sin(ang) * 14)
            dif = destino - self.pos
            if dif.length() > 4:
                v = C.VEL_CHISMOSO * (1.6 if dif.length() > 60 else 1.0)
                paso = dif.normalize() * min(v * dt, dif.length())
                if self.mover(paso, escenario) and dif.length() > 90:
                    self.pos = pygame.Vector2(reportera.pos)  # truco clásico de "acompañante"
            else:
                self.moviendo = False
            if rnd.random() < 0.004:
                self.decir(rnd.choice(self.frases), 1.6, C.MORADO)
        else:
            if self.objetivo is None or (self.objetivo - self.pos).length() < 3:
                self.objetivo = self.casa + pygame.Vector2(rnd.randint(-30, 30), rnd.randint(-20, 20))
            dif = self.objetivo - self.pos
            if dif.length() > 0.5 and self.mover(dif.normalize() * 18 * dt, escenario):
                self.objetivo = None

    def salto_union(self):
        return self.activo and self.t - getattr(self, "t_union", -9) < 0.6

    def dibujar(self, s, t=0.0):
        x, y, img = super().dibujar(s)
        cx = int(self.pos.x)
        if self.activo:
            pygame.draw.circle(s, C.MORADO, (cx, y - 4), 4)
            R.texto(s, "!", (cx, y - 4), 6, C.AMARILLO, centro=True, sombra=None)
        else:
            # aro pulsante para que se note que hay que ir a tocarlo
            r = 12 + int(abs(math.sin(t * 4)) * 4)
            pygame.draw.circle(s, C.VERDE, (cx, int(self.pos.y) - 2), r, 1)
            col = C.AMARILLO if int(self.t * 4) % 2 else C.FUCSIA
            R.texto(s, self.corto, (cx, y - 6), 6, col, centro=True, borde=1)
            pygame.draw.polygon(s, C.VERDE, [(cx - 4, y - 22), (cx + 4, y - 22), (cx, y - 16)])


# =============================================================== CRISTIAN
class Cristian(Entidad):
    """Ahora es fiel... y musculoso. Su aura de lealtad hace dudar a los vecinos."""

    radio_pies = (12, 6)
    FRASES = ["¡Te prometo lealtad!", "Yo ya cambié, causa", "Karla es mi vida", "Solo tengo ojos pa' ella",
              "¡Por siempre y para siempre!", "Tercera boda, ¡la vencida!", "Ya no soy ese Cristian",
              "Pecho y espalda por Karla"]
    SALUDOS = ["¡Buenas, vecina!", "¿Le ayudo con su bolsa?", "Son las 4:20, señora", "¿Me toma una foto?",
               "Qué bonito el mar, ¿no?", "Karla me espera"]

    def __init__(self, pos, modo="contagio"):
        super().__init__(pos, sprites.anim_cristian(), "Cristian")
        self.modo = modo                 # "contagio" o "paseo" (misión de fotos)
        self.aturdido = 0.0
        self.aura_apagada = 0.0
        self.objetivo = None
        self.timer_frase = 2.0
        self.vel_mult = 1.0
        self.flex = 0.0
        self.timer_flex = random.uniform(*C.FLEX_CADA)
        self.saludando = 0.0
        self.saludado = None             # vecino al que saluda
        self.objetivo_vecino = None
        self.punto_interes = None        # ej. el live de Curwen
        self.saludado_antes = None
        self.t_busqueda = 0.0
        self.inactivo = False            # en el tutorial aparece más tarde

    @property
    def activo(self):
        return self.aturdido <= 0 and self.congelado <= 0 and not self.inactivo

    @property
    def radio_aura(self):
        return C.RADIO_LEALTAD * (C.FLEX_RADIO_EXTRA if self.flex > 0 else 1.0)

    def imagen(self):
        if self.flex > 0:
            return self.anim.flex_izq if self.mirando_izq else self.anim.flex_der
        return super().imagen()

    def actualizar(self, dt, escenario, vecinos, rnd):
        self.actualizar_base(dt)
        self.aturdido = max(0, self.aturdido - dt)
        self.aura_apagada = max(0, self.aura_apagada - dt)
        if not self.activo:
            self.moviendo = False
            self.flex = 0
            return None
        evento = None
        # --- sacar músculo de vez en cuando
        if self.flex > 0:
            self.flex -= dt
            self.moviendo = False
            return None
        self.timer_flex -= dt
        if self.timer_flex <= 0 and self.saludando <= 0:
            self.timer_flex = rnd.uniform(*C.FLEX_CADA)
            self.flex = C.FLEX_DURA
            self.decir(rnd.choice(["¡FIEL Y FUERTE!", "¡Músculo de esposo!", "¡Esto es por Karla!"]), 1.4, C.FUCSIA)
            return "flex"
        self.timer_frase -= dt
        if self.timer_frase <= 0:
            self.timer_frase = 4 + rnd.random() * 3
            self.decir(rnd.choice(self.FRASES), 2.2, C.FUCSIA)
        # --- distraído por algún evento
        if self.punto_interes is not None:
            dif = self.punto_interes - self.pos
            if dif.length() > 30:
                self.mover(dif.normalize() * C.VEL_CRISTIAN * 1.2 * dt, escenario)
            else:
                self.moviendo = False
            return None
        if self.modo == "paseo":
            return self._paseo(dt, escenario, vecinos, rnd) or evento
        # --- modo contagio: busca al creyente más cercano para "convencerlo"
        if self.objetivo is None or (self.objetivo - self.pos).length() < 4 or rnd.random() < 0.01:
            creyentes = [v for v in vecinos if v.creyente]
            candidatos = creyentes or [v for v in vecinos if v.fuentes]
            if candidatos and rnd.random() < 0.85:
                self.objetivo = pygame.Vector2(min(candidatos, key=lambda v: v.pos.distance_to(self.pos)).pos)
            else:
                self.objetivo = escenario.punto_libre(rnd)
        dif = self.objetivo - self.pos
        if dif.length() > 0.5 and self.mover(dif.normalize() * C.VEL_CRISTIAN * self.vel_mult * dt, escenario):
            self.objetivo = escenario.punto_libre(rnd)
        return None

    def _paseo(self, dt, escenario, vecinos, rnd):
        """Misión de fotos: pasea y saluda a la gente (con amabilidad, nada más)."""
        if self.saludando > 0:
            self.saludando -= dt
            self.moviendo = False
            if self.saludando <= 0:
                self.saludado = None
                self.objetivo_vecino = None
            return None
        self.t_busqueda += dt
        if self.objetivo_vecino is None or self.t_busqueda > 7:
            # elige a alguien cercano (casi siempre una señora) para saludar
            grupo = [v for v in vecinos if v.mujer and v is not self.saludado_antes] if rnd.random() < 0.8 else vecinos
            grupo = sorted(grupo or vecinos, key=lambda v: v.pos.distance_to(self.pos))[:3]
            self.objetivo_vecino = rnd.choice(grupo)
            self.t_busqueda = 0
        v = self.objetivo_vecino
        dif = v.pos - self.pos
        if dif.length() < 16:
            self.saludando = C.FOTO_MOMENTO
            self.saludado = v
            self.saludado_antes = v
            v.saludado = C.FOTO_MOMENTO
            self.mirando_izq = dif.x < 0
            self.decir(rnd.choice(self.SALUDOS), C.FOTO_MOMENTO, C.FUCSIA)
            return "saludo"
        if self.mover(dif.normalize() * C.VEL_CRISTIAN * 1.15 * self.vel_mult * dt, escenario):
            self.objetivo_vecino = None
        return None

    def dibujar(self, s, t):
        if self.activo and self.aura_apagada <= 0 and self.modo == "contagio":
            r = int(self.radio_aura) + int(math.sin(t * 4) * 2)
            capa = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            alfa = 70 if self.flex > 0 else 40
            pygame.draw.circle(capa, (255, 120, 200, alfa), (r + 1, r + 1), r)
            pygame.draw.circle(capa, (255, 120, 200, 160), (r + 1, r + 1), r, 1)
            s.blit(capa, (int(self.pos.x) - r - 1, int(self.pos.y) - r - 1 - 6))
            for k in range(3):  # corazoncitos orbitando
                a = t * 2 + k * 2.09
                hx = int(self.pos.x + math.cos(a) * (r - 6))
                hy = int(self.pos.y - 6 + math.sin(a) * (r - 10))
                dibujar_corazon(s, hx, hy, C.FUCSIA)
        x, y, img = super().dibujar(s)
        self.etiqueta(s, y, "CRISTIAN", C.BLANCO)
        if self.flex > 0:  # brillitos de músculo
            for k in range(4):
                a = t * 8 + k * 1.57
                px = int(self.pos.x + math.cos(a) * 13)
                py = int(y + 8 + math.sin(a) * 8)
                pygame.draw.line(s, C.AMARILLO, (px - 2, py), (px + 2, py))
                pygame.draw.line(s, C.AMARILLO, (px, py - 2), (px, py + 2))
        if self.aturdido > 0:  # posando para la foto: estrellitas
            for k in range(3):
                a = t * 6 + k * 2.09
                pygame.draw.circle(s, C.AMARILLO, (int(self.pos.x + math.cos(a) * 9), y + 2 + int(math.sin(a) * 3)), 1)


def dibujar_corazon(s, x, y, col):
    pygame.draw.rect(s, col, (x - 2, y - 1, 2, 2))
    pygame.draw.rect(s, col, (x + 1, y - 1, 2, 2))
    pygame.draw.rect(s, col, (x - 1, y, 3, 2))
    s.set_at((x, y + 2), col)


# =============================================================== KARLA
class Karla(Entidad):
    FRASES = ["¡ES MI ESPOSO!", "¡Fuera chismosos!", "A mí no me ampayas", "¡Respeten mi boda!"]

    def __init__(self, pos):
        super().__init__(pos, sprites.anim_karla(), "Karla")
        self.timer = C.INTERVALO_KARLA
        self.onda = 0.0

    def actualizar(self, dt, escenario, cristian, rnd):
        """Devuelve True cuando lanza su onda expansiva."""
        self.actualizar_base(dt)
        self.onda = max(0, self.onda - dt)
        if self.congelado > 0:
            self.moviendo = False
            return False
        destino = cristian.pos + pygame.Vector2(-16 if not cristian.mirando_izq else 16, 4)
        dif = destino - self.pos
        if dif.length() > 6:
            if self.mover(dif.normalize() * C.VEL_CRISTIAN * 1.3 * dt, escenario) and dif.length() > 60:
                self.pos = pygame.Vector2(cristian.pos)
        else:
            self.moviendo = False
        self.timer -= dt
        if self.timer <= 0:
            self.timer = C.INTERVALO_KARLA + rnd.random() * 2
            self.onda = 0.5
            self.decir(rnd.choice(self.FRASES), 1.8, C.ROJO)
            return True
        return False

    def dibujar(self, s, t):
        if self.onda > 0:
            r = int(C.RADIO_KARLA * (1 - self.onda / 0.5))
            pygame.draw.circle(s, C.FUCSIA, (int(self.pos.x), int(self.pos.y) - 6), max(2, r), 3)
            pygame.draw.circle(s, C.BLANCO, (int(self.pos.x), int(self.pos.y) - 6), max(1, r - 4), 1)
        x, y, img = super().dibujar(s)
        self.etiqueta(s, y, "KARLA", C.FUCSIA)
        if self.timer < 1.2 and int(t * 8) % 2:  # aviso: ¡va a gritar!
            R.texto(s, "!!", (int(self.pos.x) + 9, y + 2), 6, C.ROJO, centro=True, borde=1)


# =============================================================== RATA THERIAN
class Rata(Entidad):
    def __init__(self, pos, duracion=11.0):
        super().__init__(pos, sprites.anim_rata(), "Therian rata")
        self.vida = duracion
        self.huyendo = 0.0

    def actualizar(self, dt, escenario, reportera):
        """Devuelve True si le robó el celular a la reportera."""
        self.actualizar_base(dt)
        self.vida -= dt
        if self.congelado > 0:
            return False
        if self.huyendo > 0:
            self.huyendo -= dt
            d = self.pos - reportera.pos
            if d.length_squared():
                self.mover(d.normalize() * 90 * dt, escenario)
            return False
        d = reportera.pos - self.pos
        if d.length() < 9 and reportera.sin_celular <= 0:
            self.huyendo = 2.5
            self.decir("¡Ñiii! ¡Tu celu!", 1.5, C.ROJO)
            return True
        if d.length_squared():
            self.mover(d.normalize() * 62 * dt, escenario)
        return False

    def dibujar(self, s, t):
        x, y, img = super().dibujar(s)
        self.etiqueta(s, y, "THERIAN RATA", (200, 200, 210))
        if self.huyendo > 0:  # se lleva tu celular en alto
            pygame.draw.rect(s, C.NEGRO, (int(self.pos.x) - 2, y - 8, 4, 7))
            pygame.draw.rect(s, C.CELESTE, (int(self.pos.x) - 1, y - 7, 2, 4))


# =============================================================== BOTARGA POLICIAL
class Botarga(Entidad):
    def __init__(self, pos, duracion=12.0):
        super().__init__(pos, sprites.anim_botarga(), "Botarga")
        self.vida = duracion
        self.altura = 220
        self.caida = 0.0

    def actualizar(self, dt, escenario, cristian):
        """Devuelve 'aterrizo', 'atrapo' o None."""
        self.actualizar_base(dt)
        self.vida -= dt
        if self.altura > 0:  # baja del cielo
            self.caida += dt
            self.altura = max(0, 220 - self.caida * 400)
            return "aterrizo" if self.altura == 0 else None
        d = cristian.pos - self.pos
        if d.length() < 11 and cristian.aturdido <= 0:
            self.decir("¡Detenido por fiel!", 1.8, C.CELESTE)
            return "atrapo"
        if d.length_squared():
            paso = d.normalize() * 60 * dt
            if self.mover(paso, escenario):
                self.pos += paso  # la botarga atraviesa todo, es la ley
        return None

    def dibujar(self, s, t):
        x, y, img = super().dibujar(s)
        self.etiqueta(s, y, "POLI-BOTARGA", C.CELESTE)
        if self.altura > 0:  # paracaídas
            pygame.draw.arc(s, C.CELESTE, (int(self.pos.x) - 14, y - 22, 28, 20), 0, math.pi, 3)
            pygame.draw.line(s, (60, 60, 60), (int(self.pos.x) - 13, y - 12), (int(self.pos.x), y + 4))
            pygame.draw.line(s, (60, 60, 60), (int(self.pos.x) + 13, y - 12), (int(self.pos.x), y + 4))


# =============================================================== FAMOSOS (eventos)
class Famoso(Entidad):
    """Un famoso de las noticias que entra al mapa con su propia animación.

    entrada: "cae" (aterriza del cielo con polvo) o "camina" (entra desde un borde).
    """

    def __init__(self, clave, nombre, pos, duracion, frases, color, entrada="cae", destino=None):
        super().__init__(pos, sprites.anim_famoso(clave), nombre)
        self.clave = clave
        self.vida = duracion
        self.frases = frases
        self.color = color
        self.entrada = entrada
        self.destino = pygame.Vector2(destino) if destino is not None else None
        self.altura = 240 if entrada == "cae" else 0
        self.aterrizo = entrada != "cae"
        self.timer_frase = 0.8
        self.seguidores = []
        self.saliendo = 0.0
        self.cartel = None

    def actualizar(self, dt, escenario, rnd):
        """Devuelve 'aterrizo' en el cuadro en que toca el suelo."""
        self.actualizar_base(dt)
        self.vida -= dt
        evento = None
        if not self.aterrizo:
            self.altura = max(0, self.altura - dt * 480)
            if self.altura == 0:
                self.aterrizo = True
                evento = "aterrizo"
        self.timer_frase -= dt
        if self.timer_frase <= 0 and self.aterrizo:
            self.timer_frase = 2.4
            self.decir(rnd.choice(self.frases), 2.0, self.color)
        if self.destino is not None and self.aterrizo:
            dif = self.destino - self.pos
            if dif.length() > 2:
                if self.mover(dif.normalize() * 30 * dt, escenario):
                    self.pos += dif.normalize() * 30 * dt  # los famosos pasan igual
            else:
                self.moviendo = False
        else:
            self.moviendo = False
        lider = self
        for f in self.seguidores:  # su familia / su séquito lo sigue en fila
            f.t += dt
            dif = lider.pos - f.pos
            if dif.length() > 13:
                f.pos += dif.normalize() * min(40 * dt, dif.length() - 13)
                f.moviendo = True
                f.mirando_izq = dif.x < 0
            else:
                f.moviendo = False
            lider = f
        return evento

    def dibujar(self, s, t):
        if self.clave == "said":  # charco de lágrimas que crece
            r = int(min(34, (12 - self.vida) * 5 + 6))
            pygame.draw.ellipse(s, (110, 170, 230), (int(self.pos.x) - r, int(self.pos.y) - r // 3, r * 2, r * 2 // 3))
        for f in self.seguidores:
            if isinstance(f, Famoso):
                f.dibujar(s, t)
            else:
                Entidad.dibujar(f, s)
        x, y, img = super().dibujar(s)
        self.etiqueta(s, y, self.nombre.upper(), self.color)
        if self.cartel is not None:
            s.blit(self.cartel, (int(self.pos.x) - self.cartel.get_width() // 2, y - 30))
        if self.clave == "said":
            for k in range(2):
                fase = (t * 2 + k * 0.5) % 1
                pygame.draw.circle(s, C.CELESTE, (int(self.pos.x + (-6 if k else 6) * fase), int(y + 8 + fase * 6)), 1)
        if self.clave == "suemi":  # aro de luz de streamer
            pygame.draw.circle(s, (255, 255, 230), (int(self.pos.x) + 10, y + 4), 5, 2)
        if self.entrada == "cae" and 0 < self.altura < 200:
            pygame.draw.line(s, (255, 255, 255), (int(self.pos.x), y - 10), (int(self.pos.x), y - 30), 1)

    def dibujar_burbuja(self, s):
        super().dibujar_burbuja(s)
        for f in self.seguidores:
            if isinstance(f, Entidad) and f.burbuja:
                Entidad.dibujar_burbuja(f, s)
