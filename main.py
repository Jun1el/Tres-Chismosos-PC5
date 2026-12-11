"""
TRES CHISMOSOS HACEN UN TIGRE
Videojuego en PyGame inspirado en el proverbio chino "Tres personas hacen un tigre" (三人成虎):
una mentira repetida por suficientes personas termina pareciendo verdad.

Ejecutar:  python main.py
"""
import os
import sys

import pygame

from juego import config as C
from juego import recursos as R
from juego.app import App


def main():
    os.environ.setdefault("SDL_HINT_RENDER_SCALE_QUALITY", "0")  # escalado nítido (pixel art)
    pygame.init()
    R.iniciar_audio()
    pantalla = pygame.display.set_mode((C.ANCHO, C.ALTO), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption(C.TITULO)
    App(pantalla).bucle()
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
