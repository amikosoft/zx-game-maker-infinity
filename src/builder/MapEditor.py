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
import os
import re
import xml.etree.ElementTree as ET

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout,
                               QHeaderView, QLineEdit, QScrollArea, QSpinBox, QTableWidget, QTableWidgetItem,
                               QSizePolicy, QVBoxLayout, QWidget)

from builder.GameAttributes import getGameAttribute
from builder.helper import MAPS_FILE, SCREENS_FOLDER
from builder.QtUi import EditorPage, askYesNoCancel, button, colors, confirm, error, floatingPanel, label, separator, warning
from builder.ScrImage import HEIGHT as SCR_H, WIDTH as SCR_W, loadScrRgb
from builder.TmxMap import EMPTY_TILE, FLIP_MASK, SCREEN_ATTRIBUTES, TILE, TmxError, TmxMap

TEXTS = {
    "es": {
        "grid_size": "{cols} × {rows} pantallas",
        "row_add": "+ FILA", "row_del": "− FILA", "col_add": "+ COLUMNA", "col_del": "− COLUMNA",
        "what_row": "una fila", "what_col": "una columna",
        "added": "Añadida {what}: {n} pantalla(s) nuevas.",
        "removed": "Quitada {what}: {screens} pantalla(s) y {objs} objeto(s).",
        "confirm_remove": "Se borrarán {screens} pantalla(s) con sus tiles y {objs} objeto(s). ¿Continuar?",
        "not_full": "La rejilla no es rectangular: no se pueden añadir ni quitar filas o columnas.",
        "min_size": "No se puede quitar la última fila o columna: el mapa quedaría sin pantallas.",
        "refuse_player": "El personaje está en las pantallas que quieres quitar.",
        "refuse_teleport": "Hay teletransportes que apuntan a esas pantallas. Cámbialos antes.",
        "refuse_enemy": "Hay enemigos cuyo recorrido está en esas pantallas. Bórralos o muévelos antes.",
        "overview": "MAPA COMPLETO", "overview_tip": "Ver todas las pantallas. Pulsa una para editarla.",
        "title": "Editor de mapa (beta)",
        "badge": "BETA · SOLO LECTURA",
        "readonly": "Solo lectura: los cambios no se guardan.",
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
        "props": "Propiedades", "key": "Clave", "value": "Valor",
        "add_prop": "+ PROPIEDAD", "remove_prop": "− PROPIEDAD", "apply": "APLICAR", "delete": "BORRAR OBJETO",
        "create_attrs": "CREAR ATRIBUTOS DE PANTALLA", "name": "Nombre:", "x": "X:", "y": "Y:",
        "undo": "DESHACER", "save": "GUARDAR",
        "saved": "Guardado en maps.tmx", "applied": "Cambios aplicados (pendientes de guardar)",
        "undone": "Deshecho", "nothing_undo": "Nada que deshacer",
        "unsaved": "Hay cambios sin guardar. ¿Guardarlos antes de salir?",
        "bad_name": "Hay una propiedad sin nombre o repetida.",
        "bad_value": "El valor de '{name}' debe ser {type}.", "bool": "true o false", "int": "un número entero",
        "float": "un número", "no_tile": "Elige un tile en la paleta.", "no_sprite": "Elige un sprite en la paleta.",
        "error_load": "No se pudo leer maps.tmx: {error}", "error_save": "No se pudo guardar: {error}",
        "status": "Pantalla {n} · {w}x{h} tiles en ({sx},{sy}) · {objs} objetos",
        "overflow": "La zona de juego no cabe en 32x24 caracteres: el juego no compilará.",
        "empty": "—",
    },
    "en": {
        "grid_size": "{cols} × {rows} screens",
        "row_add": "+ ROW", "row_del": "− ROW", "col_add": "+ COLUMN", "col_del": "− COLUMN",
        "what_row": "a row", "what_col": "a column",
        "added": "Added {what}: {n} new screen(s).",
        "removed": "Removed {what}: {screens} screen(s) and {objs} object(s).",
        "confirm_remove": "{screens} screen(s) with their tiles and {objs} object(s) will be deleted. Continue?",
        "not_full": "The grid is not rectangular: rows or columns cannot be added or removed.",
        "min_size": "The last row or column cannot be removed: the map would have no screens.",
        "refuse_player": "The character is in the screens you want to remove.",
        "refuse_teleport": "Some teleports point to those screens. Change them first.",
        "refuse_enemy": "Some enemies have their path in those screens. Delete or move them first.",
        "overview": "FULL MAP", "overview_tip": "See all screens. Click one to edit it.",
        "title": "Map editor (beta)",
        "badge": "BETA · READ-ONLY",
        "readonly": "Read-only: changes are not saved.",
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
        "props": "Properties", "key": "Key", "value": "Value",
        "add_prop": "+ PROPERTY", "remove_prop": "− PROPERTY", "apply": "APPLY", "delete": "DELETE OBJECT",
        "create_attrs": "CREATE SCREEN ATTRIBUTES", "name": "Name:", "x": "X:", "y": "Y:",
        "undo": "UNDO", "save": "SAVE",
        "saved": "Saved to maps.tmx", "applied": "Changes applied (not saved yet)",
        "undone": "Undone", "nothing_undo": "Nothing to undo",
        "unsaved": "There are unsaved changes. Save them before leaving?",
        "bad_name": "A property has no name or is repeated.",
        "bad_value": "The value of '{name}' must be {type}.", "bool": "true or false", "int": "an integer",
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
SET_NAMES = ("tiles", "dark tileset", "sprites", "sprites alt")
SPRITE_SETS = ("sprites", "sprites alt")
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
        return x - TILE // 2, y - TILE // 2, TILE, TILE


class FitScrollArea(QScrollArea):
    """Area con el lienzo: avisa del tamano disponible para ajustar la pantalla."""

    def __init__(self, onResize):
        super().__init__()
        self._onResize = onResize

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._onResize(self.viewport().width(), self.viewport().height())


class MapEditor(EditorPage):
    def __init__(self, app, parent=None):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"], parent)
        self.tmx = None
        self.key = None
        self.mode = "tiles"
        self.target = None            # objeto (o atributos de pantalla) que edita el panel
        self.selectedGid = {"tiles": None, "objects": None}
        self.stroke = None
        self.gridOn = True
        self.overview = False
        self._viewport = (760, 700)
        self._images = {}
        self._backgrounds = {}
        self._propMeta = {}
        try:
            self.tmx = TmxMap(MAPS_FILE)
        except (OSError, TmxError, ET.ParseError) as e:
            self.body.addWidget(label(self.texts["error_load"].format(error=e), "error", wrap=True))
            return
        self._buildUi()
        self.setScreen(self.tmx.chunkKeys()[0])
        self.onSetChanged(self.setCombo.currentIndex())
        if READ_ONLY:
            self.setStatus(self.texts["readonly"], "warn")
        else:
            self.addFooterButton(self.texts["save"], "primary", self.save)
            self.addFooterButton(self.texts["undo"], None, self.undo, left=True)
            for sequence, action in (("Ctrl+Z", self.undo), ("Ctrl+S", self.save)):
                shortcut = QShortcut(QKeySequence(sequence), self)
                shortcut.activated.connect(action)

    # ------------------------------------------------------------------ interfaz

    def _buildUi(self):
        badge = label(self.texts["badge"], "warn")
        self.headerLayout.insertWidget(1, badge)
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

        columns = QHBoxLayout()
        columns.setSpacing(14)

        # izquierda: la pantalla actual
        self.canvas = MapCanvas(self)
        canvasScroll = FitScrollArea(self.fitCanvas)
        canvasScroll.setWidget(self.canvas)
        canvasScroll.setWidgetResizable(False)
        canvasScroll.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        columns.addWidget(canvasScroll, 1)

        # derecha: un solo panel flotante: propiedades arriba y paleta debajo
        panel = floatingPanel(QFrame())
        panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        sideLayout = QVBoxLayout(panel)
        sideLayout.setContentsMargins(14, 12, 14, 14)
        sideLayout.setSpacing(8)
        sideLayout.addWidget(label(self.texts["props"], "heading"))
        sideLayout.addWidget(self._propertiesTab(), 1)
        sideLayout.addWidget(separator())
        sideLayout.addWidget(label(self.texts["palette"], "heading"))
        sideLayout.addWidget(self._paletteTab())

        sideScroll = QScrollArea()
        sideScroll.setWidget(panel)
        sideScroll.setWidgetResizable(True)
        sideScroll.setFrameShape(QFrame.Shape.NoFrame)
        sideScroll.setFixedWidth(380)
        sideScroll.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        columns.addWidget(sideScroll)

        self.body.addLayout(columns, 1)
        if READ_ONLY:
            for btn in self.gridButtons + [self.addPropBtn, self.removePropBtn, self.createAttrsBtn,
                                           self.applyBtn, self.deleteBtn]:
                btn.setEnabled(False)
            for widget in (self.nameEdit, self.xSpin, self.ySpin):
                widget.setReadOnly(True)
            self.propTable.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

    def _screenCombo(self):
        """Listado de pantallas (cabecera) y controles para anadir o quitar filas y columnas."""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.screenCombo = QComboBox()
        self.screenCombo.setMinimumWidth(200)
        self.screenCombo.currentIndexChanged.connect(self.onScreenPicked)
        layout.addWidget(self.screenCombo)
        self.gridLabel = label("", "muted")
        layout.addWidget(self.gridLabel)
        self.gridButtons = []
        for op in ("row_add", "row_del", "col_add", "col_del"):
            btn = button(self.texts[op], None, lambda o=op: self.changeGrid(o))
            self.gridButtons.append(btn)
            layout.addWidget(btn)
        return container

    def _paletteTab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.setCombo = QComboBox()
        for name in SET_NAMES:
            self.setCombo.addItem(self.texts["sets"][name], name)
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

    def _propertiesTab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.panelTitle = label("", "heading", wrap=True)
        layout.addWidget(self.panelTitle)
        self.panelHint = label(self.texts["panel_none"], "muted", wrap=True)
        layout.addWidget(self.panelHint)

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

        self.propTable = QTableWidget(0, 2)
        self.propTable.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        self.propTable.setHorizontalHeaderLabels([self.texts["key"], self.texts["value"]])
        self.propTable.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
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
        actionRow = QHBoxLayout()
        self.applyBtn = button(self.texts["apply"], "primary", self.apply)
        self.deleteBtn = button(self.texts["delete"], "danger", self.deleteTarget)
        actionRow.addWidget(self.applyBtn)
        actionRow.addWidget(self.deleteBtn)
        layout.addLayout(actionRow)
        return tab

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

    def changeGrid(self, op):
        """Anade o quita una fila (abajo) o una columna (derecha) de pantallas."""
        if READ_ONLY:
            return
        t, tmx = self.texts, self.tmx
        if not tmx.isGridFull():
            warning(self, t["title"], t["not_full"])
            return
        xs, ys = tmx.grid()
        oldCols = len(xs)
        if op in ("row_add", "col_add"):
            axis = "row" if op == "row_add" else "col"
            tmx.pushUndo()
            keys = tmx.addRow() if axis == "row" else tmx.addColumn()
            if axis == "col":
                tmx.remapTeleports(oldCols, oldCols + 1)
            msg = t["added"].format(what=t["what_" + axis], n=len(keys))
        else:
            axis = "row" if op == "row_del" else "col"
            if (axis == "row" and len(ys) <= 1) or (axis == "col" and len(xs) <= 1):
                warning(self, t["title"], t["min_size"])
                return
            problems = tmx.removalProblems(axis)
            if problems:
                warning(self, t["title"], "\n".join(t["refuse_" + p] for p in problems))
                return
            keys = tmx.edgeKeys(axis)
            objs = sum(len(tmx.objectsIn(k)) for k in keys)
            if not confirm(self, t["title"], t["confirm_remove"].format(screens=len(keys), objs=objs), warn=True):
                return
            tmx.pushUndo()
            screens, removed = tmx.removeEdge(axis)
            if axis == "col":
                tmx.remapTeleports(oldCols, oldCols - 1)
            msg = t["removed"].format(what=t["what_" + axis], screens=screens, objs=removed)
        self.target = None
        self.stroke = None
        key = self.key if self.key in tmx.chunkKeys() else tmx.chunkKeys()[0]
        self.canvas.fit(*self._viewport)
        self.setScreen(key)
        self.setStatus(msg, "ok")

    def setGrid(self, on):
        self.gridOn = on
        self.canvas.update()

    def onSetChanged(self, _index):
        """El conjunto elegido decide el modo: tiles pinta el mapa, sprites coloca objetos."""
        name = self.setCombo.currentData()
        self.mode = "objects" if name in SPRITE_SETS else "tiles"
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
        self.target = self.defaultTarget()
        self.canvas.update()
        self.refreshScreenButtons()
        self.refreshPanel()

    def screenNumber(self, key):
        return self.tmx.chunkKeys().index(key) + 1

    def screenTitle(self, key):
        attrs = self.tmx.screenAttributes(key)
        if attrs is None:
            return ""
        for prop in self.tmx.properties(attrs):
            if prop.get("name") == "title":
                return prop.get("value", "")
        return ""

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
        self.xyWidget.show()
        self.createAttrsBtn.hide()
        self.setTableEnabled(True)
        self.applyBtn.setEnabled(not READ_ONLY)
        self.deleteBtn.setEnabled(not READ_ONLY)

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
        self._propMeta = {p["name"]: p for p in props if "name" in p}
        self.propTable.setRowCount(0)
        for p in props:
            self._appendRow(p.get("name", ""), p.get("value", ""))
        self.refreshStatus()

    def setTableEnabled(self, enabled):
        editable = enabled and not READ_ONLY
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

    def _appendRow(self, name, value):
        row = self.propTable.rowCount()
        self.propTable.insertRow(row)
        self.propTable.setItem(row, 0, QTableWidgetItem(name))
        self.propTable.setItem(row, 1, QTableWidgetItem(value))

    def addProperty(self):
        if READ_ONLY:
            return
        self._appendRow("", "")
        self.propTable.setCurrentCell(self.propTable.rowCount() - 1, 0)
        self.propTable.editItem(self.propTable.item(self.propTable.rowCount() - 1, 0))

    def removeProperty(self):
        if READ_ONLY:
            return
        rows = sorted({i.row() for i in self.propTable.selectedIndexes()}, reverse=True)
        for row in rows:
            self.propTable.removeRow(row)

    def createAttributes(self):
        if READ_ONLY:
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
        if READ_ONLY:
            return
        t = self.target
        if t is None:
            return
        props = []
        names = set()
        for row in range(self.propTable.rowCount()):
            name = (self.propTable.item(row, 0).text() if self.propTable.item(row, 0) else "").strip()
            value = (self.propTable.item(row, 1).text() if self.propTable.item(row, 1) else "").strip()
            if not name or name in names:
                warning(self, self.texts["title"], self.texts["bad_name"])
                return
            names.add(name)
            meta = dict(self._propMeta.get(name, {}))
            ptype = meta.get("type") or self._inferType(value)
            if ptype == "bool":
                if value.lower() not in ("true", "false"):
                    warning(self, self.texts["title"], self.texts["bad_value"].format(name=name, type=self.texts["bool"]))
                    return
                value = value.lower()
            elif ptype in ("int", "object") and not INT_RE.match(value):
                warning(self, self.texts["title"], self.texts["bad_value"].format(name=name, type=self.texts["int"]))
                return
            elif ptype == "float":
                try:
                    float(value)
                except ValueError:
                    warning(self, self.texts["title"], self.texts["bad_value"].format(name=name, type=self.texts["float"]))
                    return
            prop = {"name": name, "value": value}
            if ptype != "string":
                prop["type"] = ptype
            if meta.get("propertytype"):
                prop["propertytype"] = meta["propertytype"]
            props.append(prop)

        self.tmx.pushUndo()
        newName = self.nameEdit.text().strip()
        if newName:
            t.set("name", newName)
        elif "name" in t.attrib:
            del t.attrib["name"]
        self.tmx.moveObject(t, self.xSpin.value(), self.ySpin.value())
        self.tmx.setProperties(t, props)
        self.afterChange(self.texts["applied"])

    def _inferType(self, value):
        if value.lower() in ("true", "false"):
            return "bool"
        if INT_RE.match(value):
            return "int"
        return "string"

    def deleteTarget(self):
        if READ_ONLY:
            return
        t = self.target
        if t is None:
            return
        self.tmx.pushUndo()
        self.tmx.removeObject(t)
        self.target = self.defaultTarget()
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
        hit = None
        for _group, obj in self.tmx.objectsIn(self.key):
            x0, y0, rw, rh = self.canvas._rectOf(obj)
            if x0 <= mx < x0 + rw and y0 <= my < y0 + rh:
                hit = obj              # el ultimo dibujado queda encima
        return hit

    def onPress(self, mx, my, button):
        if READ_ONLY:
            hit = self.hitObject(mx, my) if self.mode == "objects" and button == Qt.MouseButton.LeftButton else None
            if hit is not None:
                self.target = hit
                self.refreshPanel()
                self.canvas.update()
            return
        col, row = self.cellOf(mx, my)
        if not self.inside(col, row):
            return                     # fuera de la zona de juego (fondo del HUD): no se edita
        if self.mode == "tiles":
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

        hit = self.hitObject(mx, my)
        if button == Qt.MouseButton.RightButton:
            if hit is not None:
                self.tmx.pushUndo()
                self.tmx.removeObject(hit)
                if self.target is hit:
                    self.target = self.defaultTarget()
                self.afterChange(self.texts["applied"])
            return
        if hit is not None:
            self.target = hit
            x0, y0, _w, _h = self.canvas._rectOf(hit)
            self.tmx.pushUndo()
            self.stroke = {"kind": "drag", "obj": hit, "ox": mx, "oy": my, "x": x0, "y": y0, "changed": False}
            self.refreshPanel()
            self.canvas.update()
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
        if READ_ONLY:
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
        if READ_ONLY:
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
        if READ_ONLY or self.tmx is None or not self.tmx.dirty:
            return True
        answer = askYesNoCancel(self, self.texts["title"], self.texts["unsaved"])
        if answer is None:
            return False
        if answer:
            self.save()
        return True
