"""Lógica de las misiones.

Regla central (el proverbio "tres personas hacen un tigre"):
    un vecino solo se cree el chisme cuando lo oye de 3 FUENTES DISTINTAS.
    Repetir lo mismo con la misma fuente no sirve: hay que juntar voces.

Tipos de misión:
    NivelContagio  -> que un porcentaje del mapa se lo crea
    NivelFotos     -> conseguir fotos "comprometedoras" (sacadas de contexto) de Cristian
    NivelTutorial  -> ensayo guiado paso a paso
"""
import math
import random
import pygame

from . import config as C
from . import recursos as R
from . import sprites
from .efectos import (CutIn, Grietas, Lluvia, NoticiaFlash, Onda, OndaChisme, Polaroid, Simbolo, TextoFlotante,
                      confeti, fuego_artificial)
from .entidades import Botarga, Chismoso, Cristian, Entidad, Famoso, Karla, Rata, Reportera, Vecino
from .escenarios import Escenario
from .eventos import EVENTOS, GestorEventos

GRIS_HUD = (110, 105, 120)
_SCAN = []


def scanlines():
    """Líneas de TV antigua, semitransparentes (se dibujan una sola vez)."""
    if not _SCAN:
        capa = pygame.Surface((C.ANCHO, C.ALTO), pygame.SRCALPHA)
        for y in range(C.HUD_ALTO, C.ALTO, 3):
            pygame.draw.line(capa, (0, 0, 0, 70), (0, y), (C.ANCHO, y))
        _SCAN.append(capa)
    return _SCAN[0]


def crear_nivel(indice, semilla=None, titular=None):
    tipo = C.NIVELES[indice]["tipo"]
    clase = {"contagio": NivelContagio, "fotos": NivelFotos, "tutorial": NivelTutorial}[tipo]
    return clase(indice, semilla, titular)


def dibujar_tecla(s, txt, centro, color=C.BLANCO, fondo=(60, 56, 76)):
    """Dibuja una tecla de teclado (para que se vea QUÉ presionar)."""
    f = R.fuente("pixel", 6)
    w = max(12, f.size(txt)[0] + 8)
    r = pygame.Rect(0, 0, w, 12)
    r.center = centro
    pygame.draw.rect(s, C.NEGRO, r.inflate(2, 4).move(0, 1))
    pygame.draw.rect(s, (30, 28, 40), r.move(0, 2))
    pygame.draw.rect(s, fondo, r)
    pygame.draw.rect(s, color, r, 1)
    R.texto(s, txt, (r.centerx, r.centery + 1), 6, color, centro=True, sombra=None)
    return r


class Nivel:
    tipo = "contagio"

    def __init__(self, indice, semilla=None, titular=None):
        self.indice = indice
        self.cfg = C.NIVELES[indice]
        self.rnd = random.Random(semilla)
        self.esc = Escenario(self.cfg["mapa"])
        lim = self.esc.limites
        self.reportera = Reportera((C.ANCHO // 2 - 40, lim.bottom - 14))
        if not self.esc.libre(self.reportera.rect_pies()):
            self.reportera.pos = self.esc.punto_libre(self.rnd)
        prob_mujer = 0.6 if self.tipo == "fotos" else 0.35
        self.vecinos = [Vecino(self.esc.punto_libre(self.rnd), self.rnd, i, prob_mujer)
                        for i in range(self.cfg["vecinos"])]
        self.chismosos = []
        nombres = self.cfg["chismosos"]
        for i, nombre in enumerate(nombres):
            # repartidos por el mapa para que haya que ir a buscarlos
            zona = pygame.Rect(lim.left + i * lim.width // len(nombres), lim.top, lim.width // len(nombres), lim.height)
            pos = None
            for _ in range(100):
                p = pygame.Vector2(self.rnd.randint(zona.left + 20, zona.right - 20),
                                   self.rnd.randint(zona.top + 10, zona.bottom - 10))
                if self.esc.libre(pygame.Rect(p.x - 6, p.y - 4, 12, 8)) and p.distance_to(self.reportera.pos) > 50:
                    pos = p
                    break
            self.chismosos.append(Chismoso(pos or self.esc.punto_libre(self.rnd), nombre, i))
        self.cristian = Cristian(pygame.Vector2(C.ANCHO // 2, lim.top + 24), "paseo" if self.tipo == "fotos" else "contagio")
        if not self.esc.libre(self.cristian.rect_pies()):
            self.cristian.pos = self.esc.punto_libre(self.rnd)
        self.karla = Karla(self.cristian.pos + pygame.Vector2(-16, 4)) if self.cfg["karla"] else None
        self.ratas, self.botargas, self.famosos = [], [], []

        self.eventos = GestorEventos(self.cfg, C.PRIMER_EVENTO, C.INTERVALO_EVENTOS, titular)
        self.flash = None
        self.tiempo = float(self.cfg["duracion"])
        self.t = 0.0
        self.timer_aura = 0.0
        self.timer_koky = 0.0
        self.timer_fuegos = 0.0
        self.multiplicador = 1.0
        self.temblor = 0.0
        self.grietas = None
        self.efectos, self.particulas, self.textos = [], [], []
        self.cutin = None
        self.cooldown_cutin = 0.0
        self.lluvia = Lluvia()
        self.gris = False
        self.stats = {"reclutados": 0, "ampays": 0, "convertidos": 0, "cristian_aturdido": 0, "fotos": 0,
                      "chismeados": 0}
        self.mundo = pygame.Surface((C.ANCHO, C.ALTO))
        self.terminado = None
        self.retratos = {}
        self.retratos_famosos = {}

    # ================================================================ entrada
    def tecla(self, key):
        if self.flash:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                self.flash.saltar()
            return
        if key in (pygame.K_e, pygame.K_j):
            c = self.chismoso_cercano(30)
            if c:
                self.reclutar(c)
        elif key in (pygame.K_SPACE, pygame.K_k, pygame.K_RETURN):
            self.accion()

    def clic(self):
        if self.flash:
            self.flash.saltar()
        else:
            self.accion()

    def accion(self):
        self.ampay()

    def chismoso_cercano(self, radio):
        libres = [c for c in self.chismosos if not c.activo]
        if not libres:
            return None
        c = min(libres, key=lambda c: c.pos.distance_to(self.reportera.pos))
        return c if c.pos.distance_to(self.reportera.pos) < radio else None

    def reclutar(self, c):
        c.activo = True
        c.t_union = c.t
        self.stats["reclutados"] += 1
        c.decir(c.frases[0], 1.8, C.MORADO)
        self.textos.append(TextoFlotante(c.pos - (0, 30), f"¡{c.corto.upper()} SE UNE!", C.VERDE, 1.2, 8))
        confeti(self.particulas, c.pos - (0, 10), 16)
        self.efectos.append(Onda(c.pos, 30, C.VERDE, 0.35, 2))
        R.sonar("chisme")

    def ampay(self):
        rep = self.reportera
        if rep.sin_celular > 0:
            self.textos.append(TextoFlotante(rep.pos - (0, 30), "¡SIN CELULAR!", C.ROJO, 0.8, 6))
            return
        if not rep.puede_ampay():
            return
        rep.enfriamiento = C.ENFRIAMIENTO_AMPAY
        rep.grito = 0.35
        self.stats["ampays"] += 1
        radio = C.RADIO_AMPAY * (1.3 if self.multiplicador > 1 else 1)
        self.efectos.append(OndaChisme(rep.pos, radio, C.AMARILLO))
        R.sonar("ampay")
        rep.decir(self.rnd.choice(["¡AMPAY!", "¡EXCLUSIVA!", "¡Cristian es infiel!", "¡Lo dijo Urraca TV!"]),
                  1.0, C.ROJO)
        for v in self.vecinos:
            if v.pos.distance_to(rep.pos) <= radio:
                self.stats["chismeados"] += 1
                if v.oir(("reportera",)):
                    self.convertido(v)
        self.flash_a_cristian(radio)

    def flash_a_cristian(self, radio):
        cr = self.cristian
        if cr.activo and cr.pos.distance_to(self.reportera.pos) <= radio:
            cr.aturdido = C.ATURDIDO_CRISTIAN
            self.stats["cristian_aturdido"] += 1
            cr.decir("¡Sin fotos, sin fotos!", 1.6, C.FUCSIA)
            self.textos.append(TextoFlotante(cr.pos - (0, 38), "¡FLASH! POSANDO", C.AMARILLO, 1.0, 6))
            return True
        return False

    def convertido(self, v):
        self.stats["convertidos"] += 1
        confeti(self.particulas, v.pos - (0, 12), 18)
        self.efectos.append(Onda(v.pos, 24, C.FUCSIA, 0.4, 2))
        R.sonar("se_lo_creyo")
        if self.cooldown_cutin <= 0:
            self.cooldown_cutin = 5.0
            if v.idx not in self.retratos:
                self.retratos[v.idx] = sprites.escalar(v.anim_creyente.der[0], 4)
            self.cutin = CutIn(self.rnd.choice(["¡¡SE LO CREYÓ!!", "¡¡OTRO MÁS!!", "¡¡CAYÓ!!"]),
                               self.retratos[v.idx], C.FUCSIA, 0.9)

    # ================================================================ eventos
    def retrato_evento(self, eid):
        if eid not in self.retratos_famosos:
            info = EVENTOS[eid]
            if info["famoso"]:
                img = sprites.retrato_famoso(info["famoso"], 6)
            elif eid == "rata":
                img = sprites.escalar(sprites.anim_rata().der[0], 6)
            elif eid == "botarga":
                img = sprites.escalar(sprites.anim_botarga().der[0], 5)
            else:
                img = sprites.icono_evento(eid)
            self.retratos_famosos[eid] = img
        return self.retratos_famosos[eid]

    def anunciar(self, eid):
        R.sonar("estatica")
        R.sonar("noticia")
        self.flash = NoticiaFlash(EVENTOS[eid], self.retrato_evento(eid))
        self.flash.eid = eid

    def nuevo_famoso(self, clave, nombre, eid, entrada="cae", pos=None, destino=None):
        info = EVENTOS[eid]
        if pos is None:
            pos = self.esc.punto_libre(self.rnd)
            for _ in range(20):  # que no caiga encima de la reportera
                if pos.distance_to(self.reportera.pos) > 70:
                    break
                pos = self.esc.punto_libre(self.rnd)
        f = Famoso(clave, nombre, pos, info["duracion"], info.get("frases", ["..."]), info["color"], entrada, destino)
        self.famosos.append(f)
        return f

    def iniciar_evento(self, eid):
        self.eventos.empezar(eid)
        dur = EVENTOS[eid]["duracion"]
        lim = self.esc.limites
        todos = self.vecinos + [c for c in self.chismosos if not c.activo] + [self.cristian]
        if self.karla:
            todos.append(self.karla)
        if eid == "halo":
            for e in todos:
                e.congelado = dur
            for v in self.vecinos[::3]:
                v.decir("*foto al cielo*", 2.0)
        elif eid == "llovizna":
            self.reportera.resbaloso = True
            self.lluvia.reiniciar(lim)
            for v in self.vecinos:
                v.lloviendo = True
        elif eid == "temblor":
            self.temblor = dur
            self.grietas = Grietas(lim)
            for v in self.vecinos:
                v.panico = dur
                v.objetivo = self.esc.punto_libre(self.rnd)
                if self.rnd.random() < 0.3:
                    v.decir(self.rnd.choice(["¡Lo dijeron los Cuates!", "¡¡TEMBLOR!!", "¡Sismo, sismo!"]), 1.6)
        elif eid == "botarga":
            for k in (-1, 1):
                p = pygame.Vector2(self.cristian.pos.x + k * 80, self.cristian.pos.y)
                p.x = max(lim.left + 10, min(lim.right - 10, p.x))
                b = Botarga(p, dur)
                b.decir("¡Alto ahí, fiel!", 1.6, C.CELESTE)
                self.botargas.append(b)
            R.sonar("sirena")
        elif eid == "rata":
            lado = lim.right - 10 if self.reportera.pos.x < C.ANCHO / 2 else lim.left + 10
            self.ratas.append(Rata(pygame.Vector2(lado, lim.centery), dur))
            R.sonar("rata")
        elif eid == "koky":
            y = max(lim.top + 30, min(lim.bottom - 20, self.reportera.pos.y + self.rnd.choice((-50, 50))))
            k = self.nuevo_famoso("koky", "Koky", eid, "camina", pygame.Vector2(lim.left + 4, y),
                                  (lim.right - 4, y))
            for clave in ("hija1", "hija2"):
                k.seguidores.append(Entidad(k.pos - (16, 0), sprites.anim_famoso(clave), clave))
            k.seguidores.append(Entidad(k.pos - (30, 0), sprites.anim_nieto(), "nieto"))
            self.cutin = CutIn("¿¡QUÉ!?", None, C.CELESTE, 1.0)
            for v in self.vecinos:
                v.dudar()
        elif eid == "federico":
            self.gris = True
            self.nuevo_famoso("federico", "Federico", eid, "cae")
            for v in self.vecinos:
                v.vel_extra = 0.35
            self.cristian.vel_mult = 0.35
        elif eid == "said":
            f = self.nuevo_famoso("said", "Said", eid, "cae")
            for v in self.vecinos:
                v.atraccion = pygame.Vector2(f.pos)
        elif eid == "curwen":
            f = self.nuevo_famoso("curwen", "Curwen", eid, "cae")
            f.cartel = sprites.cartel(R.fuente("pixel", 6).render("LA BODA NO VA", False, C.ROJO), 80)
            sue = Famoso("suemi", "Suemi", f.pos + (20, 4), dur, ["¡Hola chat!", "Dejen sus likes", "¡Shippeo!"],
                         C.FUCSIA, "camina")
            f.seguidores.append(sue)
            self.cristian.aura_apagada = dur
            self.cristian.punto_interes = pygame.Vector2(f.pos)
            self.cristian.decir("¿Y ahora de quién hablan?", 2.0, C.FUCSIA)
        elif eid == "keiko":
            pos = pygame.Vector2(C.ANCHO // 2, lim.top + 14) if self.cfg["mapa"] == "plaza" else None
            self.nuevo_famoso("keiko", "Keiko", eid, "cae", pos)
            self.multiplicador = 2.0
            self.cutin = CutIn("¡TODO ES POSIBLE!", None, C.NARANJA, 1.0)

    def terminar_evento(self, eid):
        if eid == "llovizna":
            self.reportera.resbaloso = False
            for v in self.vecinos:
                v.lloviendo = False
        elif eid == "temblor":
            self.grietas = None
        elif eid == "federico":
            self.gris = False
            for v in self.vecinos:
                v.vel_extra = 1.0
            self.cristian.vel_mult = 1.0
        elif eid == "said":
            for v in self.vecinos:
                v.atraccion = None
                v.objetivo = None
        elif eid == "curwen":
            self.cristian.punto_interes = None
        elif eid == "keiko":
            self.multiplicador = 1.0

    # ================================================================ update
    @property
    def porcentaje(self):
        return sum(v.creyente for v in self.vecinos) / max(1, len(self.vecinos))

    @property
    def progreso(self):
        return self.porcentaje / self.cfg["meta"]

    def puntos(self):
        st = self.stats
        return 100 + int(self.tiempo) * 3 + st["convertidos"] * 5 + st["cristian_aturdido"] * 10

    def actualizar(self, dt, teclas):
        if self.terminado:
            return self.terminado
        if self.flash:  # pantalla de ÚLTIMO MINUTO: el mundo se pausa
            if not self.flash.actualizar(dt):
                eid = self.flash.eid
                self.flash = None
                self.iniciar_evento(eid)
            return None
        self.t += dt
        self.tiempo -= dt
        self.cooldown_cutin -= dt
        self.temblor = max(0, self.temblor - dt)

        anuncio, fin = self.eventos.actualizar(dt)
        for eid in fin:
            self.terminar_evento(eid)
        if anuncio:
            self.anunciar(anuncio)
            return None

        rep = self.reportera
        rep.actualizar(dt, teclas, self.esc)
        self.esc.actualizar(dt, rep.pos)
        for v in self.vecinos:
            v.actualizar(dt, self.esc)
        for c in self.chismosos:
            c.actualizar(dt, self.esc, rep, self.rnd)
            if not c.activo and c.pos.distance_to(rep.pos) < C.RADIO_RECLUTAR:
                self.reclutar(c)   # basta con tocarlo
        if self.cristian.actualizar(dt, self.esc, self.vecinos, self.rnd) == "flex":
            R.sonar("flex")
            self.efectos.append(Onda(self.cristian.pos, self.cristian.radio_aura, C.FUCSIA, 0.5, 3))
        self.actualizar_reglas(dt)
        self.actualizar_invitados(dt)

        self.efectos = [e for e in self.efectos if e.actualizar(dt)]
        self.particulas = [p for p in self.particulas if p.actualizar(dt)]
        self.textos = [t for t in self.textos if t.actualizar(dt)]
        if self.cutin and not self.cutin.actualizar(dt):
            self.cutin = None
        self.revisar_fin()
        return self.terminado

    def actualizar_reglas(self, dt):
        """Propagación del chisme (misiones de contagio)."""
        m = self.multiplicador
        for c in self.chismosos:  # cada chismoso reclutado es una fuente distinta
            if not c.activo:
                continue
            c.timer -= dt * m
            if c.timer <= 0:
                c.timer = C.INTERVALO_CHISMOSO
                for v in self.vecinos:
                    if v.pos.distance_to(c.pos) <= C.RADIO_CHISMOSO * (1.4 if m > 1 else 1):
                        if v.oir(("chismoso", c.idx)):
                            self.convertido(v)
        for v in self.vecinos:  # los creyentes también repiten el chisme (así crece el tigre)
            if not v.creyente or v.congelado > 0:
                continue
            v.timer_contagio -= dt * m
            if v.timer_contagio <= 0:
                v.timer_contagio = C.INTERVALO_CREYENTE
                for otro in self.vecinos:
                    if otro is not v and otro.pos.distance_to(v.pos) <= C.RADIO_CREYENTE:
                        if otro.oir(("creyente", v.idx)):
                            self.convertido(otro)
        cr = self.cristian  # aura de lealtad
        if cr.activo and cr.aura_apagada <= 0:
            self.timer_aura -= dt
            if self.timer_aura <= 0:
                self.timer_aura = C.INTERVALO_LEALTAD
                for v in self.vecinos:
                    if v.pos.distance_to(cr.pos) <= cr.radio_aura and v.dudar():
                        R.sonar("lealtad")
                        self.textos.append(TextoFlotante(v.pos - (0, 30), "<3 FIEL <3", C.CELESTE, 0.9, 6))

    def actualizar_invitados(self, dt):
        rep, cr = self.reportera, self.cristian
        if self.karla and self.karla.actualizar(dt, self.esc, cr, self.rnd):
            R.sonar("karla")
            self.efectos.append(Onda(self.karla.pos, C.RADIO_KARLA, C.FUCSIA, 0.5, 3))
            for v in self.vecinos:
                if v.pos.distance_to(self.karla.pos) <= C.RADIO_KARLA:
                    v.dudar()
            d = rep.pos - self.karla.pos
            if 0 < d.length() <= C.RADIO_KARLA:
                rep.empujon = d.normalize() * 240
                self.karla_empujo()
        for r in self.ratas:
            if r.actualizar(dt, self.esc, rep):
                rep.sin_celular = 4.5
                R.sonar("rata")
                self.textos.append(TextoFlotante(rep.pos - (0, 34), "¡TE ROBARON EL CELU!", C.ROJO, 1.4, 6))
        self.ratas = [r for r in self.ratas if r.vida > 0]
        for b in list(self.botargas):
            res = b.actualizar(dt, self.esc, cr)
            if res == "aterrizo":
                self.efectos.append(Onda(b.pos, 26, C.BLANCO, 0.3, 2))
                confeti(self.particulas, b.pos, 8, [C.BLANCO, (200, 200, 200)])
            elif res == "atrapo":
                cr.aturdido = 5.0
                cr.decir("¡Pero si soy fiel!", 2.0, C.FUCSIA)
                self.textos.append(TextoFlotante(cr.pos - (0, 36), "¡DETENIDO 5s!", C.CELESTE, 1.4, 6))
                confeti(self.particulas, cr.pos - (0, 10), 12, [C.CELESTE, C.BLANCO, C.AMARILLO])
                self.botargas.remove(b)
        self.botargas = [b for b in self.botargas if b.vida > 0]
        for f in list(self.famosos):
            if f.actualizar(dt, self.esc, self.rnd) == "aterrizo":
                R.sonar("karla")
                self.efectos.append(Onda(f.pos, 34, f.color, 0.4, 3))
                confeti(self.particulas, f.pos - (0, 6), 14, [f.color, C.BLANCO])
                self.temblor = max(self.temblor, 0.25)
            if f.vida <= 0:
                self.efectos.append(Onda(f.pos, 20, C.BLANCO, 0.3, 2))
                confeti(self.particulas, f.pos - (0, 10), 10, [C.BLANCO, f.color])
                self.famosos.remove(f)
                continue
            if f.clave == "koky":  # cerca de Koky todos dudan
                self.timer_koky -= dt
                if self.timer_koky <= 0:
                    self.timer_koky = 1.2
                    for v in self.vecinos:
                        if v.pos.distance_to(f.pos) < 46 and v.fuentes:
                            v.dudar()
                            v.decir("¿¡QUÉ!?", 1.0, C.CELESTE)
                    for _ in range(3):
                        self.particulas.append(Simbolo(f.pos + (self.rnd.randint(-20, 20), -30),
                                                       (self.rnd.uniform(-10, 10), -20), "?", C.CELESTE, 1.2))
            elif f.clave == "keiko":
                self.timer_fuegos -= dt
                if self.timer_fuegos <= 0:
                    self.timer_fuegos = 0.9
                    p = pygame.Vector2(self.rnd.randint(60, C.ANCHO - 60), self.rnd.randint(70, 140))
                    fuego_artificial(self.particulas, p, [C.ROJO, C.BLANCO, C.AMARILLO])
            elif f.clave == "curwen" and f.seguidores and self.rnd.random() < 0.08:
                s = f.seguidores[0]
                self.particulas.append(Simbolo(s.pos + (6, -26), (self.rnd.uniform(-8, 8), -25),
                                               self.rnd.choice(["<3", "LIKE", "<3"]), C.FUCSIA, 1.2, 6))

    def karla_empujo(self):
        self.textos.append(TextoFlotante(self.reportera.pos - (0, 34), "¡FUERA DE AQUÍ!", C.ROJO, 1.0, 6))

    def revisar_fin(self):
        if self.porcentaje >= self.cfg["meta"]:
            self.terminado = "victoria"
        elif self.tiempo <= 0:
            self.tiempo = 0
            self.terminado = "derrota"

    # ================================================================ ayudas visuales
    def accion_util(self):
        """Texto del botón contextual de ESPACIO, o None si ahora no sirve de nada."""
        rep = self.reportera
        if not rep.puede_ampay():
            return None
        radio = C.RADIO_AMPAY
        if any(v.pos.distance_to(rep.pos) <= radio and not v.creyente for v in self.vecinos):
            return "¡CHISMEAR!"
        if self.cristian.activo and self.cristian.pos.distance_to(rep.pos) <= radio:
            return "¡FLASH!"
        return None

    def dibujar_ayuda_accion(self, s):
        txt = self.accion_util()
        if not txt or self.reportera.burbuja:
            return
        rep = self.reportera
        y = int(rep.pos.y) - 40 + int(math.sin(self.t * 8) * 2)
        r = dibujar_tecla(s, "ESPACIO", (int(rep.pos.x) - 18, y), C.AMARILLO)
        R.texto(s, txt, (r.right + 4, y - 3), 6, C.AMARILLO, borde=1)

    # ================================================================ dibujo
    def actores(self):
        lista = list(self.vecinos) + list(self.chismosos) + [self.reportera]
        if not self.cristian.inactivo or self.cristian.altura > 0:
            lista.append(self.cristian)
        if self.karla:
            lista.append(self.karla)
        return lista + self.ratas + self.botargas + self.famosos

    def dibujar_mundo(self, s, dt):
        s.blit(self.esc.fondo, (0, 0))
        if self.grietas:
            self.grietas.dibujar(s, 1 - self.temblor / EVENTOS["temblor"]["duracion"] + 0.4)
        if self.eventos.activo("federico"):
            for f in self.famosos:
                if f.clave == "federico":  # mesa de noticiero
                    pygame.draw.rect(s, C.NEGRO, (int(f.pos.x) - 24, int(f.pos.y) - 4, 48, 14))
                    pygame.draw.rect(s, (40, 60, 120), (int(f.pos.x) - 23, int(f.pos.y) - 3, 46, 12))
                    R.texto(s, "NOTICIAS", (int(f.pos.x), int(f.pos.y) + 3), 6, C.BLANCO, centro=True, sombra=None)
        actores = self.actores()
        rep = self.reportera
        col = C.AMARILLO if rep.puede_ampay() else (90, 80, 40)
        pygame.draw.circle(s, col, (int(rep.pos.x), int(rep.pos.y) - 6), C.RADIO_AMPAY, 1)
        for a in sorted(actores, key=lambda a: a.pos.y):
            if isinstance(a, Chismoso):
                a.dibujar(s, self.t)
            elif isinstance(a, (Cristian, Karla, Rata, Botarga, Famoso)):
                a.dibujar(s, self.t)
            else:
                a.dibujar(s)
        self.dibujar_extra_mundo(s)
        self.esc.dibujar_overlay(s, self.t)
        for e in self.efectos:
            e.dibujar(s)
        for p in self.particulas:
            p.dibujar(s)
        for a in actores:
            a.dibujar_burbuja(s)
        for t in self.textos:
            t.dibujar(s)
        self.dibujar_ayuda_accion(s)

        # --- filtros de eventos
        if self.eventos.activo("llovizna"):
            self.lluvia.dibujar(s, dt, self.t)
        if self.eventos.activo("halo"):
            capa = pygame.Surface((C.ANCHO, C.ALTO), pygame.SRCALPHA)
            capa.fill((255, 240, 120, 45))
            s.blit(capa, (0, 0))
            cx, cy = C.ANCHO - 70, 70
            for k in range(12):
                a = self.t * 0.8 + k * math.pi / 6
                pygame.draw.line(s, (255, 250, 200), (cx + math.cos(a) * 20, cy + math.sin(a) * 20),
                                 (cx + math.cos(a) * 46, cy + math.sin(a) * 46), 2)
            pygame.draw.circle(s, C.AMARILLO, (cx, cy), 13)
            pygame.draw.circle(s, (255, 255, 220), (cx, cy), 30 + int(math.sin(self.t * 4) * 2), 2)
        if self.eventos.activo("botarga") and int(self.t * 6) % 2:  # sirena
            col = (255, 40, 40) if int(self.t * 3) % 2 else (40, 80, 255)
            pygame.draw.rect(s, col, (0, C.HUD_ALTO, C.ANCHO, C.ALTO - C.HUD_ALTO - C.TICKER_ALTO), 3)
        if self.eventos.activo("keiko"):
            self.dibujar_decreto(s)
        if self.gris:
            g = pygame.transform.grayscale(s)
            s.blit(g, (0, 0))
            s.blit(scanlines(), (0, 0))
            yv = int((self.t * 80) % (C.ALTO - C.HUD_ALTO)) + C.HUD_ALTO
            pygame.draw.rect(s, (200, 200, 200), (0, yv, C.ANCHO, 2))  # línea de VHS
            R.texto(s, "NOTICIERO 1995", (C.ANCHO - 96, C.HUD_ALTO + 6), 6, C.BLANCO)
        if self.multiplicador > 1:
            pygame.draw.rect(s, C.NARANJA, (0, C.HUD_ALTO, C.ANCHO, C.ALTO - C.HUD_ALTO - C.TICKER_ALTO), 2)

    def dibujar_extra_mundo(self, s):
        pass

    def dibujar_decreto(self, s):
        k = min(1, (EVENTOS["keiko"]["duracion"] - self.eventos.activos.get("keiko", 0)) / 0.6)
        w = int(300 * k)
        x = C.ANCHO // 2 - w // 2
        y = C.HUD_ALTO + 4
        pygame.draw.rect(s, (245, 230, 190), (x, y, w, 22))
        pygame.draw.rect(s, (150, 110, 60), (x, y, w, 22), 1)
        pygame.draw.rect(s, (150, 110, 60), (x - 4, y - 2, 6, 26))
        pygame.draw.rect(s, (150, 110, 60), (x + w - 2, y - 2, 6, 26))
        if k >= 1:
            R.texto(s, "DECRETO: ¡TODO ES POSIBLE! CHISMES x2", (C.ANCHO // 2, y + 11), 6, C.ROJO, centro=True,
                    sombra=None)

    def dibujar(self, pantalla, dt):
        s = self.mundo
        self.dibujar_mundo(s, 0 if self.flash else dt)
        off = (0, 0)
        if self.temblor > 0 and not self.flash:
            off = (self.rnd.randint(-3, 3), self.rnd.randint(-2, 2))
        pantalla.fill(C.NEGRO)
        pantalla.blit(s, off)
        if self.cutin:
            self.cutin.dibujar(pantalla)
        self.dibujar_hud(pantalla)
        self.dibujar_tarjetas(pantalla)
        self.dibujar_ticker(pantalla)
        self.dibujar_encima(pantalla)
        if self.flash:
            self.flash.dibujar(pantalla)

    def dibujar_encima(self, p):
        pass

    # ---------------------------------------------------------------- HUD
    def hud_base(self, p):
        pygame.draw.rect(p, C.NEGRO, (0, 0, C.ANCHO, C.HUD_ALTO))
        for i in range(0, C.ANCHO, 10):  # borde chicha
            pygame.draw.rect(p, C.CHICHA[(i // 10) % 6], (i, C.HUD_ALTO - 3, 10, 3))
        R.texto(p, self.cfg["nombre"], (6, 5), 8, C.AMARILLO)
        rep = self.reportera
        if rep.sin_celular > 0:
            estado, col = f"SIN CELU {rep.sin_celular:0.0f}s", C.ROJO
        elif rep.puede_ampay():
            estado, col = "ESPACIO: LISTO", C.VERDE
        else:
            estado, col = "ESPACIO: ...", GRIS_HUD
        R.texto(p, estado, (6, 15), 6, col)
        if self.chismosos:
            activos = sum(c.activo for c in self.chismosos)
            R.texto(p, f"CHISMOSOS {activos}/{len(self.chismosos)}", (100, 15), 6,
                    C.MORADO if activos else GRIS_HUD)

    def hud_reloj(self, p):
        seg = max(0, int(math.ceil(self.tiempo)))
        col = C.ROJO if seg <= 10 and int(self.t * 4) % 2 else C.BLANCO
        R.texto(p, f"{seg // 60}:{seg % 60:02d}", (C.ANCHO - 48, 7), 8 + (2 if seg <= 10 else 0), col)

    def dibujar_hud(self, p):
        self.hud_base(p)
        bx, by, bw, bh = 236, 5, 250, 12
        pct = self.porcentaje
        pygame.draw.rect(p, (40, 30, 50), (bx, by, bw, bh))
        pygame.draw.rect(p, C.FUCSIA, (bx, by, int(bw * pct), bh))
        for k in range(0, int(bw * pct), 8):  # rayas de tigre en la barra
            pygame.draw.line(p, C.NARANJA, (bx + k, by), (bx + k + 4, by + bh - 1), 2)
        mx = bx + int(bw * self.cfg["meta"])
        pygame.draw.line(p, C.AMARILLO, (mx, by - 3), (mx, by + bh + 2), 2)
        pygame.draw.rect(p, C.BLANCO, (bx, by, bw, bh), 1)
        R.texto(p, f"SE LO CREEN {int(pct * 100)}%  META {int(self.cfg['meta'] * 100)}%", (bx + bw // 2, by + 6), 6,
                C.BLANCO, centro=True, borde=1)
        self.hud_reloj(p)

    def dibujar_tarjetas(self, p):
        """Tarjetas de los eventos activos, con su temporizador (abajo a la izquierda)."""
        y = C.ALTO - C.TICKER_ALTO - 26
        for eid in list(self.eventos.activos):
            info = EVENTOS[eid]
            r = pygame.Rect(4, y, 132, 22)
            pygame.draw.rect(p, C.NEGRO, r)
            pygame.draw.rect(p, info["color"], r, 1)
            img = self.retrato_evento(eid)
            if img is not None:
                k = 20 / img.get_height()
                mini = pygame.transform.scale(img, (max(1, int(img.get_width() * k)), 20))
                p.blit(mini, (r.x + 2, r.y + 1))
            R.texto(p, info["nombre"], (r.x + 22, r.y + 3), 6, info["color"], sombra=None)
            frac = self.eventos.fraccion(eid)
            pygame.draw.rect(p, (50, 50, 60), (r.x + 22, r.y + 13, 104, 4))
            pygame.draw.rect(p, C.VERDE if info["bueno"] else C.NARANJA, (r.x + 22, r.y + 13, int(104 * frac), 4))
            y -= 25

    def dibujar_ticker(self, p):
        y = C.ALTO - C.TICKER_ALTO
        pygame.draw.rect(p, C.AMARILLO, (0, y, C.ANCHO, C.TICKER_ALTO))
        ev = self.eventos
        txt = ev.ticker_txt
        w = R.fuente("pixel", 8).size(txt)[0]
        if ev.ticker_x < -w:
            ev.ticker_x = C.ANCHO
        R.texto(p, txt, (int(ev.ticker_x), y + 5), 8, C.NEGRO, sombra=None)
        pygame.draw.rect(p, C.ROJO, (0, y, 112, C.TICKER_ALTO))
        R.texto(p, "URRACA TV", (56, y + 9), 8, C.BLANCO, centro=True, sombra=None)
        if int(self.t * 2) % 2:
            pygame.draw.circle(p, C.BLANCO, (106, y + 9), 2)


# =================================================================== contagio
class NivelContagio(Nivel):
    tipo = "contagio"


# =================================================================== fotos
class NivelFotos(Nivel):
    """Parque del Amor: Cristian solo saluda a la gente, pero una foto bien cortada dice otra cosa."""
    tipo = "fotos"
    TITULOS = [("¿CRISTIAN CON OTRA?", "(solo le dio la hora)"),
               ("¡AMPAY EN EL PARQUE!", "(le ayudó con su bolsa)"),
               ("¿QUIÉN ES ELLA?", "(le preguntó por el baño)"),
               ("¡LO CHAPAMOS!", "(era su tía)")]

    def __init__(self, indice, semilla=None, titular=None):
        super().__init__(indice, semilla, titular)
        for v in self.vecinos:
            v.mostrar_medidor = False
        self.fotos = []            # imágenes capturadas
        self.polaroid = None
        self.ya_fotografiado = None
        self.meta = int(self.cfg["meta"])

    @property
    def porcentaje(self):
        return len(self.fotos) / self.meta

    @property
    def progreso(self):
        return self.porcentaje

    def puntos(self):
        return 60 * len(self.fotos) + int(self.tiempo) * 3 + 40

    def momento(self):
        """Hay 'momento sospechoso' cuando Cristian está saludando a una señora."""
        cr = self.cristian
        v = cr.saludado
        return v is not None and cr.saludando > 0 and v.mujer and v is not self.ya_fotografiado

    def accion(self):
        rep, cr = self.reportera, self.cristian
        if rep.sin_celular > 0:
            self.textos.append(TextoFlotante(rep.pos - (0, 30), "¡SIN CÁMARA!", C.ROJO, 0.8, 6))
            return
        if not rep.puede_ampay() or self.polaroid:
            return
        rep.enfriamiento = C.ENFRIAMIENTO_AMPAY
        rep.grito = 0.3
        self.stats["ampays"] += 1
        R.sonar("camara")
        self.efectos.append(Onda(rep.pos, 30, C.BLANCO, 0.2, 2))
        if cr.pos.distance_to(rep.pos) > C.RADIO_AMPAY + 14:
            self.textos.append(TextoFlotante(rep.pos - (0, 32), "Muy lejos de Cristian", GRIS_HUD, 0.9, 6))
            return
        if self.momento():
            v = cr.saludado
            centro = (cr.pos + v.pos) / 2 - pygame.Vector2(0, 12)
            caja = pygame.Rect(0, 0, 120, 80)
            caja.center = (int(centro.x), int(centro.y))
            caja.clamp_ip(pygame.Rect(0, C.HUD_ALTO, C.ANCHO, C.ALTO - C.HUD_ALTO - C.TICKER_ALTO))
            self.dibujar_mundo(self.mundo, 0)   # la escena exacta de este instante
            foto = self.mundo.subsurface(caja).copy()
            titulo, verdad = self.TITULOS[len(self.fotos) % len(self.TITULOS)]
            self.fotos.append((foto, titulo, verdad))
            self.stats["fotos"] += 1
            destino = (C.ANCHO - 150 + (len(self.fotos) - 1) * 34, 13)
            self.polaroid = Polaroid(foto, titulo, verdad, destino)
            self.ya_fotografiado = v
            v.decir("¡Solo me dio la hora!", 2.0, C.CELESTE)
            cr.decir("¿Eh? ¿Una foto?", 1.6, C.FUCSIA)
            R.sonar("se_lo_creyo")
        else:
            self.textos.append(TextoFlotante(cr.pos - (0, 40), "FOTO ABURRIDA: SOLO ES FIEL", GRIS_HUD, 1.2, 6))
            cr.decir("¡Sonrío para Karla!", 1.2, C.FUCSIA)

    def karla_empujo(self):
        self.reportera.sin_celular = max(self.reportera.sin_celular, 2.0)
        self.textos.append(TextoFlotante(self.reportera.pos - (0, 34), "¡CÁMARA EMPAÑADA!", C.ROJO, 1.2, 6))

    def actualizar_reglas(self, dt):
        if self.polaroid and not self.polaroid.actualizar(dt):
            self.polaroid = None
        if self.cristian.saludando <= 0:
            self.ya_fotografiado = None if self.cristian.saludado is None else self.ya_fotografiado

    def revisar_fin(self):
        if len(self.fotos) >= self.meta and not self.polaroid:
            self.terminado = "victoria"
        elif self.tiempo <= 0:
            self.tiempo = 0
            self.terminado = "derrota"

    def accion_util(self):
        rep, cr = self.reportera, self.cristian
        if not rep.puede_ampay() or cr.pos.distance_to(rep.pos) > C.RADIO_AMPAY + 14:
            return None
        return "¡FOTO AHORA!" if self.momento() else "foto"

    def dibujar_extra_mundo(self, s):
        cr = self.cristian
        if self.momento():  # "momento sospechoso": corazón con signo de pregunta
            v = cr.saludado
            c = (cr.pos + v.pos) / 2
            r = 20 + int(abs(math.sin(self.t * 6)) * 5)
            pygame.draw.circle(s, C.FUCSIA, (int(c.x), int(c.y) - 8), r, 2)
            y = int(c.y) - 44 + int(math.sin(self.t * 6) * 2)
            pygame.draw.circle(s, C.NEGRO, (int(c.x), y), 9)
            pygame.draw.circle(s, C.FUCSIA, (int(c.x), y), 8)
            R.texto(s, "?", (int(c.x), y + 1), 8, C.BLANCO, centro=True, sombra=None)

    def dibujar_encima(self, p):
        if self.polaroid:
            self.polaroid.dibujar(p)

    def dibujar_hud(self, p):
        self.hud_base(p)
        R.texto(p, "FOTOS", (C.ANCHO - 207, 9), 8, C.BLANCO)
        for i in range(self.meta):
            x = C.ANCHO - 150 + i * 34 - 14
            r = pygame.Rect(x, 3, 28, 20)
            pygame.draw.rect(p, (250, 250, 245) if i < len(self.fotos) else (50, 48, 60), r)
            pygame.draw.rect(p, C.AMARILLO, r, 1)
            if i < len(self.fotos) and (not self.polaroid or i < len(self.fotos) - 1):
                p.blit(pygame.transform.scale(self.fotos[i][0], (24, 14)), (x + 2, 5))
            else:
                R.texto(p, "?", (r.centerx, r.centery), 8, GRIS_HUD, centro=True, sombra=None)
        img = sprites.camara(1)
        p.blit(img, (C.ANCHO - 226, 6))
        seg = max(0, int(math.ceil(self.tiempo)))
        col = C.ROJO if seg <= 10 and int(self.t * 4) % 2 else C.BLANCO
        R.texto(p, f"{seg // 60}:{seg % 60:02d}", (236, 9), 8, col)


# =================================================================== tutorial
class NivelTutorial(Nivel):
    tipo = "tutorial"
    PASOS = [
        ("Muévete con las FLECHAS o con W A S D", None),
        ("Camina hasta la TÍA CHELA (el aro verde) para reclutarla", "chela"),
        ("Acércate a los vecinos y presiona ESPACIO para ¡CHISMEAR!", None),
        ("Cada FUENTE distinta llena un puntito. Recluta también a BRAYAN", "brayan"),
        ("Junta las 3 voces: tú + Tía Chela + Brayan, hasta que alguien SE LO CREA", None),
        ("¡Llegó Cristian! Su aura rosada hace dudar. Párate cerca y presiona ESPACIO", "cristian"),
        ("¡Lista para Gamarra! Presiona ENTER", None),
    ]

    def __init__(self, indice, semilla=None, titular=None):
        super().__init__(indice, semilla, titular)
        self.paso = 0
        self.t_paso = 0.0
        self.cristian.inactivo = True
        self.cristian.pos = pygame.Vector2(C.ANCHO // 2 + 60, self.esc.limites.top + 60)
        lim = self.esc.limites
        # vecinos agrupados al centro para que sea fácil
        for v in self.vecinos:
            v.pos = pygame.Vector2(self.rnd.randint(250, 420), self.rnd.randint(lim.top + 60, lim.top + 150))
            if not self.esc.libre(v.rect_pies()):
                v.pos = self.esc.punto_libre(self.rnd)
        self.chismosos[0].pos = self.chismosos[0].casa = pygame.Vector2(110, lim.top + 140)
        self.chismosos[1].pos = self.chismosos[1].casa = pygame.Vector2(540, lim.top + 140)

    def tecla(self, key):
        if self.paso == len(self.PASOS) - 1 and key in (pygame.K_RETURN, pygame.K_SPACE):
            self.terminado = "victoria"
            return
        super().tecla(key)

    def puntos(self):
        return 50

    def completo(self):
        st = self.stats
        return [
            lambda: self.reportera.recorrido > 60,
            lambda: self.chismosos[0].activo,
            lambda: st["chismeados"] >= 1,
            lambda: self.chismosos[1].activo,
            lambda: st["convertidos"] >= 1,
            lambda: st["cristian_aturdido"] >= 1,
            lambda: False,
        ][self.paso]()

    def actualizar_reglas(self, dt):
        if self.paso < 5:  # sin aura de Cristian hasta el paso 6
            saved = self.cristian.aura_apagada
            self.cristian.aura_apagada = 99
            super().actualizar_reglas(dt)
            self.cristian.aura_apagada = saved
        else:
            super().actualizar_reglas(dt)
        cr = self.cristian
        if cr.altura > 0:  # Cristian cae del cielo
            cr.altura = max(0, cr.altura - dt * 420)
            if cr.altura == 0:
                cr.inactivo = False
                R.sonar("karla")
                self.efectos.append(Onda(cr.pos, 40, C.FUCSIA, 0.4, 3))
                confeti(self.particulas, cr.pos, 16)
                cr.flex = C.FLEX_DURA
                cr.decir("¡FIEL Y FUERTE!", 1.6, C.FUCSIA)
        self.t_paso += dt
        if self.paso < len(self.PASOS) - 1 and self.t_paso > 0.6 and self.completo():
            self.paso += 1
            self.t_paso = 0
            R.sonar("blip")
            self.textos.append(TextoFlotante((C.ANCHO // 2, C.ALTO // 2), "¡BIEN!", C.VERDE, 0.9, 16))
            if self.paso == 5:
                cr.altura = 220
                cr.pos = pygame.Vector2(self.reportera.pos.x + 70, self.reportera.pos.y - 20)
                if not self.esc.libre(cr.rect_pies()):
                    cr.pos = self.esc.punto_libre(self.rnd)

    def revisar_fin(self):
        pass  # en el ensayo no se pierde

    def objetivo_flecha(self):
        clave = self.PASOS[self.paso][1]
        if clave == "chela" and not self.chismosos[0].activo:
            return self.chismosos[0].pos
        if clave == "brayan" and not self.chismosos[1].activo:
            return self.chismosos[1].pos
        if clave == "cristian" and not self.cristian.inactivo:
            return self.cristian.pos
        if self.paso in (2, 4):
            libres = [v for v in self.vecinos if not v.creyente]
            if libres:
                return min(libres, key=lambda v: v.pos.distance_to(self.reportera.pos)).pos
        return None

    def dibujar_extra_mundo(self, s):
        obj = self.objetivo_flecha()
        if obj is None:
            return
        rep = self.reportera
        d = obj - rep.pos
        if d.length() > 36:
            p = rep.pos + d.normalize() * 26 - (0, 8)
            n = d.normalize()
            punta = p + n * 7
            lado = pygame.Vector2(-n.y, n.x) * 5
            pygame.draw.polygon(s, C.VERDE, [punta, p + lado, p - lado])
        y = int(obj.y) - 34 + int(math.sin(self.t * 6) * 3)
        pygame.draw.polygon(s, C.VERDE, [(int(obj.x) - 5, y), (int(obj.x) + 5, y), (int(obj.x), y + 6)])

    def dibujar_hud(self, p):
        self.hud_base(p)
        R.texto(p, "ENSAYO (no hay tiempo límite)", (300, 9), 6, C.CELESTE)
        # lista de pasos (arriba a la derecha)
        x, y = C.ANCHO - 170, C.HUD_ALTO + 6
        caja = pygame.Surface((166, 14 + len(self.PASOS) * 11), pygame.SRCALPHA)
        caja.fill((10, 8, 18, 190))
        p.blit(caja, (x - 4, y - 4))
        for i in range(len(self.PASOS)):
            hecho = i < self.paso
            col = C.VERDE if hecho else (C.AMARILLO if i == self.paso else GRIS_HUD)
            marca = "[x]" if hecho else ("[>]" if i == self.paso else "[ ]")
            nombre = ["Moverse", "Reclutar a Chela", "Chismear", "Reclutar a Brayan", "Que alguien se lo crea",
                      "Flash a Cristian", "¡Listo!"][i]
            R.texto(p, f"{marca} {nombre}", (x, y + i * 11), 6, col)

    def dibujar_encima(self, p):
        txt = self.PASOS[self.paso][0]
        lineas = R.envolver(txt, 8, 440)
        h = 14 + len(lineas) * 12
        y = C.ALTO - C.TICKER_ALTO - h - 6
        r = pygame.Rect(C.ANCHO // 2 - 240, y, 480, h)
        pygame.draw.rect(p, C.NEGRO, r)
        pygame.draw.rect(p, C.VERDE if int(self.t * 3) % 2 else C.AMARILLO, r, 2)
        R.texto(p, f"PASO {self.paso + 1}/{len(self.PASOS)}", (r.x + 8, r.y - 4), 6, C.VERDE, borde=1)
        yy = r.y + 8
        for ln in lineas:
            R.texto(p, ln, (C.ANCHO // 2, yy + 4), 8, C.BLANCO, centro=True)
            yy += 12
        if self.paso == 0:  # dibuja las teclas
            for k, (txt_t, dx, dy) in enumerate((("W", 0, -14), ("A", -14, 0), ("S", 0, 0), ("D", 14, 0))):
                dibujar_tecla(p, txt_t, (C.ANCHO // 2 + dx - 60, r.y - 30 + dy), C.AMARILLO)
            for k, (txt_t, dx, dy) in enumerate((("^", 0, -14), ("<", -14, 0), ("v", 0, 0), (">", 14, 0))):
                dibujar_tecla(p, txt_t, (C.ANCHO // 2 + dx + 60, r.y - 30 + dy), C.AMARILLO)
        elif self.paso in (2, 5):
            dibujar_tecla(p, "ESPACIO", (C.ANCHO // 2, r.y - 14), C.AMARILLO)
