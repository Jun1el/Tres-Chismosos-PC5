"""
Genera la música y los efectos de sonido del juego (todo original, sintetizado).

Solo usa la librería estándar de Python (math, wave, array, random),
así que no hace falta instalar nada extra. Ejecutar desde la raíz del proyecto:

    python herramientas/generar_sonidos.py

Los .wav quedan en assets/sonidos/.
"""
import array
import math
import os
import random
import wave

SR = 22050  # frecuencia de muestreo
SALIDA = os.path.join(os.path.dirname(__file__), "..", "assets", "sonidos")
random.seed(3)


# --------------------------------------------------------------------------
# Utilidades de síntesis
# --------------------------------------------------------------------------
def nota(n):
    """Frecuencia de una nota MIDI."""
    return 440.0 * 2 ** ((n - 69) / 12)


def vacio(seg):
    return [0.0] * int(SR * seg)


def mezclar(dest, src, inicio_seg, vol=1.0):
    i0 = int(inicio_seg * SR)
    for i, v in enumerate(src):
        j = i0 + i
        if j >= len(dest):
            break
        dest[j] += v * vol


def env(n, ataque=0.005, caida=None):
    """Envolvente simple: ataque lineal + caída exponencial."""
    a = max(1, int(ataque * SR))
    out = []
    for i in range(n):
        if i < a:
            e = i / a
        else:
            e = 1.0
            if caida:
                e = math.exp(-(i - a) / (caida * SR))
        out.append(e)
    # pequeño fade final para evitar clicks
    f = min(200, n)
    for k in range(f):
        out[n - 1 - k] *= k / f
    return out


def onda(tipo, f, seg, vol=0.5, caida=None, slide=0.0, vibrato=0.0):
    n = int(SR * seg)
    e = env(n, caida=caida)
    out = []
    fase = 0.0
    for i in range(n):
        t = i / SR
        fi = f * (1 + slide * t / max(seg, 1e-6))
        if vibrato:
            fi *= 1 + 0.012 * math.sin(2 * math.pi * vibrato * t)
        fase += fi / SR
        p = fase % 1.0
        if tipo == "seno":
            v = math.sin(2 * math.pi * p)
        elif tipo == "cuadrada":
            v = 1.0 if p < 0.5 else -1.0
        elif tipo == "pulso":
            v = 1.0 if p < 0.25 else -1.0
        elif tipo == "triangulo":
            v = 4 * abs(p - 0.5) - 1
        else:  # sierra
            v = 2 * p - 1
        out.append(v * e[i] * vol)
    return out


def ruido(seg, vol=0.5, caida=0.05, filtro=0.0):
    n = int(SR * seg)
    e = env(n, ataque=0.001, caida=caida)
    out, prev = [], 0.0
    for i in range(n):
        r = random.uniform(-1, 1)
        prev = prev * filtro + r * (1 - filtro)  # pasa-bajos casero
        out.append(prev * e[i] * vol)
    return out


def guardar(nombre, datos, normalizar=0.85):
    pico = max(1e-6, max(abs(x) for x in datos))
    k = normalizar / pico
    arr = array.array("h", (int(max(-1, min(1, x * k)) * 32767) for x in datos))
    ruta = os.path.join(SALIDA, nombre)
    with wave.open(ruta, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(arr.tobytes())
    print("ok", nombre, f"{len(datos) / SR:.1f}s")


# --------------------------------------------------------------------------
# Música: cumbia chicha chiptune (composición original)
# --------------------------------------------------------------------------
def cumbia(bpm=104, compases=16, nombre="cumbia_chicha.wav", tension=False):
    negra = 60.0 / bpm
    total = compases * 4 * negra
    pista = vacio(total + 0.5)

    # Progresión en La menor, típica de la chicha: Am - G - F - E
    progresion = [57, 55, 53, 52]  # raíces (A3, G3, F3, E3)
    acordes = {57: [0, 3, 7], 55: [0, 4, 7], 53: [0, 4, 7], 52: [0, 4, 7]}

    # Melodía original (escala menor armónica, sabor andino-tropical)
    melodia = [
        # (grado en semitonos sobre A4=69, duración en corcheas)
        (0, 1), (3, 1), (7, 2), (5, 1), (3, 1), (2, 2),
        (0, 1), (2, 1), (3, 1), (5, 1), (7, 4),
        (8, 1), (7, 1), (5, 2), (3, 1), (2, 1), (0, 2),
        (-1, 1), (0, 1), (2, 1), (3, 1), (-1, 4),
    ]
    if tension:
        melodia = [(g + 12 if i % 3 == 0 else g, d) for i, (g, d) in enumerate(melodia)]

    corchea = negra / 2
    for c in range(compases):
        raiz = progresion[c % 4]
        t0 = c * 4 * negra
        # Bajo de cumbia: raíz - quinta (tiempos 1 y 3, con anticipación)
        for k, (off, semi) in enumerate([(0, 0), (1.5, 7), (2, 0), (3.5, 7)]):
            mezclar(pista, onda("triangulo", nota(raiz - 12 + semi), negra * 0.9, 0.55, caida=0.18),
                    t0 + off * negra)
        # Güiro: corta-corta-larga en cada tiempo
        for b in range(4):
            tb = t0 + b * negra
            mezclar(pista, ruido(0.04, 0.18, 0.015, 0.2), tb)
            mezclar(pista, ruido(0.04, 0.14, 0.015, 0.2), tb + negra * 0.25)
            mezclar(pista, ruido(0.16, 0.16, 0.06, 0.3), tb + negra * 0.5)
        # Timbal / caja en el contratiempo (2 y 4)
        for b in (1, 3):
            mezclar(pista, ruido(0.12, 0.35, 0.04, 0.55), t0 + b * negra)
            mezclar(pista, onda("seno", 220, 0.08, 0.3, caida=0.03, slide=-0.4), t0 + b * negra)
        # Bombo
        for b in (0, 2):
            mezclar(pista, onda("seno", 70, 0.15, 0.7, caida=0.05, slide=-0.5), t0 + b * negra)
        # Rasgueo de guitarra chicha en contratiempos (pulso)
        for b in range(4):
            for semi in acordes[raiz]:
                mezclar(pista, onda("pulso", nota(raiz + 12 + semi), corchea * 0.8, 0.07, caida=0.06),
                        t0 + b * negra + corchea)

    # Melodía (guitarra "wah" con vibrato) desde el compás 4
    t = 4 * 4 * negra
    while t < total - 0.1:
        for grado, dur in melodia:
            if t >= total - 0.1:
                break
            d = dur * corchea
            mezclar(pista, onda("cuadrada", nota(69 + grado), d * 0.95, 0.16, caida=0.25, vibrato=6), t)
            mezclar(pista, onda("seno", nota(81 + grado), d * 0.9, 0.05, caida=0.2), t)
            t += d
    guardar(nombre, pista[: int(total * SR)])


# --------------------------------------------------------------------------
# Efectos de sonido
# --------------------------------------------------------------------------
def efectos():
    # Flash de cámara: "¡AMPAY!"
    s = vacio(0.45)
    mezclar(s, ruido(0.08, 0.8, 0.02, 0.0), 0)
    mezclar(s, onda("cuadrada", 1400, 0.05, 0.3, caida=0.02), 0.0)
    mezclar(s, onda("seno", 600, 0.3, 0.5, caida=0.12, slide=1.2), 0.08)
    guardar("ampay.wav", s)

    # Contar chisme (blip ascendente)
    s = vacio(0.25)
    for i, n in enumerate([72, 76, 79]):
        mezclar(s, onda("pulso", nota(n), 0.07, 0.4, caida=0.05), i * 0.06)
    guardar("chisme.wav", s)

    # Vecino se lo creyó (arpegio triunfal + gong)
    s = vacio(0.7)
    for i, n in enumerate([69, 72, 76, 81, 84]):
        mezclar(s, onda("cuadrada", nota(n), 0.12, 0.3, caida=0.08), i * 0.05)
    mezclar(s, onda("seno", nota(57), 0.6, 0.4, caida=0.3, vibrato=5), 0.25)
    guardar("se_lo_creyo.wav", s)

    # Cristian: "te prometo lealtad" (descendente meloso)
    s = vacio(0.6)
    for i, n in enumerate([79, 76, 72, 67]):
        mezclar(s, onda("seno", nota(n), 0.18, 0.4, caida=0.12, vibrato=7), i * 0.12)
    guardar("lealtad.wav", s)

    # Karla: onda expansiva
    s = vacio(0.6)
    mezclar(s, onda("seno", 90, 0.5, 0.9, caida=0.2, slide=-0.6), 0)
    mezclar(s, ruido(0.4, 0.4, 0.15, 0.8), 0)
    guardar("karla.wav", s)

    # Jingle de noticiero "ÚLTIMO MINUTO"
    s = vacio(0.9)
    for i, n in enumerate([76, 76, 83, 81]):
        mezclar(s, onda("cuadrada", nota(n), 0.16 if i < 3 else 0.45, 0.35, caida=0.2), [0, 0.12, 0.24, 0.42][i])
        mezclar(s, onda("cuadrada", nota(n - 12), 0.16 if i < 3 else 0.45, 0.2, caida=0.2), [0, 0.12, 0.24, 0.42][i])
    guardar("noticia.wav", s)

    # Rata therian: chillido
    s = vacio(0.3)
    mezclar(s, onda("sierra", 1800, 0.12, 0.3, caida=0.05, slide=0.6), 0)
    mezclar(s, onda("sierra", 2200, 0.1, 0.3, caida=0.04, slide=-0.3), 0.14)
    guardar("rata.wav", s)

    # Rugido del tigre (ruido filtrado + sierra grave con slide)
    s = vacio(1.6)
    mezclar(s, ruido(1.4, 0.8, 0.6, 0.92), 0)
    mezclar(s, onda("sierra", 95, 1.3, 0.5, caida=0.7, slide=-0.35, vibrato=11), 0)
    mezclar(s, onda("sierra", 140, 1.0, 0.3, caida=0.5, slide=-0.4, vibrato=9), 0.05)
    guardar("rugido.wav", s)

    # Estática de TV (antes de ÚLTIMO MINUTO)
    s = vacio(0.35)
    mezclar(s, ruido(0.33, 0.6, 0.5, 0.1), 0)
    guardar("estatica.wav", s, 0.5)

    # Sirena de la Poli-Botarga
    s = vacio(1.2)
    for k in range(3):
        mezclar(s, onda("cuadrada", 880, 0.18, 0.25, caida=0.3), k * 0.4)
        mezclar(s, onda("cuadrada", 660, 0.18, 0.25, caida=0.3), k * 0.4 + 0.2)
    guardar("sirena.wav", s, 0.6)

    # Cristian saca músculo (whoosh + boing)
    s = vacio(0.6)
    mezclar(s, ruido(0.25, 0.4, 0.1, 0.85), 0)
    mezclar(s, onda("seno", 180, 0.4, 0.6, caida=0.2, slide=1.5, vibrato=9), 0.12)
    guardar("flex.wav", s)

    # Obturador de cámara
    s = vacio(0.25)
    mezclar(s, ruido(0.03, 0.9, 0.01, 0.0), 0)
    mezclar(s, ruido(0.05, 0.7, 0.02, 0.3), 0.08)
    mezclar(s, onda("cuadrada", 2400, 0.02, 0.2, caida=0.01), 0.0)
    guardar("camara.wav", s)

    # Tijera (sala de edición)
    s = vacio(0.3)
    mezclar(s, ruido(0.05, 0.8, 0.015, 0.0), 0)
    mezclar(s, onda("sierra", 3000, 0.04, 0.3, caida=0.02, slide=-0.5), 0.06)
    mezclar(s, ruido(0.05, 0.8, 0.015, 0.0), 0.12)
    guardar("tijera.wav", s)

    # Selección de menú
    s = onda("pulso", nota(84), 0.06, 0.4, caida=0.03)
    guardar("blip.wav", s)

    # Victoria (fanfarria)
    s = vacio(1.8)
    for i, n in enumerate([69, 73, 76, 81]):
        mezclar(s, onda("cuadrada", nota(n), 0.16, 0.3, caida=0.12), i * 0.14)
    for n in (81, 85, 88):
        mezclar(s, onda("cuadrada", nota(n), 1.0, 0.22, caida=0.6, vibrato=5), 0.6)
    guardar("victoria.wav", s)

    # Derrota: trombón triste "wah wah wah waaaah"
    s = vacio(2.4)
    for i, n in enumerate([62, 61, 60]):
        mezclar(s, onda("sierra", nota(n), 0.38, 0.4, caida=0.3), i * 0.45)
    mezclar(s, onda("sierra", nota(59), 1.0, 0.4, caida=0.8, vibrato=5), 1.35)
    guardar("derrota.wav", s)


if __name__ == "__main__":
    import sys
    os.makedirs(SALIDA, exist_ok=True)
    efectos()
    if "--solo-efectos" in sys.argv:
        sys.exit(0)
    cumbia()
    cumbia(bpm=124, compases=16, nombre="cumbia_tension.wav", tension=True)
