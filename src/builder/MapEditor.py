# -*- coding: utf-8 -*-
"""Editor de mapa sobre projects/<proyecto>/assets/map/maps.tmx.

- Pantallas: cada chunk del mapa (30x19 tiles) es una pantalla. El lienzo muestra la pantalla
  completa del Spectrum (32x24 caracteres) con el fondo real del juego (hud.scr o hud2.scr) y la
  zona de juego colocada segun layoutSkipWidth / layoutSkipHeight.
- Modo TILES: pinta tiles (tiles o tiles oscuros) con la paleta. Boton izquierdo pinta, derecho borra.
- Modo OBJETOS: coloca sprites (sprites o sprites alt) y selecciona, mueve y borra objetos.
  El panel de la derecha edita el objeto seleccionado, o los atributos de la pantalla.
- Rejilla de caracteres (8x8) sobre toda la pantalla, activable.
- Deshacer (Ctrl+Z) y guardar (Ctrl+S). Guardar escribe maps.tmx tal como lo deja Tiled.
"""
import copy
import os
import re
import xml.etree.ElementTree as ET

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QImage, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (QAbstractItemView, QMessageBox, QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFrame, QGridLayout, QHBoxLayout,
                               QHeaderView, QLineEdit, QScrollArea, QSpinBox, QTabWidget, QTableWidget, QTableWidgetItem,
                               QSizePolicy, QVBoxLayout, QMenu, QWidget)

from builder.GameAttributes import getGameAttribute
from builder.PropertyCatalog import ENUM_VALUES, categoryOf, knownProperties
from builder.helper import MAPS_FILE, SCREENS_FOLDER
from builder.QtUi import EditorPage, askYesNoCancel, button, colors, confirm, error, floatingPanel, label, separator, warning
from builder.ScrImage import HEIGHT as SCR_H, WIDTH as SCR_W, loadScrRgb
from builder.TmxMap import EMPTY_TILE, FLIP_MASK, SCREEN_ATTRIBUTES, TILE, TmxError, TmxMap

TEXTS = {
    "es": {
        "grid_size": "{cols} × {rows} pantallas",
        "other_prop": "Otra propiedad…",
        "confirm_sprite": "¿Borrar este sprite?",
        "confirm_sprite_refs": "¿Borrar este sprite y sus {n} punto(s) referenciado(s)?",
        "copied": "Sprite copiado (con su punto referenciado). Ctrl+V lo pega.",
        "add_point": "+ Punto referenciado", "remove_point": "− Punto referenciado",
        "stack": "Objetos en esta posición:",
        "cell_title": "Celda ({x}, {y})",
        "tab_screen": "Pantalla", "tab_objects": "Objetos", "tab_tiles": "Tiles",
        "help_screen": "Pulsa un objeto para ver sus propiedades. Las propiedades de la pantalla están aquí.",
        "resize_btn": "TAMAÑO…", "resize_title": "Tamaño de la rejilla",
        "resize_cols": "Columnas", "resize_rows": "Filas",
        "resize_hint": "Las filas se añaden o quitan abajo y las columnas a la derecha.",
        "resize_confirm": "La rejilla pasará de {oldCols} × {oldRows} a {newCols} × {newRows} pantallas. Se añadirán {added} pantalla(s) y se borrarán {screens} pantalla(s) con {objs} objeto(s). ¿Aplicar?",
        "resized": "Rejilla: {cols} × {rows} pantallas.",
        "not_full": "La rejilla no es rectangular: no se pueden añadir ni quitar filas o columnas.",
        "refuse_player": "El personaje está en las pantallas que quieres quitar.",
        "refuse_teleport": "Hay teletransportes que apuntan a esas pantallas. Cámbialos antes.",
        "refuse_enemy": "Hay enemigos cuyo recorrido está en esas pantallas. Bórralos o muévelos antes.",
        "overview": "MAPA COMPLETO", "overview_tip": "Ver todas las pantallas. Pulsa una para editarla.",
        "title": "Editor de mapa (beta)",
        "badge": "BETA · SOLO LECTURA",
        "readonly": "Solo lectura: los cambios no se guardan.",
        "badge_edit": "BETA · EDICIÓN", "unlock": "Desbloquear edición", "lock": "Bloquear edición",
        "unlock_ask": "Al desbloquear podrás modificar el mapa y guardarlo en maps.tmx. ¿Desbloquear?",
        "unlock_remember": "No volver a preguntar",
        "lock_dirty": "Hay cambios sin guardar: guárdalos o deshaz los cambios antes de bloquear.",
        "unlocked": "Edición desbloqueada: los cambios se guardan en maps.tmx.",
        "help_tiles": "Pinta con el botón izquierdo (arrastrando) y borra con el derecho. Elige el tile en la paleta.",
        "help_objects": "Clic izquierdo: selecciona un objeto, o coloca el sprite elegido en la paleta. Arrastra para "
                        "mover (ajuste de 8 px). Clic derecho: borra el objeto.",
        "screens": "PANTALLAS", "palette": "PALETA",
        "sets": {"tiles": "Tiles", "dark tileset": "Tiles oscuros", "sprites": "Sprites", "sprites alt": "Sprites alt"},
        "grid": "REJILLA", "grid_tip": "Rejilla de caracteres (8x8) de la pantalla del Spectrum",
        "panel_none": "Pulsa un objeto o una pantalla para ver sus datos.",
        "screen_title": "Pantalla {n} · {title}",
        "object_title": "Objeto {name} · {kind}",
        "kind_tile": "gid {gid}", "kind_marker": "punto {type}",
        "props": "Propiedades", "key": "Clave", "type": "Tipo", "value": "Valor",
        "add_prop": "+ PROPIEDAD", "remove_prop": "− PROPIEDAD", "apply": "APLICAR", "delete": "BORRAR OBJETO",
        "create_attrs": "CREAR ATRIBUTOS DE PANTALLA", "name": "Nombre:", "x": "X:", "y": "Y:",
        "undo": "DESHACER", "save": "GUARDAR",
        "saved": "Guardado en maps.tmx", "applied": "Cambios aplicados (pendientes de guardar)",
        "undone": "Deshecho", "nothing_undo": "Nada que deshacer",
        "unsaved": "Hay cambios sin guardar. ¿Guardarlos antes de salir?",
        "bad_name": "Hay una propiedad sin nombre o repetida.",
        "bad_value": "El valor de '{name}' debe ser {type}.", "bool": "true o false", "int": "un número entero", "color": "un color #AARRGGBB", "object": "un id de objeto (entero)",
        "float": "un número", "no_tile": "Elige un tile en la paleta.", "no_sprite": "Elige un sprite en la paleta.",
        "error_load": "No se pudo leer maps.tmx: {error}", "error_save": "No se pudo guardar: {error}",
        "status": "Pantalla {n} · {w}x{h} tiles en ({sx},{sy}) · {objs} objetos",
        "overflow": "La zona de juego no cabe en 32x24 caracteres: el juego no compilará.",
        "empty": "—",
    },
    "en": {
        "grid_size": "{cols} × {rows} screens",
        "other_prop": "Other property…",
        "confirm_sprite": "Delete this sprite?",
        "confirm_sprite_refs": "Delete this sprite and its {n} referenced point(s)?",
        "copied": "Sprite copied (with its referenced point). Ctrl+V pastes it.",
        "add_point": "+ Referenced point", "remove_point": "− Referenced point",
        "stack": "Objects at this position:",
        "cell_title": "Cell ({x}, {y})",
        "tab_screen": "Screen", "tab_objects": "Objects", "tab_tiles": "Tiles",
        "help_screen": "Click an object to see its properties. The screen properties are here.",
        "resize_btn": "SIZE…", "resize_title": "Grid size",
        "resize_cols": "Columns", "resize_rows": "Rows",
        "resize_hint": "Rows are added or removed at the bottom and columns on the right.",
        "resize_confirm": "The grid will change from {oldCols} × {oldRows} to {newCols} × {newRows} screens. {added} screen(s) will be added and {screens} screen(s) with {objs} object(s) will be deleted. Apply?",
        "resized": "Grid: {cols} × {rows} screens.",
        "not_full": "The grid is not rectangular: rows or columns cannot be added or removed.",
        "refuse_player": "The character is in the screens you want to remove.",
        "refuse_teleport": "Some teleports point to those screens. Change them first.",
        "refuse_enemy": "Some enemies have their path in those screens. Delete or move them first.",
        "overview": "FULL MAP", "overview_tip": "See all screens. Click one to edit it.",
        "title": "Map editor (beta)",
        "badge": "BETA · READ-ONLY",
        "readonly": "Read-only: changes are not saved.",
        "badge_edit": "BETA · EDITING", "unlock": "Unlock editing", "lock": "Lock editing",
        "unlock_ask": "Unlocking lets you change the map and save it to maps.tmx. Unlock?",
        "unlock_remember": "Do not ask again",
        "lock_dirty": "There are unsaved changes: save them or undo them before locking.",
        "unlocked": "Editing unlocked: changes are saved to maps.tmx.",
        "help_tiles": "Paint with the left button (drag) and erase with the right one. Pick the tile in the palette.",
        "help_objects": "Left click: select an object, or place the sprite picked in the palette. Drag to move it "
                        "(snaps to 8 px). Right click: delete the object.",
        "screens": "SCREENS", "palette": "PALETTE",
        "sets": {"tiles": "Tiles", "dark tileset": "Dark tiles", "sprites": "Sprites", "sprites alt": "Alt sprites"},
        "grid": "GRID", "grid_tip": "Character grid (8x8) of the Spectrum screen",
        "panel_none": "Click an object or a screen to see its data.",
        "screen_title": "Screen {n} · {title}",
        "object_title": "Object {name} · {kind}",
        "kind_tile": "gid {gid}", "kind_marker": "point {type}",
        "props": "Properties", "key": "Key", "type": "Type", "value": "Value",
        "add_prop": "+ PROPERTY", "remove_prop": "− PROPERTY", "apply": "APPLY", "delete": "DELETE OBJECT",
        "create_attrs": "CREATE SCREEN ATTRIBUTES", "name": "Name:", "x": "X:", "y": "Y:",
        "undo": "UNDO", "save": "SAVE",
        "saved": "Saved to maps.tmx", "applied": "Changes applied (not saved yet)",
        "undone": "Undone", "nothing_undo": "Nothing to undo",
        "unsaved": "There are unsaved changes. Save them before leaving?",
        "bad_name": "A property has no name or is repeated.",
        "bad_value": "The value of '{name}' must be {type}.", "bool": "true or false", "int": "an integer", "color": "a color #AARRGGBB", "object": "an object id (integer)",
        "float": "a number", "no_tile": "Pick a tile in the palette.", "no_sprite": "Pick a sprite in the palette.",
        "error_load": "Could not read maps.tmx: {error}", "error_save": "Could not save: {error}",
        "status": "Screen {n} · {w}x{h} tiles at ({sx},{sy}) · {objs} objects",
        "overflow": "The play area does not fit in 32x24 characters: the game will not build.",
        "empty": "—",
    },
}

ZOOM = 2                       # pixeles de pantalla por pixel del mapa
CHARS_W, CHARS_H = 32, 24      # pantalla del Spectrum en caracteres
# Conjuntos de la paleta: los de tiles pintan el mapa; los de sprites colocan objetos
TILED_TYPES = ("string", "int", "float", "bool", "color", "file", "object")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{8}$")
TILE_SET_NAMES = ("tiles", "dark tileset")       # pestaña TILES
OBJECT_SET_NAMES = ("sprites", "sprites alt")    # pestaña OBJETOS
SNAP = 8                       # rejilla al mover objetos
# Beta: el editor solo muestra el mapa (seleccionar y navegar). No modifica ni guarda maps.tmx.
# Ponlo a False para permitir editar y guardar.
READ_ONLY = True
INT_RE = re.compile(r"^-?\d+$")


class TilePalette(QWidget):
    """Tileset completo: al pulsar un tile emite su indice dentro del tileset."""
    picked = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.image = None
        self.tw = self.th = TILE
        self.columns = 1
        self.count = 0
        self.selected = -1

    def setSet(self, image, ts):
        self.image = image
        self.tw, self.th = ts.tileWidth, ts.tileHeight
        self.columns = ts.columns
        self.count = ts.tilecount
        rows = (self.count + self.columns - 1) // self.columns
        self.setFixedSize(self.columns * self.tw * ZOOM, rows * self.th * ZOOM)
        self.update()

    def setSelected(self, index):
        self.selected = index
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#000000"))
        if self.image is not None and not self.image.isNull():
            for i in range(self.count):
                col, row = i % self.columns, i // self.columns
                dst = QRectF(col * self.tw * ZOOM, row * self.th * ZOOM, self.tw * ZOOM, self.th * ZOOM)
                src = QRectF(col * self.tw, row * self.th, self.tw, self.th)
                p.drawImage(dst, self.image, src)
        if 0 <= self.selected < self.count:
            col, row = self.selected % self.columns, self.selected // self.columns
            p.setPen(QPen(QColor(colors()["accent"]), 2))
            p.drawRect(QRectF(col * self.tw * ZOOM + 1, row * self.th * ZOOM + 1,
                              self.tw * ZOOM - 2, self.th * ZOOM - 2))
        p.end()

    def mousePressEvent(self, event):
        if self.image is None or event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position()
        col = int(pos.x() // (self.tw * ZOOM))
        row = int(pos.y() // (self.th * ZOOM))
        index = row * self.columns + col
        if 0 <= col < self.columns and 0 <= index < self.count:
            self.selected = index
            self.update()
            self.picked.emit(index)


class MapCanvas(QWidget):
    """Lienzo: la pantalla actual del Spectrum (32x24 caracteres) o, en modo mapa completo, todas las
    pantallas en su rejilla. Todo se dibuja en coordenadas del Spectrum (caracteres de 8 px);
    toCanvas/toMap convierten entre pixeles del mapa (los de maps.tmx) y pixeles del lienzo."""

    GAP = 12                  # separacion entre pantallas en el mapa completo

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.zoom = ZOOM
        self.layout = []      # mapa completo: (pantalla, x, y) en pixeles del lienzo
        self.setFixedSize(round(CHARS_W * TILE * ZOOM), round(CHARS_H * TILE * ZOOM))

    def fit(self, width, height):
        """Ajusta el zoom y el tamano del lienzo al area disponible (manteniendo la proporcion)."""
        ed = self.editor
        if ed.tmx is None:
            return
        if ed.overview:
            xs, ys = ed.tmx.grid()
            cols, rows, gap = len(xs), len(ys), self.GAP
            zoom = max(0.05, min((width - gap * (cols + 1)) / (cols * CHARS_W * TILE),
                                 (height - gap * (rows + 1)) / (rows * CHARS_H * TILE)))
            cellW, cellH = CHARS_W * TILE * zoom, CHARS_H * TILE * zoom
            x0 = (width - (cols * cellW + (cols - 1) * gap)) / 2
            y0 = (height - (rows * cellH + (rows - 1) * gap)) / 2
            self.layout = [(key, x0 + xs.index(key[0]) * (cellW + gap), y0 + ys.index(key[1]) * (cellH + gap))
                           for key in ed.tmx.chunkKeys()]
            self.zoom = zoom
            self.setFixedSize(max(1, width), max(1, height))
        else:
            self.layout = []
            self.zoom = max(0.25, min(width / (CHARS_W * TILE), height / (CHARS_H * TILE)))
            self.setFixedSize(round(CHARS_W * TILE * self.zoom), round(CHARS_H * TILE * self.zoom))
        self.update()

    def toCanvas(self, x, y, key, ox, oy, z):
        sw, sh = self.editor.skip
        return (ox + (x - key[0] * TILE + sw * TILE) * z, oy + (y - key[1] * TILE + sh * TILE) * z)

    def toMap(self, cx, cy):
        ed = self.editor
        sw, sh = ed.skip
        return (cx / self.zoom + ed.key[0] * TILE - sw * TILE, cy / self.zoom + ed.key[1] * TILE - sh * TILE)

    def screenAt(self, cx, cy):
        """Pantalla del mapa completo bajo el punto, o None."""
        size = CHARS_W * TILE * self.zoom, CHARS_H * TILE * self.zoom
        for key, x, y in self.layout:
            if x <= cx < x + size[0] and y <= cy < y + size[1]:
                return key
        return None

    def mousePressEvent(self, event):
        ed = self.editor
        if ed.key is None:
            return
        pos = event.position()
        if ed.overview:
            key = self.screenAt(pos.x(), pos.y())
            if key is not None:
                ed.pickFromOverview(key)
            return
        ed.onPress(*self.toMap(pos.x(), pos.y()), event.button())

    def mouseMoveEvent(self, event):
        if self.editor.key is not None and not self.editor.overview:
            self.editor.onMove(*self.toMap(event.position().x(), event.position().y()))

    def mouseReleaseEvent(self, _event):
        if self.editor.key is not None and not self.editor.overview:
            self.editor.onRelease()

    def paintEvent(self, _event):
        ed = self.editor
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#000000"))
        if ed.tmx is None or ed.key is None:
            p.end()
            return
        if ed.overview:
            for key, x, y in self.layout:
                self._paintScreen(p, key, x, y, self.zoom, grid=False)
                self._paintNumber(p, key, x, y, current=(key == ed.key))
        else:
            self._paintScreen(p, ed.key, 0, 0, self.zoom, grid=ed.gridOn, selected=True)
        p.end()

    def _paintScreen(self, p, key, ox, oy, z, grid, selected=False):
        ed, tmx, c = self.editor, self.editor.tmx, colors()
        sw, sh = ed.skip
        cell = TILE * z
        background = ed.background(key)
        if background is not None:
            p.drawImage(QRectF(ox, oy, CHARS_W * cell, CHARS_H * cell), background)

        w, h = tmx.chunkSize(key)
        playX, playY = ox + sw * cell, oy + sh * cell
        p.fillRect(QRectF(playX, playY, w * cell, h * cell), QColor("#000000"))
        for row in range(h):
            for col in range(w):
                gid = tmx.getTile(key, col, row) & FLIP_MASK
                if gid:
                    self._drawGid(p, gid, QRectF(playX + col * cell, playY + row * cell, cell, cell))

        if grid:
            p.setPen(QPen(QColor(255, 255, 255, 46), 1))
            for col in range(CHARS_W + 1):
                p.drawLine(ox + col * cell, oy, ox + col * cell, oy + CHARS_H * cell)
            for row in range(CHARS_H + 1):
                p.drawLine(ox, oy + row * cell, ox + CHARS_W * cell, oy + row * cell)
        p.setPen(QPen(QColor(c["accent"]), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(playX - 1, playY - 1, w * cell + 2, h * cell + 2))

        for _group, obj in tmx.objectsIn(key):
            self._drawObject(p, obj, key, ox, oy, z)
            if self._enemyId(obj) is not None:
                self._paintEnemyRange(p, obj, key, ox, oy, z)
        if selected and ed.target is not None:
            x0, y0, rw, rh = self._rectOf(ed.target)
            cx, cy = self.toCanvas(x0, y0, key, ox, oy, z)
            p.setPen(QPen(QColor(c["warn"]), 2))
            p.drawRect(QRectF(cx - 1, cy - 1, rw * z + 2, rh * z + 2))

    def _paintEnemyRange(self, p, point, key, ox, oy, z):
        """Punto E: solo el area que recorre el enemigo enlazado (entre su posicion y el punto)."""
        c = colors()
        enemy = self.editor.tmx.objectById(self._enemyId(point))
        if enemy is None:
            return
        ex, ey, ew, eh = self._rectOf(enemy)
        px, py = float(point.get("x", "0")), float(point.get("y", "0"))
        left, top = min(ex, px), min(ey, py)
        right, bottom = max(ex, px) + ew, max(ey, py) + eh
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(c["warn"]), 2))
        p.drawRect(QRectF(*self._canvasRect(left, top, right - left, bottom - top, key, ox, oy, z)))

    def _enemyId(self, obj):
        """Id del enemigo que enlaza un punto E (propiedad 'enemy'), o None."""
        for prop in obj.findall("properties/property"):
            if prop.get("name") == "enemy":
                return prop.get("value")
        return None

    def _canvasRect(self, x, y, w, h, key, ox, oy, z):
        cx, cy = self.toCanvas(x, y, key, ox, oy, z)
        return cx, cy, w * z, h * z

    def _paintNumber(self, p, key, ox, oy, current):
        c = colors()
        label_rect = QRectF(ox + 4, oy + 4, 34, 18)
        p.fillRect(label_rect, QColor(0, 0, 0, 215))
        p.setPen(QPen(QColor(c["accent"] if current else "#ffffff"), 2 if current else 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(label_rect)
        p.setPen(QColor("#ffffff"))
        p.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, str(self.editor.screenNumber(key)))

    def _drawGid(self, p, gid, dst):
        ts = self.editor.tmx.tilesetOf(gid)
        image = self.editor.image(ts) if ts else None
        if image is None or image.isNull():
            p.fillRect(dst, QColor(255, 0, 255))
            return
        index = ts.index(gid)
        col, row = index % ts.columns, index // ts.columns
        src = QRectF(col * ts.tileWidth, row * ts.tileHeight, ts.tileWidth, ts.tileHeight)
        p.drawImage(dst, image, src)

    def _drawObject(self, p, obj, key, ox, oy, z):
        c = colors()
        x0, y0, rw, rh = self._rectOf(obj)
        cx, cy = self.toCanvas(x0, y0, key, ox, oy, z)
        dst = QRectF(cx, cy, rw * z, rh * z)
        gid = obj.get("gid")
        if gid is not None:
            self._drawGid(p, int(gid) & FLIP_MASK, dst)
            return
        if obj.get("type") == "text":
            fill = QColor(c["warn"])
            fill.setAlpha(110)
            p.fillRect(dst, fill)
            p.setPen(QPen(QColor(c["warn"]), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(dst)
            return
        letter, role = "•", "muted"
        if obj.get("type") == SCREEN_ATTRIBUTES:
            letter, role = "A", "accent"
        elif obj.get("type") == "text":
            letter, role = "T", "warn"
        elif any(prop.get("name") == "enemy" for prop in obj.findall("properties/property")):
            letter, role = "E", "error"
        color = QColor(c[{"accent": "accent", "warn": "warn", "error": "danger", "muted": "muted"}[role]])
        p.fillRect(dst, color)
        p.setPen(QColor("#000000"))
        p.drawText(dst, Qt.AlignmentFlag.AlignCenter, letter)

    def _rectOf(self, obj):
        """Rectangulo del objeto en pixeles del mapa: sprites por su tamano (origen arriba a la izquierda),
        puntos como un cuadrado de 8 px centrado en su posicion."""
        x, y = float(obj.get("x", "0")), float(obj.get("y", "0"))
        if obj.get("gid") is not None:
            return x, y, int(float(obj.get("width", "16"))), int(float(obj.get("height", "16")))
        if obj.get("type") == "text":
            # el juego activa el texto con el tile que contiene el punto: celda 8x8 alineada
            return (x // TILE) * TILE, (y // TILE) * TILE, TILE, TILE
        if self._enemyId(obj) is not None:
            # punto referenciado de un enemigo: se pinta con un ajuste de +1 en x e y
            return x - TILE // 2 + 1, y - TILE // 2 + 1, TILE, TILE
        return x - TILE // 2, y - TILE // 2, TILE, TILE


class FitScrollArea(QScrollArea):
    """Area con el lienzo: avisa del tamano disponible para ajustar la pantalla."""

    def __init__(self, onResize):
        super().__init__()
        self._onResize = onResize

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._onResize(self.viewport().width(), self.viewport().height())


class GridSizeDialog(QDialog):
    """Popup para fijar columnas y filas de la rejilla de pantallas."""
    MAX = 64

    def __init__(self, parent, texts, cols, rows):
        super().__init__(parent)
        self.setWindowTitle(texts["resize_title"])
        layout = QVBoxLayout(self)
        layout.addWidget(label(texts["resize_hint"], "muted", wrap=True))
        grid = QGridLayout()
        self.colsSpin = QSpinBox()
        self.colsSpin.setRange(1, self.MAX)
        self.colsSpin.setValue(cols)
        self.rowsSpin = QSpinBox()
        self.rowsSpin.setRange(1, self.MAX)
        self.rowsSpin.setValue(rows)
        grid.addWidget(label(texts["resize_cols"]), 0, 0)
        grid.addWidget(self.colsSpin, 0, 1)
        grid.addWidget(label(texts["resize_rows"]), 1, 0)
        grid.addWidget(self.rowsSpin, 1, 1)
        layout.addLayout(grid)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self):
        return self.colsSpin.value(), self.rowsSpin.value()


class MapEditor(EditorPage):
    def __init__(self, app, parent=None):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"], parent)
        self.tmx = None
        self.key = None
        self.readOnly = READ_ONLY     # se puede desbloquear desde la cabecera
        self.mode = "tiles"
        self.target = None            # objeto (o atributos de pantalla) que edita el panel
        self.cell = None              # celda (ax, ay) seleccionada en la pestaña Tiles
        self.clipboard = None         # (sprite, puntos referenciados) copiados con Ctrl+C
        self.lastPoint = None         # ultimo clic en la pestaña Objetos: donde se pega
        self.selectedGid = {"tiles": None, "objects": None}
        self.stroke = None
        self.gridOn = True
        self.overview = False
        self._viewport = (760, 700)
        self._images = {}
        self._backgrounds = {}
        try:
            self.tmx = TmxMap(MAPS_FILE)
        except (OSError, TmxError, ET.ParseError) as e:
            self.body.addWidget(label(self.texts["error_load"].format(error=e), "error", wrap=True))
            return
        self._buildUi()
        self.setScreen(self.tmx.chunkKeys()[0])
        self.saveBtn = self.addFooterButton(self.texts["save"], "primary", self.save)
        self.undoBtn = self.addFooterButton(self.texts["undo"], None, self.undo, left=True)
        self.screenPrevBtn = self.addFooterButton("◀", None, lambda: self.stepScreen(-1), left=True)
        self.footerLeft.addWidget(self.screenCombo)
        self.screenNextBtn = self.addFooterButton("▶", None, lambda: self.stepScreen(1), left=True)
        for sequence, action in (("Ctrl+Z", self.undo), ("Ctrl+S", self.save),
                                 ("Ctrl+C", self.copySprite), ("Ctrl+V", self.pasteSprite)):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(action)
        self.setReadOnly(self.readOnly)

    # ------------------------------------------------------------------ interfaz

    def _buildUi(self):
        self.badgeLabel = label("", "warn")
        self.headerLayout.insertWidget(1, self.badgeLabel)
        self.headerLayout.addWidget(self._screenCombo())
        gridCheck = QCheckBox(self.texts["grid"])
        gridCheck.setChecked(self.gridOn)
        gridCheck.setToolTip(self.texts["grid_tip"])
        gridCheck.toggled.connect(self.setGrid)
        self.headerLayout.addWidget(gridCheck)
        self.overviewBox = QCheckBox(self.texts["overview"])
        self.overviewBox.setToolTip(self.texts["overview_tip"])
        self.overviewBox.toggled.connect(self.setOverview)
        self.headerLayout.addWidget(self.overviewBox)
        self.lockBtn = button("", None, self.toggleReadOnly)
        self.headerLayout.addWidget(self.lockBtn)

        columns = QHBoxLayout()
        columns.setSpacing(14)

        # izquierda: la pantalla actual
        self.canvas = MapCanvas(self)
        canvasScroll = FitScrollArea(self.fitCanvas)
        canvasScroll.setWidget(self.canvas)
        canvasScroll.setWidgetResizable(False)
        canvasScroll.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        columns.addWidget(canvasScroll, 1)

        # derecha: un panel flotante con tres pestañas. Las propiedades y la paleta se
        # colocan en la pestaña activa (una sola instancia de cada una).
        panel = floatingPanel(QFrame())
        panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        sideLayout = QVBoxLayout(panel)
        sideLayout.setContentsMargins(14, 12, 14, 14)
        sideLayout.setSpacing(8)
        self.propsBox = self._propertiesTab()
        self.paletteBox = self._paletteTab()
        self.sep = separator()
        self.tabs = QTabWidget()
        self.pageLayouts = []
        for name in ("tab_screen", "tab_objects", "tab_tiles"):
            page = QWidget()
            layout = QVBoxLayout(page)
            layout.setContentsMargins(0, 8, 0, 0)
            layout.setSpacing(8)
            self.pageLayouts.append(layout)
            self.tabs.addTab(page, self.texts[name])
        self.tabs.setCurrentIndex(2)          # al abrir, la pestaña TILES (modo por defecto)
        self.tabs.currentChanged.connect(self.onTabChanged)
        sideLayout.addWidget(self.tabs, 1)
        self.onTabChanged(self.tabs.currentIndex())

        sideScroll = QScrollArea()
        sideScroll.setWidget(panel)
        sideScroll.setWidgetResizable(True)
        sideScroll.setFrameShape(QFrame.Shape.NoFrame)
        sideScroll.setFixedWidth(380)
        sideScroll.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        columns.addWidget(sideScroll)

        self.body.addLayout(columns, 1)

    def setReadOnly(self, on):
        """Bloquea o desbloquea la edicion: botones, campos de propiedades y la insignia de cabecera."""
        self.readOnly = on
        t = self.texts
        for btn in [self.resizeBtn, self.addPropBtn, self.removePropBtn, self.createAttrsBtn,
                                       self.applyBtn, self.deleteBtn]:
            btn.setEnabled(not on)
        for widget in (self.nameEdit, self.xSpin, self.ySpin):
            widget.setReadOnly(on)
        self.propTable.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers if on else
                                       QAbstractItemView.EditTrigger.DoubleClicked |
                                       QAbstractItemView.EditTrigger.EditKeyPressed)
        self.badgeLabel.setText(t["badge"] if on else t["badge_edit"])
        self.lockBtn.setText(t["unlock"] if on else t["lock"])
        self.saveBtn.setVisible(not on)
        self.undoBtn.setVisible(not on)
        if on:
            self.setStatus(t["readonly"], "warn")
        if self.key is not None:
            self.refreshPanel()

    def unlockRemembered(self):
        """True si el usuario marco "No volver a preguntar" al desbloquear (ajuste guardado en el equipo)."""
        return QSettings("zx-infinity", "map_editor").value("unlock_remembered", False, type=bool)

    def toggleReadOnly(self):
        if self.readOnly:
            if not self.unlockRemembered():
                box = QMessageBox(QMessageBox.Icon.Warning, self.texts["title"], self.texts["unlock_ask"],
                                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, self)
                box.setDefaultButton(QMessageBox.StandardButton.No)
                remember = QCheckBox(self.texts["unlock_remember"])
                box.setCheckBox(remember)
                if box.exec() != QMessageBox.StandardButton.Yes:
                    return
                if remember.isChecked():
                    QSettings("zx-infinity", "map_editor").setValue("unlock_remembered", True)
            self.setReadOnly(False)
            self.setStatus(self.texts["unlocked"], "ok")
        else:
            if self.tmx is not None and self.tmx.dirty:
                warning(self, self.texts["title"], self.texts["lock_dirty"])
                return
            self.setReadOnly(True)

    def _screenCombo(self):
        """Listado de pantallas (cabecera) y controles para anadir o quitar filas y columnas."""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.screenCombo = QComboBox()
        self.screenCombo.setMinimumWidth(200)
        self.screenCombo.currentIndexChanged.connect(self.onScreenPicked)   # se coloca en la barra inferior
        self.gridLabel = label("", "muted")
        layout.addWidget(self.gridLabel)
        self.resizeBtn = button(self.texts["resize_btn"], None, self.resizeGrid)
        layout.addWidget(self.resizeBtn)
        return container

    def _paletteTab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.setCombo = QComboBox()          # los conjuntos dependen de la pestaña (ver fillSets)
        self.setCombo.currentIndexChanged.connect(self.onSetChanged)
        layout.addWidget(self.setCombo)
        self.palette = TilePalette()
        self.palette.picked.connect(self.onPalettePicked)
        scroll = QScrollArea()
        scroll.setWidget(self.palette)
        scroll.setFixedHeight(260)
        layout.addWidget(scroll)
        self.helpLabel = label("", "muted", wrap=True)
        layout.addWidget(self.helpLabel)
        return tab

    def onTabChanged(self, index):
        """La pestaña decide el modo: pantalla (propiedades de la pantalla), objetos (sprites) o tiles."""
        self.target = None               # al cambiar de pestaña se deselecciona
        self.cell = None
        for layout in self.pageLayouts:
            for widget in (self.propsBox, self.sep, self.paletteBox):
                layout.removeWidget(widget)
                widget.hide()
        if index == 0:
            self.mode = "screen"
            self.target = self.defaultTarget()
            self.pageLayouts[0].addWidget(self.propsBox, 1)
            self.propsBox.show()
            self.helpLabel.setText(self.texts["help_screen"])
        elif index == 1:
            self.mode = "objects"
            self.pageLayouts[1].addWidget(self.propsBox, 1)
            self.pageLayouts[1].addWidget(self.sep)
            self.pageLayouts[1].addWidget(self.paletteBox)
            for widget in (self.propsBox, self.sep, self.paletteBox):
                widget.show()
            self.fillSets(OBJECT_SET_NAMES)
        else:
            self.mode = "tiles"
            self.pageLayouts[2].addWidget(self.propsBox, 1)
            self.pageLayouts[2].addWidget(self.sep)
            self.pageLayouts[2].addWidget(self.paletteBox)
            for widget in (self.propsBox, self.sep, self.paletteBox):
                widget.show()
            self.fillSets(TILE_SET_NAMES)
        if not self.fitsTab(self.target):
            self.target = None               # el objeto seleccionado no es de esta pestaña
        self.canvas.update()
        self.refreshPanel()

    def fillSets(self, names):
        self.setCombo.blockSignals(True)
        self.setCombo.clear()
        for name in names:
            self.setCombo.addItem(self.texts["sets"][name], name)
        self.setCombo.blockSignals(False)
        self.onSetChanged(0)

    def _propertiesTab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.panelTitle = label("", "heading", wrap=True)
        layout.addWidget(self.panelTitle)
        self.panelHint = label(self.texts["panel_none"], "muted", wrap=True)
        layout.addWidget(self.panelHint)
        self.stackWidget = QWidget()          # alterna entre los objetos que ocupan la misma posicion
        stackRow = QHBoxLayout(self.stackWidget)
        stackRow.setContentsMargins(0, 0, 0, 0)
        stackRow.addWidget(label(self.texts["stack"], "muted"))
        stackRow.addWidget(button("‹", None, lambda: self.cycleStack(-1)))
        self.stackLabel = label("", "muted")
        stackRow.addWidget(self.stackLabel)
        stackRow.addWidget(button("›", None, lambda: self.cycleStack(1)))
        self.stackWidget.hide()
        layout.addWidget(self.stackWidget)

        xyRow = QHBoxLayout()
        self.nameEdit = QLineEdit()
        self.xSpin = QSpinBox()
        self.ySpin = QSpinBox()
        for spin in (self.xSpin, self.ySpin):
            spin.setRange(0, 999999)
        xyRow.addWidget(label(self.texts["name"]))
        xyRow.addWidget(self.nameEdit, 1)
        xyRow.addWidget(label(self.texts["x"]))
        xyRow.addWidget(self.xSpin)
        xyRow.addWidget(label(self.texts["y"]))
        xyRow.addWidget(self.ySpin)
        self.xyWidget = QWidget()
        self.xyWidget.setLayout(xyRow)
        layout.addWidget(self.xyWidget)

        self.propTable = QTableWidget(0, 3)
        self.propTable.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        self.propTable.setHorizontalHeaderLabels([self.texts["key"], self.texts["type"], self.texts["value"]])
        self.propTable.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.propTable.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.propTable.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.propTable.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        layout.addWidget(self.propTable, 1)

        btnRow = QHBoxLayout()
        self.addPropBtn = button(self.texts["add_prop"], None, self.addProperty)
        self.removePropBtn = button(self.texts["remove_prop"], None, self.removeProperty)
        btnRow.addWidget(self.addPropBtn)
        btnRow.addWidget(self.removePropBtn)
        layout.addLayout(btnRow)

        self.createAttrsBtn = button(self.texts["create_attrs"], None, self.createAttributes)
        layout.addWidget(self.createAttrsBtn)
        self.pointBtn = button("", None, self.togglePoint)     # punto de recorrido de un sprite
        layout.addWidget(self.pointBtn)
        actionRow = QHBoxLayout()
        self.applyBtn = button(self.texts["apply"], "primary", self.apply)
        self.deleteBtn = button(self.texts["delete"], "danger", self.deleteTarget)
        actionRow.addWidget(self.applyBtn)
        actionRow.addWidget(self.deleteBtn)
        layout.addLayout(actionRow)
        return tab

    def stepScreen(self, step):
        """Pasa a la pantalla anterior (-1) o siguiente (+1), en el orden de la rejilla."""
        keys = self.tmx.chunkKeys()
        i = keys.index(self.key) + step
        if 0 <= i < len(keys):
            self.setScreen(keys[i])

    def onScreenPicked(self, index):
        key = self.screenCombo.itemData(index)
        if key is not None and key != self.key:
            self.setScreen(key)

    def fitCanvas(self, width, height):
        self._viewport = (width, height)
        self.canvas.fit(width, height)

    def setOverview(self, on):
        self.overview = on
        self.canvas.fit(*self._viewport)
        self.canvas.update()

    def pickFromOverview(self, key):
        """Pulsar una pantalla en el mapa completo la abre para editarla."""
        self.overviewBox.setChecked(False)
        self.setScreen(key)

    def resizeGrid(self):
        """Popup para fijar el numero de columnas y filas; se confirma antes de aplicar."""
        if self.readOnly:
            return
        t, tmx = self.texts, self.tmx
        if not tmx.isGridFull():
            warning(self, t["title"], t["not_full"])
            return
        xs, ys = tmx.grid()
        oldCols, oldRows = len(xs), len(ys)
        dlg = GridSizeDialog(self, t, oldCols, oldRows)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        newCols, newRows = dlg.values()
        if (newCols, newRows) == (oldCols, oldRows):
            return
        keepCols, keepRows = min(newCols, oldCols), min(newRows, oldRows)
        gone = [k for k in tmx.chunkKeys() if xs.index(k[0]) >= newCols or ys.index(k[1]) >= newRows]
        objs = sum(len(tmx.objectsIn(k)) for k in gone)
        added = newCols * newRows - keepCols * keepRows
        text = t["resize_confirm"].format(oldCols=oldCols, oldRows=oldRows, newCols=newCols, newRows=newRows,
                                          added=added, screens=len(gone), objs=objs)
        if not confirm(self, t["title"], text, warn=bool(gone)):
            return

        tmx.pushUndo()
        cols, rows = oldCols, oldRows
        refusal = None
        while rows < newRows:
            tmx.addRow()
            rows += 1
        while cols < newCols:
            tmx.addColumn()
            tmx.remapTeleports(cols, cols + 1)
            cols += 1
        while rows > newRows and refusal is None:
            refusal = tmx.removalProblems("row") or None
            if refusal is None:
                tmx.removeEdge("row")
                rows -= 1
        while cols > newCols and refusal is None:
            refusal = tmx.removalProblems("col") or None
            if refusal is None:
                tmx.removeEdge("col")
                tmx.remapTeleports(cols, cols - 1)
                cols -= 1
        if refusal:
            tmx.undo()
            warning(self, t["title"], "\n".join(t["refuse_" + p] for p in refusal))
            return

        self.target = None
        self.stroke = None
        key = self.key if self.key in tmx.chunkKeys() else tmx.chunkKeys()[0]
        self.canvas.fit(*self._viewport)
        self.setScreen(key)
        self.setStatus(t["resized"].format(cols=newCols, rows=newRows), "ok")

    def setGrid(self, on):
        self.gridOn = on
        self.canvas.update()

    def onSetChanged(self, _index):
        if self.mode in ("tiles", "objects"):
            self.helpLabel.setText(self.texts["help_" + self.mode])
        self.showSet()
        self.canvas.update()

    def showSet(self):
        ts = self._tileset(self.setCombo.currentData())
        if ts is None:
            return
        self.palette.setSet(self.image(ts), ts)
        selected = self.selectedGid[self.mode]
        self.palette.setSelected(ts.index(selected) if selected is not None and ts.contains(selected) else -1)

    def onPalettePicked(self, index):
        ts = self._tileset(self.setCombo.currentData())
        if ts is not None:
            self.selectedGid[self.mode] = ts.firstgid + index

    def _tileset(self, name):
        for ts in self.tmx.tilesets:
            if ts.name == name:
                return ts
        return None

    def image(self, ts):
        if ts.name not in self._images:
            self._images[ts.name] = QImage(os.path.join(self.tmx.folder, ts.image))
        return self._images[ts.name]

    # ------------------------------------------------------------------ zona de juego y fondo

    @property
    def skip(self):
        """Caracteres que se desplaza la zona de juego (layoutSkipWidth, layoutSkipHeight)."""
        sw = self.tmx.mapProperty("layoutSkipWidth", 0)
        sh = self.tmx.mapProperty("layoutSkipHeight", 0)
        return (sw if isinstance(sw, int) and sw > 0 else 0, sh if isinstance(sh, int) and sh > 0 else 0)

    def background(self, key):
        """Fondo de la pantalla como lo pinta el juego: hud2.scr si la pantalla lo tiene, si no hud.scr."""
        attrs = self.tmx.screenAttributes(key)
        wantsHud2 = attrs is not None and any(p.get("name") == "hud2" and p.get("value") == "true"
                                              for p in self.tmx.properties(attrs))
        lang = str(getGameAttribute("gameLanguage", "en", MAPS_FILE)).lower()
        names = (["hud2"] if wantsHud2 else []) + ["hud"]
        for name in names:
            for candidate in (name + "_" + lang, name):
                path = os.path.join(SCREENS_FOLDER, candidate + ".scr")
                if not os.path.isfile(path):
                    continue
                if path not in self._backgrounds:
                    rgb = loadScrRgb(path)
                    self._backgrounds[path] = QImage(rgb, SCR_W, SCR_H, SCR_W * 3,
                                                     QImage.Format.Format_RGB888).copy() if rgb else None
                return self._backgrounds[path]
        return None

    # ------------------------------------------------------------------ pantalla y panel

    def defaultTarget(self):
        """Lo que muestra el panel sin seleccion: los atributos de la pantalla, si los tiene."""
        return self.tmx.screenAttributes(self.key) if self.key is not None else None

    def setScreen(self, key):
        self.key = key
        self.cell = None
        self.target = self.defaultTarget() if self.mode != "tiles" else None
        self.canvas.update()
        self.refreshScreenButtons()
        self.refreshPanel()

    def screenNumber(self, key):
        return self.tmx.chunkKeys().index(key) + 1

    def screenTitle(self, key):
        attrs = self.tmx.screenAttributes(key)
        if attrs is None:
            return ""
        # igual que el build: title_<idioma del juego> tiene prioridad sobre title
        props = {prop.get("name"): prop.get("value", "") for prop in self.tmx.properties(attrs)}
        lang = str(getGameAttribute("gameLanguage", "en", MAPS_FILE)).lower()
        if "title_" + lang in props:
            return props["title_" + lang]
        return props.get("title", "")

    def refreshScreenButtons(self):
        """Reconstruye el selector de pantallas (numero y titulo) y elige la actual."""
        combo = self.screenCombo
        keys = self.tmx.chunkKeys()
        combo.blockSignals(True)
        combo.clear()
        for key in keys:
            title = self.screenTitle(key)
            combo.addItem(str(self.screenNumber(key)) + ("  " + title if title else ""), key)
        if self.key in keys:
            combo.setCurrentIndex(keys.index(self.key))
        combo.blockSignals(False)
        xs, ys = self.tmx.grid()
        self.gridLabel.setText(self.texts["grid_size"].format(cols=len(xs), rows=len(ys)))

    def refreshPanel(self):
        t, texts = self.target, self.texts
        if self.key is None:
            return
        n = self.screenNumber(self.key)
        self.stackWidget.hide()
        self.pointBtn.hide()
        if t is None and self.mode == "tiles" and self.cell is not None:
            self.panelTitle.setText(texts["cell_title"].format(x=self.cell[0], y=self.cell[1]))
            self.panelHint.hide()
            self.xyWidget.hide()
            self.createAttrsBtn.hide()
            self.setTableEnabled(True)
            self.applyBtn.setEnabled(not self.readOnly)
            self.deleteBtn.setEnabled(False)
            self.propTable.setRowCount(0)
            self.refreshStatus()
            return
        if t is None:
            self.panelTitle.setText(texts["screen_title"].format(n=n, title=self.screenTitle(self.key) or texts["empty"]))
            self.panelHint.setText(texts["panel_none"])
            self.panelHint.show()
            self.xyWidget.hide()
            self.setTableEnabled(False)
            self.createAttrsBtn.setVisible(self.tmx.screenAttributes(self.key) is None)
            self.applyBtn.setEnabled(False)
            self.deleteBtn.setEnabled(False)
            self.propTable.setRowCount(0)
            self.refreshStatus()
            return

        if t.get("type") == SCREEN_ATTRIBUTES:
            self.panelTitle.setText(texts["screen_title"].format(n=n, title=self.screenTitle(self.key) or texts["empty"]))
        else:
            kind = texts["kind_tile"].format(gid=t.get("gid")) if t.get("gid") is not None \
                else texts["kind_marker"].format(type=t.get("type") or "")
            self.panelTitle.setText(texts["object_title"].format(name=t.get("name") or ("#" + t.get("id", "")), kind=kind))
        self.panelHint.hide()
        if t.get("gid") is not None:
            self.pointBtn.setText(texts["remove_point"] if self.tmx.pointsFor(t) else texts["add_point"])
            self.pointBtn.setEnabled(not self.readOnly)
            self.pointBtn.show()
        stack = self.stackOf(t)
        if len(stack) > 1:
            self.stackLabel.setText(f"{stack.index(t) + 1} / {len(stack)}")
            self.stackWidget.show()
        self.xyWidget.show()
        self.createAttrsBtn.hide()
        self.setTableEnabled(True)
        self.applyBtn.setEnabled(not self.readOnly)
        self.deleteBtn.setEnabled(not self.readOnly)

        w, h = self.tmx.chunkSize(self.key)
        sw, sh = self.skip
        x0, y0 = self.key[0] * TILE, self.key[1] * TILE
        self.nameEdit.setText(t.get("name") or "")
        self.xSpin.blockSignals(True)
        self.ySpin.blockSignals(True)
        self.xSpin.setRange(x0, x0 + w * TILE - 1)
        self.ySpin.setRange(y0, y0 + h * TILE - 1)
        self.xSpin.setValue(int(float(t.get("x", "0"))))
        self.ySpin.setValue(int(float(t.get("y", "0"))))
        self.xSpin.blockSignals(False)
        self.ySpin.blockSignals(False)

        props = self.tmx.properties(t)
        self.propTable.setRowCount(0)
        for p in props:
            self._appendRow(p.get("name", ""), p.get("value", ""), p.get("type", "string"))
        self.refreshStatus()

    def setTableEnabled(self, enabled):
        editable = enabled and not self.readOnly
        self.propTable.setEnabled(enabled)
        self.addPropBtn.setEnabled(editable)
        self.removePropBtn.setEnabled(editable)
        self.nameEdit.setEnabled(enabled)

    def refreshStatus(self):
        if self.key is None:
            return
        w, h = self.tmx.chunkSize(self.key)
        sw, sh = self.skip
        objs = len(self.tmx.objectsIn(self.key))
        text = self.texts["status"].format(n=self.screenNumber(self.key), w=w, h=h, sx=sw, sy=sh, objs=objs)
        if sw + w > CHARS_W or sh + h > CHARS_H:
            self.setStatus(self.texts["overflow"], "error")
        else:
            self.setStatus(text)

    def _appendRow(self, name, value, ptype="string"):
        row = self.propTable.rowCount()
        self.propTable.insertRow(row)
        self.propTable.setItem(row, 0, QTableWidgetItem(name))
        typeBox = QComboBox()
        typeBox.addItems(TILED_TYPES)
        typeBox.setCurrentIndex(TILED_TYPES.index(ptype) if ptype in TILED_TYPES else 0)
        typeBox.setEnabled(not self.readOnly)
        self.propTable.setCellWidget(row, 1, typeBox)
        if name in ENUM_VALUES and ptype == "string":      # lista cerrada: desplegable
            combo = QComboBox()
            items = ENUM_VALUES[name] + ([value] if value and value not in ENUM_VALUES[name] else [])
            combo.addItems(items)
            combo.setCurrentIndex(items.index(value) if value in items else 0)
            combo.setEnabled(not self.readOnly)
            self.propTable.setCellWidget(row, 2, combo)
        else:
            self.propTable.setItem(row, 2, QTableWidgetItem(value))

    def _valueOf(self, row):
        widget = self.propTable.cellWidget(row, 2)
        if isinstance(widget, QComboBox):
            return widget.currentText().strip()
        item = self.propTable.item(row, 2)
        return item.text().strip() if item else ""

    def addProperty(self):
        """+ prop: menu con las propiedades que admite el objeto (con su tipo) y que aun no tiene."""
        if self.readOnly:
            return
        if self.target is not None:
            category = categoryOf(self.target)
        else:
            category = "text" if self.cell is not None else None     # celda sin texto: se creara un texto
        present = {self.propTable.item(r, 0).text().strip() for r in range(self.propTable.rowCount())
                   if self.propTable.item(r, 0)}
        options = [(n, t) for n, t in knownProperties(category, self.tmx.observedProperties())
                   if n not in present] if category else []
        menu = QMenu(self)
        for name, ptype in options:
            action = menu.addAction(f"{name}  ({ptype})")
            action.triggered.connect(lambda _c=False, n=name, t=ptype: self._addNamedRow(n, t))
        if options:
            menu.addSeparator()
        other = menu.addAction(self.texts["other_prop"])
        other.triggered.connect(lambda _c=False: self._addBlankRow())
        menu.exec(QCursor.pos())

    def _addNamedRow(self, name, ptype):
        """Propiedad del catalogo: nombre y tipo fijados, valor inicial valido para ese tipo."""
        row = self.propTable.rowCount()
        self._appendRow(name, ENUM_VALUES[name][0] if name in ENUM_VALUES
                        else {"bool": "false", "int": "0", "float": "0"}.get(ptype, ""), ptype)
        self.propTable.setCurrentCell(row, 2)
        widget = self.propTable.cellWidget(row, 2)
        if isinstance(widget, QComboBox):
            widget.setFocus()
        else:
            self.propTable.editItem(self.propTable.item(row, 2))

    def _addBlankRow(self):
        self._appendRow("", "")
        self.propTable.setCurrentCell(self.propTable.rowCount() - 1, 0)
        self.propTable.editItem(self.propTable.item(self.propTable.rowCount() - 1, 0))

    def removeProperty(self):
        if self.readOnly:
            return
        rows = sorted({i.row() for i in self.propTable.selectedIndexes()}, reverse=True)
        for row in rows:
            self.propTable.removeRow(row)

    def createAttributes(self):
        if self.readOnly:
            return
        if self.key is None:
            return
        self.tmx.pushUndo()
        self.target = self.tmx.ensureScreenAttributes(self.key)
        self.refreshScreenButtons()
        self.refreshPanel()
        self.canvas.update()

    # ------------------------------------------------------------------ acciones del panel

    def apply(self):
        if self.readOnly:
            return
        t = self.target
        cellMode = self.mode == "tiles" and self.cell is not None
        if t is None and not cellMode:
            return
        props = []
        names = set()
        for row in range(self.propTable.rowCount()):
            name = (self.propTable.item(row, 0).text() if self.propTable.item(row, 0) else "").strip()
            value = self._valueOf(row)
            ptype = self.propTable.cellWidget(row, 1).currentText()
            if not name or name in names:
                warning(self, self.texts["title"], self.texts["bad_name"])
                return
            names.add(name)
            if ptype == "bool":
                if value.lower() not in ("true", "false"):
                    warning(self, self.texts["title"], self.texts["bad_value"].format(name=name, type=self.texts["bool"]))
                    return
                value = value.lower()
            elif ptype in ("int", "object") and not INT_RE.match(value):
                warning(self, self.texts["title"], self.texts["bad_value"].format(
                    name=name, type=self.texts["int"] if ptype == "int" else self.texts["object"]))
                return
            elif ptype == "float":
                try:
                    float(value)
                except ValueError:
                    warning(self, self.texts["title"], self.texts["bad_value"].format(name=name, type=self.texts["float"]))
                    return
            elif ptype == "color" and value and not COLOR_RE.match(value):
                warning(self, self.texts["title"], self.texts["bad_value"].format(name=name, type=self.texts["color"]))
                return
            prop = {"name": name, "value": value}
            if ptype != "string":
                prop["type"] = ptype
            props.append(prop)

        if cellMode and t is None and not props:
            return
        self.tmx.pushUndo()
        if t is None:                        # la celda aun no tenia texto: se crea
            ax, ay = self.cell
            t = self.tmx.addMarker(self.key, ax * TILE, ay * TILE, type="text")
            self.target = t
        elif cellMode and not props:         # sin propiedades el texto de la celda sobra
            self.tmx.removeObject(t)
            self.target = None
            self.afterChange(self.texts["applied"])
            return
        else:
            newName = self.nameEdit.text().strip()
            if newName:
                t.set("name", newName)
            elif "name" in t.attrib:
                del t.attrib["name"]
            self.tmx.moveObject(t, self.xSpin.value(), self.ySpin.value())
        self.tmx.setProperties(t, props)
        self.afterChange(self.texts["applied"])

    def deleteTarget(self):
        if self.readOnly:
            return
        t = self.target
        if t is None:
            return
        if t.get("gid") is not None:         # un sprite se lleva sus puntos referenciados: se pregunta antes
            refs = self.tmx.pointsFor(t)
            text = self.texts["confirm_sprite_refs"].format(n=len(refs)) if refs else self.texts["confirm_sprite"]
            if not confirm(self, self.texts["title"], text, warn=True):
                return
        self.tmx.pushUndo()
        if t.get("gid") is not None:
            for point in self.tmx.pointsFor(t):
                self.tmx.removeObject(point)
        self.tmx.removeObject(t)
        self.target = None if self.mode == "tiles" and self.cell is not None else self.defaultTarget()
        self.afterChange(self.texts["applied"])

    def afterChange(self, message):
        self.refreshScreenButtons()
        self.refreshPanel()
        self.canvas.update()
        self.setStatus(message, "ok")

    # ------------------------------------------------------------------ raton en el lienzo

    def cellOf(self, mx, my):
        return int(mx // TILE) - self.key[0], int(my // TILE) - self.key[1]

    def inside(self, col, row):
        w, h = self.tmx.chunkSize(self.key)
        return 0 <= col < w and 0 <= row < h

    def hitObject(self, mx, my):
        """Objeto bajo el punto. Si hay varios (p. ej. textos en la misma celda), cada clic pasa al siguiente."""
        hits = []
        for _group, obj in self.tmx.objectsIn(self.key):
            x0, y0, rw, rh = self.canvas._rectOf(obj)
            if x0 <= mx < x0 + rw and y0 <= my < y0 + rh and self.fitsTab(obj):
                hits.append(obj)       # el ultimo dibujado queda encima
        if not hits:
            return None
        if self.target in hits:
            return hits[(hits.index(self.target) + 1) % len(hits)]
        return hits[-1]

    def selectCell(self, mx, my):
        """Pestaña Tiles: la celda pulsada pasa a ser la seleccionada. Sus propiedades son el objeto texto
        de esa celda (si no existe, el panel aparece vacio y se crea al aplicar una propiedad)."""
        ax, ay = int(mx // TILE), int(my // TILE)
        if not self.inside(ax - self.key[0], ay - self.key[1]):
            return
        self.cell = (ax, ay)
        self.target = self.tmx.textAt(self.key, ax, ay)
        self.refreshPanel()
        self.canvas.update()

    def fitsTab(self, obj):
        """Pantalla: solo atributos de pantalla. Tiles: solo textos de celda. Objetos: todo salvo atributos."""
        if obj is None:
            return True
        if self.mode == "screen":
            return obj.get("type") == SCREEN_ATTRIBUTES
        if self.mode == "tiles":
            return obj.get("type") == "text"
        return obj.get("type") != SCREEN_ATTRIBUTES

    def copySprite(self):
        """Ctrl+C: copia el sprite seleccionado con sus puntos referenciados."""
        t = self.target
        if t is None or t.get("gid") is None:
            return
        self.clipboard = (copy.deepcopy(t), [copy.deepcopy(p) for p in self.tmx.pointsFor(t)])
        self.setStatus(self.texts["copied"], "ok")

    def pasteSprite(self):
        """Ctrl+V: pega el sprite copiado (con su punto) en el ultimo punto pulsado de la pestaña Objetos."""
        if self.readOnly or self.clipboard is None or self.mode != "objects" or self.key is None:
            return
        sprite, points = self.clipboard
        if self.lastPoint is not None:
            x, y = (int(self.lastPoint[0] // SNAP) * SNAP, int(self.lastPoint[1] // SNAP) * SNAP)
        else:
            x, y = int(float(sprite.get("x", "0"))) + TILE * 2, int(float(sprite.get("y", "0")))
        self.tmx.pushUndo()
        self.target = self.tmx.pasteSprite(sprite, points, x, y)
        self.afterChange(self.texts["applied"])

    def togglePoint(self):
        """Sprite sin punto: crea el punto referenciado (16 px a la derecha). Con punto: lo quita."""
        t = self.target
        if self.readOnly or t is None or t.get("gid") is None:
            return
        self.tmx.pushUndo()
        refs = self.tmx.pointsFor(t)
        if refs:
            for point in refs:
                self.tmx.removeObject(point)
        else:
            x, y = int(float(t.get("x", "0"))), int(float(t.get("y", "0")))
            point = self.tmx.addMarker(self.key, x + TILE * 2, y)
            self.tmx.setProperties(point, [{"name": "enemy", "value": t.get("id"), "type": "object"}])
        self.afterChange(self.texts["applied"])

    def stackOf(self, obj):
        """Objetos que ocupan la misma posicion que obj, en el orden de dibujo."""
        if obj is None or self.key is None:
            return []
        x0, y0, rw, rh = self.canvas._rectOf(obj)
        cx, cy = x0 + rw / 2, y0 + rh / 2
        out = []
        for _g, o in self.tmx.objectsIn(self.key):
            ox, oy, ow, oh = self.canvas._rectOf(o)
            if ox <= cx < ox + ow and oy <= cy < oy + oh and self.fitsTab(o):
                out.append(o)
        return out

    def cycleStack(self, step):
        stack = self.stackOf(self.target)
        if self.target not in stack:
            return
        self.target = stack[(stack.index(self.target) + step) % len(stack)]
        self.refreshPanel()
        self.canvas.update()

    def startDrag(self, obj, mx, my):
        """Selecciona el objeto y empieza a arrastrarlo desde el punto pulsado."""
        self.target = obj
        x0, y0, _w, _h = self.canvas._rectOf(obj)
        self.tmx.pushUndo()
        self.stroke = {"kind": "drag", "obj": obj, "ox": mx, "oy": my, "x": x0, "y": y0, "changed": False}
        self.refreshPanel()
        self.canvas.update()

    def onPress(self, mx, my, button):
        if self.readOnly or self.mode == "screen":
            if self.mode == "tiles" and button == Qt.MouseButton.LeftButton:
                self.selectCell(mx, my)
                return
            hit = self.hitObject(mx, my) if self.mode != "tiles" and button == Qt.MouseButton.LeftButton else None
            if hit is not None and self.fitsTab(hit):
                self.target = hit
                self.refreshPanel()
                self.canvas.update()
            return
        col, row = self.cellOf(mx, my)
        if not self.inside(col, row):
            return                     # fuera de la zona de juego (fondo del HUD): no se edita
        if self.mode == "tiles":
            hit = self.hitObject(mx, my)
            if hit is not None and hit.get("type") == "text" and button == Qt.MouseButton.LeftButton:
                self.startDrag(hit, mx, my)     # un texto se mueve; en el resto de celdas se pinta
                return
            self.selectCell(mx, my)
            gid = self.selectedGid["tiles"] if button == Qt.MouseButton.LeftButton else \
                (EMPTY_TILE if button == Qt.MouseButton.RightButton else None)
            if gid is None:
                if button == Qt.MouseButton.LeftButton:
                    self.setStatus(self.texts["no_tile"], "error")
                return
            self.tmx.pushUndo()
            self.stroke = {"kind": "paint", "gid": gid, "changed": False}
            self.paintAt(mx, my)
            return

        self.lastPoint = (mx, my)
        hit = self.hitObject(mx, my)
        if button == Qt.MouseButton.RightButton:
            if hit is not None and hit.get("gid") is not None:
                gid = self.selectedGid["objects"]          # sprite: lo reemplaza por el de la paleta
                if gid is None:
                    self.setStatus(self.texts["no_sprite"], "error")
                    return
                self.tmx.pushUndo()
                self.tmx.setSpriteGid(hit, gid)
                self.target = hit
                self.afterChange(self.texts["applied"])
                return
            if hit is not None:
                self.tmx.pushUndo()
                self.tmx.removeObject(hit)
                if self.target is hit:
                    self.target = self.defaultTarget()
                self.afterChange(self.texts["applied"])
            return
        if hit is not None:
            self.startDrag(hit, mx, my)
            return
        gid = self.selectedGid["objects"]
        if gid is None:
            self.setStatus(self.texts["no_sprite"], "error")
            return
        self.tmx.pushUndo()
        self.target = self.tmx.addSprite(self.key, gid, int(mx // SNAP) * SNAP, int(my // SNAP) * SNAP)
        self.afterChange(self.texts["applied"])

    def onMove(self, mx, my):
        s = self.stroke
        if s is None:
            return
        if s["kind"] == "paint":
            self.paintAt(mx, my)
        elif s["kind"] == "drag":
            nx = int(round((s["x"] + mx - s["ox"]) / SNAP)) * SNAP
            ny = int(round((s["y"] + my - s["oy"]) / SNAP)) * SNAP
            if self.tmx.moveObject(s["obj"], nx, ny):
                s["changed"] = True
                self.refreshPanel()
                self.canvas.update()

    def onRelease(self):
        s = self.stroke
        self.stroke = None
        if s is None:
            return
        if s["changed"]:
            self.afterChange(self.texts["applied"])
        else:
            self.tmx.discardUndo()

    def paintAt(self, mx, my):
        col, row = self.cellOf(mx, my)
        if not self.inside(col, row):
            return
        if self.tmx.setTile(self.key, col, row, self.stroke["gid"]):
            self.stroke["changed"] = True
            self.canvas.update()

    # ------------------------------------------------------------------ deshacer, guardar, salir

    def undo(self):
        if self.readOnly:
            return
        if not self.tmx.canUndo():
            self.setStatus(self.texts["nothing_undo"], "muted")
            return
        self.tmx.undo()
        self.target = self.defaultTarget()
        self.stroke = None
        self.refreshScreenButtons()
        self.refreshPanel()
        self.canvas.update()
        self.setStatus(self.texts["undone"], "ok")

    def save(self):
        if self.readOnly:
            self.setStatus(self.texts["readonly"], "warn")
            return
        if self.tmx is None:
            return
        try:
            self.tmx.save()
        except OSError as e:
            error(self, self.texts["title"], self.texts["error_save"].format(error=e))
            return
        self.setStatus(self.texts["saved"], "ok")

    def canLeave(self):
        if self.readOnly or self.tmx is None or not self.tmx.dirty:
            return True
        answer = askYesNoCancel(self, self.texts["title"], self.texts["unsaved"])
        if answer is None:
            return False
        if answer:
            self.save()
        return True
