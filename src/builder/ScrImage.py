# -*- coding: utf-8 -*-
"""Decodifica una pantalla .scr de ZX Spectrum (6912 bytes: bitmap 6144 + atributos 768) a RGB 256x192.

Colores como en zxlib.py (normal #D7, brillante #FF). El parpadeo (flash) no se simula: se muestra
la pantalla sin invertir.
"""
SCR_SIZE = 6912
WIDTH = 256
HEIGHT = 192
ATTR_OFFSET = 6144
_NORMAL = 0xD7
_BRIGHT = 0xFF


def _color(index, bright):
    level = _BRIGHT if bright else _NORMAL
    return ((index >> 1 & 1) * level, (index >> 2 & 1) * level, (index & 1) * level)


def decodeScr(data):
    """Bytes RGB (256x192x3) de una pantalla .scr, o None si el tamano no es valido."""
    if len(data) != SCR_SIZE:
        return None
    rgb = bytearray(WIDTH * HEIGHT * 3)
    for y in range(HEIGHT):
        bitmapRow = ((y & 0xC0) << 5) | ((y & 0x07) << 8) | ((y & 0x38) << 2)
        attrRow = ATTR_OFFSET + (y // 8) * 32
        for col in range(32):
            attr = data[attrRow + col]
            bright = (attr >> 6) & 1
            ink = _color(attr & 7, bright)
            paper = _color((attr >> 3) & 7, bright)
            byte = data[bitmapRow + col]
            base = (y * WIDTH + col * 8) * 3
            for bit in range(8):
                color = ink if (byte >> (7 - bit)) & 1 else paper
                rgb[base + bit * 3:base + bit * 3 + 3] = bytes(color)
    return bytes(rgb)


def loadScrRgb(path):
    """Bytes RGB de un fichero .scr, o None si no existe o no es valido."""
    try:
        with open(path, "rb") as f:
            return decodeScr(f.read())
    except OSError:
        return None
