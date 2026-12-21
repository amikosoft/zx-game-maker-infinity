# -*- coding: utf-8 -*-
"""Hacer hueco en el tileset: insertar tiles vacios en una posicion y correr los siguientes.

Los tiles se corren solo hasta los primeros n huecos libres que hay despues (sin usar en el mapa, sin
tipo y sin dibujo): esos huecos desaparecen y lo que va detras no se mueve. El orden de los tiles se
mantiene, asi que las zonas que van por orden (items desde la bandera) no cambian.

Lo usa Configurar tiles (TileTypesDialog) para ampliar el rango de un tipo (p. ej. una llave de 1 tile
a 4) por la izquierda o por la derecha. Aqui solo estan los graficos (PNG y .zxp de ZX-Paintbrush); el
mapa, los tipos y los atributos los cambia TmxMap.remapTiles con el mismo desplazamiento.
"""
import os

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage, QPainter

from builder.PngEditor import ALPHA_LIMIT, loadZxp, writeZxp

# los graficos que tienen los tiles en las mismas posiciones que el tileset "tiles" (los que no existan
# en el proyecto se saltan)
TILESET_FILES = ("tiles.zxp", "tiles_dark.zxp", "tiles_ulaplus.zxp", "tiles_dark_ulaplus.zxp",
                 "tiles.png", "darktiles.png", "tiles_ulaplus.png")
EMPTY_ATTR = 0x07          # .zxp: tinta blanca sobre papel negro


def shiftMapping(pos, gaps):
    """Indice viejo -> nuevo al insertar len(gaps) tiles en pos: los tiles desde pos se corren y cada
    hueco (gaps: los primeros libres despues de pos, ordenados) absorbe uno. Los huecos y lo que va
    antes de pos o despues del ultimo hueco quedan igual."""
    n, gapSet = len(gaps), set(gaps)

    def mapping(t):
        if t < pos or t in gapSet or not gaps or t > gaps[-1]:
            return t
        return t + n - sum(1 for g in gaps if g < t)
    return mapping


class TileGraphics:
    """Un fichero de graficos del tileset (PNG o .zxp), con tiles de 8x8 por filas."""

    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path)
        self.zx = path.lower().endswith(".zxp")
        if self.zx:
            self.zxp = loadZxp(path)
            self.image, self.attrs = self.zxp[3], self.zxp[4]
            self.hasAlpha = True
        else:
            loaded = QImage(path)
            if loaded.isNull():
                raise ValueError(path)
            self.hasAlpha = loaded.hasAlphaChannel()
            self.image = loaded.convertToFormat(QImage.Format.Format_ARGB32)
            self.attrs = None
        self.columns = self.image.width() // 8
        self.capacity = self.columns * (self.image.height() // 8)

    def rect(self, tid):
        return QRect((tid % self.columns) * 8, (tid // self.columns) * 8, 8, 8)

    def isEmpty(self, tid):
        """Sin nada que se vea: en .zxp sin tinta y con papel negro; en PNG transparente o todo negro."""
        if tid >= self.capacity:
            return True
        r = self.rect(tid)
        pixels = [self.image.pixel(x, y) for y in range(r.y(), r.y() + 8) for x in range(r.x(), r.x() + 8)]
        if self.zx:
            attr = self.attrs.pixel(tid % self.columns, tid // self.columns) & 0xFF
            return all((p >> 24) < ALPHA_LIMIT for p in pixels) and (attr >> 3) & 7 == 0
        return all((p >> 24) < ALPHA_LIMIT or (p & 0xFFFFFF) == 0 for p in pixels)

    def lost(self, pos, gaps, mapping):
        """Tiles con dibujo que se saldrian del fichero (si tiene menos tiles que el tileset)."""
        end = gaps[-1] if gaps else pos
        return [t for t in range(pos, min(end + 1, self.capacity))
                if t not in gaps and mapping(t) >= self.capacity and not self.isEmpty(t)]

    def shift(self, pos, gaps, mapping):
        """Corre los tiles de pos al ultimo hueco segun mapping y deja vacios los insertados."""
        if pos >= self.capacity or not gaps:
            return
        end = min(gaps[-1], self.capacity - 1)
        source, oldAttrs = self.image.copy(), self.attrs.copy() if self.zx else None
        cell = lambda t: (t % self.columns, t // self.columns)
        empty = QColor(0, 0, 0, 0) if self.hasAlpha else QColor(0, 0, 0)
        p = QPainter(self.image)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        for t in range(pos, end + 1):
            p.fillRect(self.rect(t), empty)
            if self.zx:
                self.attrs.setPixel(*cell(t), 0xFF000000 | EMPTY_ATTR)
        for t in range(pos, end + 1):
            if t in gaps or mapping(t) >= self.capacity:
                continue
            p.drawImage(self.rect(mapping(t)), source, self.rect(t))
            if self.zx:
                self.attrs.setPixel(*cell(mapping(t)), oldAttrs.pixel(*cell(t)))
        p.end()

    def permute(self, mapping, tids):
        """Mueve cada tile de tids a mapping(tile) (una permutacion: ningun dibujo se pierde)."""
        source, oldAttrs = self.image.copy(), self.attrs.copy() if self.zx else None
        p = QPainter(self.image)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        for t in tids:
            to = mapping(t)
            if t >= self.capacity or to >= self.capacity:
                continue
            p.drawImage(self.rect(to), source, self.rect(t))
            if self.zx:
                self.attrs.setPixel(to % self.columns, to // self.columns,
                                    oldAttrs.pixel(t % self.columns, t // self.columns))
        p.end()

    def clear(self, tids):
        """Borra esos tiles (quedan vacios)."""
        empty = QColor(0, 0, 0, 0) if self.hasAlpha else QColor(0, 0, 0)
        p = QPainter(self.image)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        for t in tids:
            if t < self.capacity:
                p.fillRect(self.rect(t), empty)
                if self.zx:
                    self.attrs.setPixel(t % self.columns, t // self.columns, 0xFF000000 | EMPTY_ATTR)
        p.end()

    def save(self):
        if self.zx:
            writeZxp(self.path, self.zxp, self.image, self.attrs)
            return
        image = self.image if self.hasAlpha else self.image.convertToFormat(QImage.Format.Format_RGB888)
        if not image.save(self.path, "PNG"):
            raise OSError(self.path)


def loadTilesetGraphics(folder):
    """Los graficos del tileset que hay en la carpeta del mapa."""
    found = []
    for name in TILESET_FILES:
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            found.append(TileGraphics(path))
    return found
