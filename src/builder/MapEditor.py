# -*- coding: utf-8 -*-
"""Editor de mapa sobre projects/<proyecto>/assets/map/maps.tmx.

- Pantallas: cada chunk del mapa (30x19 tiles) es una pantalla. El lienzo muestra la pantalla
  completa del Spectrum (32x24 caracteres) con el fondo real del juego (hud.scr o hud2.scr) y la
  zona de juego colocada segun layoutSkipWidth / layoutSkipHeight.
- Modo TILES: pinta tiles (tiles o tiles oscuros) con la paleta. Boton izquierdo pinta, derecho borra.
  En la paleta se pueden elegir varios tiles (arrastrando o con Mayusculas+clic) y se ponen a la vez; con
  "Poner de 2 en 2" se colocan en filas de 2 (los 2 primeros arriba), como las llaves guardadas seguidas.
- Modo OBJETOS: coloca sprites (sprites o sprites alt) y selecciona, mueve y borra objetos.
  El panel de la derecha edita el objeto seleccionado, o los atributos de la pantalla.
- Rejilla de caracteres (8x8) sobre toda la pantalla, activable.
- Deshacer (Ctrl+Z) y guardar (Ctrl+S). Guardar escribe maps.tmx tal como lo deja Tiled.
"""
import copy
import os
import re
import xml.etree.ElementTree as ET

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QImage, QKeySequence, QPainter, QPen, QShortcut, QTextOption
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (QAbstractItemView, QMessageBox, QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFrame, QGridLayout, QHBoxLayout,
                               QHeaderView, QLineEdit, QScrollArea, QSpinBox, QTabWidget, QTableWidget, QTableWidgetItem,
                               QTextEdit, QFileDialog, QSizePolicy, QVBoxLayout, QMenu, QRadioButton, QWidget)

from builder.GameAttributes import getGameAttribute
from builder.PropertyCatalog import ENUM_VALUES, categoryOf, knownProperties
from builder.helper import MAPS_FILE, PROJECT_NAME, SCREENS_FOLDER
from builder.QtUi import EditorPage, askYesNoCancel, button, colors, confirm, error, floatingPanel, label, monoFont, warning
from builder.ScrImage import HEIGHT as SCR_H, WIDTH as SCR_W, loadScrRgb
from builder.HudEditor import projectFontData, renderScreen
from builder.ZXCharPicker import paintChar
from configuration.project import formatSemver, getProjectVersion
from builder.TileTypesDialog import TileTypesDialog
from builder.TmxMap import EMPTY_TILE, FLIP_MASK, SCREEN_ATTRIBUTES, TILE, TmxError, TmxMap

TEXTS = {
    "es": {
        "grid_size": "{cols} × {rows} pantallas",
        "gamemap": "MAPA DEL JUEGO",
        "gamemap_tip": "Mapa de habitaciones como lo dibuja el juego (gameMapXAdjustment, gameMapYAdjustment, gameMapSeparatedRooms).",
        "save_build": "GUARDAR Y COMPILAR",
        "other_prop": "Otra propiedad…",
        "confirm_sprite": "¿Borrar este sprite?",
        "confirm_sprite_refs": "¿Borrar este sprite y sus {n} punto(s) referenciado(s)?",
        "copied": "Sprite copiado (con su punto referenciado). Ctrl+V lo pega.",
        "add_point": "+ Punto referenciado", "remove_point": "− Punto referenciado",
        "stack": "Objetos en esta posición:",
        "cell_title": "Celda ({x}, {y})",
        "tab_objects": "Objetos", "tab_tiles": "Tiles",
        "tile_types_btn": "CONFIGURAR TILES…", "tile_types_tip": "Qué hace cada tile (bloques de enemigos, puertas, items, daño...) y los atributos del juego de los tiles.",
        "tile_types_applied": "Configuración de tiles aplicada.", "tile_types_missing": "El mapa no tiene el tileset «tiles».",
        "screen_props": "PROPIEDADES DE PANTALLA…", "screen_props_title": "Propiedades de la pantalla {n}",
        "screen_props_hint": "Atributos de la pantalla (música, oscuridad, jefe...). Se guardan en un objeto de atributos dentro de la pantalla.",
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
        "help_tiles": "Pinta con el botón izquierdo (arrastrando) y borra con el derecho. Elige el tile en la paleta: "
                      "arrastrando (o con Mayúsculas+clic) eliges varios y se ponen a la vez.",
        "tiles_by_two": "Poner de 2 en 2",
        "tiles_by_two_tip": "Los tiles elegidos se ponen en filas de 2: los 2 primeros arriba y los siguientes debajo "
                            "(p. ej. una llave de 4 tiles guardados seguidos).",
        "help_objects": "Clic izquierdo: selecciona un objeto, o coloca el sprite elegido en la paleta. Arrastra para "
                        "mover (ajuste de 8 px). Clic derecho: borra el objeto.",
        "screens": "PANTALLAS", "palette": "PALETA",
        "sets": {"tiles": "Tiles", "dark tileset": "Tiles oscuros", "sprites": "Sprites", "sprites alt": "Sprites alt"},
        "grid": "REJILLA", "grid_tip": "Rejilla de caracteres (8x8) de la pantalla del Spectrum",
        "panel_none": "Pulsa un objeto para ver sus datos.",
        "screen_title": "Pantalla {n} · {title}",
        "object_title": "Objeto {name} · {kind}",
        "maps_btn": "MAPAS…", "maps_tip": "Mapa completo o mapa del juego, con tamaño de la rejilla y exportar imagen.", "maps_title": "Mapas",
        "export_img": "EXPORTAR IMAGEN…", "export_img_tip": "Guarda el mapa completo en un PNG en alta resolución (sin trayectorias de enemigos ni objetos de propiedades).",
        "export_img_title": "Exportar el mapa a imagen", "exported_img": "Mapa exportado: {path} ({w}×{h}, escala ×{scale})",
        "export_img_error": "No se pudo guardar la imagen: {path}",
        "edit_text": "Valor de «{name}»", "edit_text_tip": "Doble clic para editar el texto",
        "text_pos": "Columna {col} · línea {line} · {count} caracteres",
        "wrap": "Ajuste visual:", "wrap_off": "sin ajuste", "wrap_suffix": " caracteres",
        "wrap_tip": "Parte las líneas a ese número de caracteres solo para verlo (p. ej. el ancho de un texto de pantalla). No cambia el texto guardado.",
        "objects_here": "Objetos de la pantalla:", "texts_here": "Textos de la pantalla:", "none_selected": "— ninguno —",
        "kind_tile": "gid {gid}", "kind_marker": "punto {type}",
        "props": "Propiedades", "key": "Clave", "type": "Tipo", "value": "Valor",
        "add_prop": "+ PROPIEDAD", "remove_prop": "− PROPIEDAD", "apply": "APLICAR", "delete": "BORRAR OBJETO",
        "name": "Nombre:", "x": "X:", "y": "Y:",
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
        "gamemap": "GAME MAP",
        "gamemap_tip": "Room map as the game draws it (gameMapXAdjustment, gameMapYAdjustment, gameMapSeparatedRooms).",
        "save_build": "SAVE AND BUILD",
        "other_prop": "Other property…",
        "confirm_sprite": "Delete this sprite?",
        "confirm_sprite_refs": "Delete this sprite and its {n} referenced point(s)?",
        "copied": "Sprite copied (with its referenced point). Ctrl+V pastes it.",
        "add_point": "+ Referenced point", "remove_point": "− Referenced point",
        "stack": "Objects at this position:",
        "cell_title": "Cell ({x}, {y})",
        "tab_objects": "Objects", "tab_tiles": "Tiles",
        "tile_types_btn": "TILE SETTINGS…", "tile_types_tip": "What each tile does (enemy blocks, doors, items, damage...) and the game attributes about tiles.",
        "tile_types_applied": "Tile settings applied.", "tile_types_missing": "The map has no «tiles» tileset.",
        "screen_props": "SCREEN PROPERTIES…", "screen_props_title": "Screen {n} properties",
        "screen_props_hint": "Screen attributes (music, darkness, boss...). Stored in an attributes object inside the screen.",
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
        "help_tiles": "Paint with the left button (drag) and erase with the right one. Pick the tile in the palette: "
                      "dragging (or Shift+click) picks several and they are placed at once.",
        "tiles_by_two": "Place 2 by 2",
        "tiles_by_two_tip": "The picked tiles are placed in rows of 2: the first 2 on top and the next ones below "
                            "(e.g. a key of 4 tiles stored one after another).",
        "help_objects": "Left click: select an object, or place the sprite picked in the palette. Drag to move it "
                        "(snaps to 8 px). Right click: delete the object.",
        "screens": "SCREENS", "palette": "PALETTE",
        "sets": {"tiles": "Tiles", "dark tileset": "Dark tiles", "sprites": "Sprites", "sprites alt": "Alt sprites"},
        "grid": "GRID", "grid_tip": "Character grid (8x8) of the Spectrum screen",
        "panel_none": "Click an object to see its data.",
        "screen_title": "Screen {n} · {title}",
        "object_title": "Object {name} · {kind}",
        "maps_btn": "MAPS…", "maps_tip": "Full map or game map, with grid size and image export.", "maps_title": "Maps",
        "export_img": "EXPORT IMAGE…", "export_img_tip": "Saves the whole map as a high resolution PNG (no enemy paths or property objects).",
        "export_img_title": "Export the map to an image", "exported_img": "Map exported: {path} ({w}×{h}, scale ×{scale})",
        "export_img_error": "Could not save the image: {path}",
        "edit_text": "Value of \"{name}\"", "edit_text_tip": "Double-click to edit the text",
        "text_pos": "Column {col} · line {line} · {count} characters",
        "wrap": "Visual wrap:", "wrap_off": "no wrap", "wrap_suffix": " characters",
        "wrap_tip": "Breaks the lines at that number of characters only for viewing (e.g. the width of a screen text). The saved text does not change.",
        "objects_here": "Objects on the screen:", "texts_here": "Texts on the screen:", "none_selected": "— none —",
        "kind_tile": "gid {gid}", "kind_marker": "point {type}",
        "props": "Properties", "key": "Key", "type": "Type", "value": "Value",
        "add_prop": "+ PROPERTY", "remove_prop": "− PROPERTY", "apply": "APPLY", "delete": "DELETE OBJECT",
        "name": "Name:", "x": "X:", "y": "Y:",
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
    """Tileset completo: al pulsar un tile emite su indice dentro del tileset. Con multi, arrastrando (o con
    Mayusculas+clic) se elige un rectangulo de tiles: selected es la esquina donde se empezo y last la otra."""
    picked = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.image = None
        self.tw = self.th = TILE
        self.columns = 1
        self.count = 0
        self.selected = -1
        self.last = -1
        self.multi = False
        self.dragging = False
        self.zoom = ZOOM              # se ajusta al ancho del panel (sin scroll horizontal)

    def setSet(self, image, ts):
        self.image = image
        self.tw, self.th = ts.tileWidth, ts.tileHeight
        self.columns = ts.columns
        self.count = ts.tilecount
        rows = (self.count + self.columns - 1) // self.columns
        self.fitWidth()
        self.update()

    def fitWidth(self):
        """Zoom para que el tileset quepa a lo ancho; el alto sigue al zoom (scroll vertical si hace falta)."""
        self.zoom = max(0.5, self.width() / max(1, self.columns * self.tw))
        rows = (self.count + self.columns - 1) // self.columns
        self.setMinimumHeight(int(rows * self.th * self.zoom + 0.999))

    def resizeEvent(self, _event):
        self.fitWidth()

    def setSelected(self, index, last=None):
        self.selected = index
        self.last = index if last is None else last
        self.update()

    def selectionRect(self):
        """(col, fila, ancho, alto) de los tiles elegidos."""
        a, b = self.selected, self.last if 0 <= self.last < self.count else self.selected
        c0, c1 = sorted((a % self.columns, b % self.columns))
        r0, r1 = sorted((a // self.columns, b // self.columns))
        return c0, r0, c1 - c0 + 1, r1 - r0 + 1

    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#000000"))
        if self.image is not None and not self.image.isNull():
            for i in range(self.count):
                col, row = i % self.columns, i // self.columns
                dst = QRectF(col * self.tw * self.zoom, row * self.th * self.zoom, self.tw * self.zoom, self.th * self.zoom)
                src = QRectF(col * self.tw, row * self.th, self.tw, self.th)
                p.drawImage(dst, self.image, src)
        if 0 <= self.selected < self.count:
            col, row, w, h = self.selectionRect()
            p.setPen(QPen(QColor(colors()["accent"]), 2))
            p.drawRect(QRectF(col * self.tw * self.zoom + 1, row * self.th * self.zoom + 1,
                              w * self.tw * self.zoom - 2, h * self.th * self.zoom - 2))
        p.end()

    def indexAt(self, pos):
        col = int(pos.x() // (self.tw * self.zoom))
        row = int(pos.y() // (self.th * self.zoom))
        index = row * self.columns + col
        return index if 0 <= col < self.columns and 0 <= index < self.count else None

    def mousePressEvent(self, event):
        if self.image is None or event.button() != Qt.MouseButton.LeftButton:
            return
        index = self.indexAt(event.position())
        if index is None:
            return
        if self.multi and event.modifiers() & Qt.KeyboardModifier.ShiftModifier and 0 <= self.selected < self.count:
            self.last = index
        else:
            self.selected = self.last = index
            self.dragging = self.multi
        self.update()
        self.picked.emit(self.selected)

    def mouseMoveEvent(self, event):
        if not self.dragging:
            return
        index = self.indexAt(event.position())
        if index is not None and index != self.last:
            self.last = index
            self.update()
            self.picked.emit(self.selected)

    def mouseReleaseEvent(self, _event):
        self.dragging = False


class MapCanvas(QWidget):
    """Lienzo: la pantalla actual del Spectrum (32x24 caracteres) o, en modo mapa completo, todas las
    pantallas en su rejilla. Todo se dibuja en coordenadas del Spectrum (caracteres de 8 px);
    toCanvas/toMap convierten entre pixeles del mapa (los de maps.tmx) y pixeles del lienzo."""

    GAP = 12                  # separacion entre pantallas en el mapa completo

    def __init__(self, editor, mapMode=None):
        """mapMode: None = la pantalla que se edita; "overview" = mapa completo; "gamemap" = mapa del juego
        (los dos viven en el popup de mapas, y pulsar una habitacion llama a onPick(key))."""
        super().__init__()
        self.editor = editor
        self.mapMode = mapMode
        self.onPick = None
        self.zoom = ZOOM
        self.layout = []      # mapa completo: (pantalla, x, y) en pixeles del lienzo
        self.hover = None     # pixel del mapa bajo el raton (para ver el bloque de tiles antes de ponerlo)
        self.setMouseTracking(mapMode is None)
        self.setFixedSize(round(CHARS_W * TILE * ZOOM), round(CHARS_H * TILE * ZOOM))

    def fit(self, width, height):
        """Ajusta el zoom y el tamano del lienzo al area disponible (manteniendo la proporcion)."""
        ed = self.editor
        if ed.tmx is None:
            return
        if self.mapMode == "overview":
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
        if self.mapMode is not None:          # mapas del popup: pulsar una habitacion la edita
            key = self.screenAt(pos.x(), pos.y()) if self.mapMode == "overview" else self.gameMapRoomAt(pos.x(), pos.y())
            if key is not None and self.onPick is not None:
                self.onPick(key)
            return
        ed.onPress(*self.toMap(pos.x(), pos.y()), event.button())

    def mouseMoveEvent(self, event):
        if self.mapMode is None and self.editor.key is not None:
            self.hover = self.toMap(event.position().x(), event.position().y())
            self.editor.onMove(*self.hover)
            if self.editor.mode == "tiles":
                self.update()

    def leaveEvent(self, _event):
        if self.hover is not None:
            self.hover = None
            self.update()

    def mouseReleaseEvent(self, _event):
        if self.mapMode is None and self.editor.key is not None:
            self.editor.onRelease()

    def paintEvent(self, _event):
        ed = self.editor
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#000000"))
        if ed.tmx is None or ed.key is None:
            p.end()
            return
        if self.mapMode == "gamemap":
            self._paintGameMap(p)
            p.end()
            return
        if self.mapMode == "overview":
            for key, x, y in self.layout:
                self._paintScreen(p, key, x, y, self.zoom, grid=False)
                self._paintNumber(p, key, x, y, current=(key == ed.key))
        else:
            self._paintScreen(p, ed.key, 0, 0, self.zoom, grid=ed.gridOn, selected=True)
            self._paintStamp(p)
        p.end()

    def _paintStamp(self, p):
        """Pestaña Tiles: el bloque elegido en la paleta, semitransparente, donde se pondria al pulsar."""
        ed = self.editor
        if self.hover is None or ed.mode != "tiles" or ed.readOnly:
            return
        place = ed.stampAt(*self.hover)
        if place is None:
            return
        col, row, block = place
        cell = TILE * self.zoom
        x0, y0 = self.toCanvas((ed.key[0] + col) * TILE, (ed.key[1] + row) * TILE, ed.key, 0, 0, self.zoom)
        p.setOpacity(0.65)
        for dy, gids in enumerate(block):
            for dx, gid in enumerate(gids):
                if ed.inside(col + dx, row + dy):
                    self._drawGid(p, gid & FLIP_MASK, QRectF(x0 + dx * cell, y0 + dy * cell, cell, cell))
        p.setOpacity(1)
        w, h = max(len(r) for r in block), len(block)
        p.setPen(QPen(QColor(colors()["accent"]), 1, Qt.PenStyle.DashLine))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(x0, y0, w * cell - 1, h * cell - 1))

    def gameMapCells(self):
        """Habitacion -> celda (columna, fila) del mapa del juego, como pathDraw de draw.bas:
        una celda por pantalla, en gameMapXAdjustment/gameMapYAdjustment; con gameMapSeparatedRooms, paso 2."""
        ed = self.editor
        cols = len(ed.tmx.grid()[0])
        step = 2 if getGameAttribute("gameMapSeparatedRooms", False, MAPS_FILE) in (True, "true", 1) else 1
        adjX = int(getGameAttribute("gameMapXAdjustment", 14, MAPS_FILE))
        adjY = int(getGameAttribute("gameMapYAdjustment", 10, MAPS_FILE))
        cells = {}
        for index, key in enumerate(ed.tmx.chunkKeys()):
            cells[key] = (adjX + (index % cols) * step, adjY + (index // cols) * step)
        return cells

    def gameMapRoomAt(self, px, py):
        cell = TILE * self.zoom
        col, row = int(px // cell), int(py // cell)
        for key, (x, y) in self.gameMapCells().items():
            if (x, y) == (col, row):
                return key
        return None

    def _paintGameMap(self, p):
        ed, c = self.editor, colors()
        cell = TILE * self.zoom
        mark = str(getGameAttribute("gameMapCurrentChar", "X", MAPS_FILE))[:1] or "X"
        background = ed.gameMapBackground()
        if background is not None:
            p.drawImage(QRectF(0, 0, CHARS_W * cell, CHARS_H * cell), background)
        for key, (x, y) in self.gameMapCells().items():
            rect = QRectF(x * cell, y * cell, cell, cell)
            current = key == ed.key
            p.fillRect(rect, QColor(c["accent"]) if current else QColor("#3a3a3a"))
            p.setPen(QColor("#000000"))
            if current:
                p.drawText(rect, Qt.AlignmentFlag.AlignCenter, mark)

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
        alt = ed.tilesAlternative(key)
        for row in range(h):
            for col in range(w):
                gid = tmx.getTile(key, col, row) & FLIP_MASK
                if gid:
                    self._drawGid(p, gid, QRectF(playX + col * cell, playY + row * cell, cell, cell), alt)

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

    def paintClean(self, p, key, ox, oy, z, sprites):
        """Para exportar: solo el area de juego de la pantalla con su origen en (ox, oy). Primero los
        tiles (sprites=False) y luego los sprites (sprites=True), sin marcas, rejilla ni trayectorias."""
        tmx = self.editor.tmx
        cell = TILE * z
        if not sprites:
            w, h = tmx.chunkSize(key)
            alt = self.editor.tilesAlternative(key)
            for row in range(h):
                for col in range(w):
                    gid = tmx.getTile(key, col, row) & FLIP_MASK
                    if gid:
                        self._drawGid(p, gid, QRectF(ox + col * cell, oy + row * cell, cell, cell), alt)
            return
        for _group, obj in tmx.objectsIn(key):
            if obj.get("gid") is None:
                continue                 # puntos, textos y atributos de pantalla no se ven en el juego
            x0, y0, rw, rh = self._rectOf(obj)
            self._drawGid(p, int(obj.get("gid")) & FLIP_MASK,
                          QRectF(ox + (x0 - key[0] * TILE) * z, oy + (y0 - key[1] * TILE) * z, rw * z, rh * z))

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

    def _drawGid(self, p, gid, dst, alt=False):
        """alt: pantalla con tilesAlternative (o dark sin lanternHalo), los tiles de "tiles" se dibujan con los de
        "dark tileset" (como el juego)."""
        ts = self.editor.tmx.tilesetOf(gid)
        index = ts.index(gid) if ts else 0
        if alt and ts is not None and ts.name == "tiles":
            dark = next((t for t in self.editor.tmx.tilesets if t.name == "dark tileset"), None)
            darkImage = self.editor.image(dark) if dark is not None else None
            if darkImage is not None and not darkImage.isNull() and index < dark.tilecount:
                ts = dark
        image = self.editor.image(ts) if ts else None
        if image is None or image.isNull():
            p.fillRect(dst, QColor(255, 0, 255))
            return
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


class CharRuler(QWidget):
    """Regla sobre el editor de texto: una marca por caracter, mas larga y con el numero cada 5.
    Sigue al desplazamiento horizontal del editor (fuente de ancho fijo)."""

    def __init__(self, edit):
        super().__init__()
        self.edit = edit
        self.setFont(edit.font())
        self.setFixedHeight(self.fontMetrics().height() + 8)
        edit.horizontalScrollBar().valueChanged.connect(self.update)

    def paintEvent(self, _event):
        c = colors()
        p = QPainter(self)
        fm = self.fontMetrics()
        charW = fm.horizontalAdvance("0")
        # x del primer caracter: margen del documento + posicion del viewport - desplazamiento horizontal
        x0 = self.edit.viewport().x() + self.edit.document().documentMargin() \
            - self.edit.horizontalScrollBar().value()
        bottom = self.height() - 1
        p.setPen(QColor(c["muted"]))
        col = 0
        while True:
            x = x0 + col * charW
            if x > self.width():
                break
            if x >= 0:
                n = col + 1
                tick = 8 if n % 5 == 0 else 3
                p.drawLine(int(x + charW / 2), bottom, int(x + charW / 2), bottom - tick)
                if n % 5 == 0:
                    text = str(n)
                    p.drawText(int(x + charW / 2 - fm.horizontalAdvance(text) / 2), fm.ascent(), text)
            col += 1
        p.end()


class TextValueDialog(QDialog):
    """Popup para editar el valor de texto de una propiedad (cabe un texto largo).
    Fuente de ancho fijo, regla para contar caracteres y ajuste visual opcional a N columnas
    (solo se ve partido: el texto guardado no lleva saltos)."""

    def __init__(self, parent, texts, name, value, readOnly):
        super().__init__(parent)
        self.texts = texts
        self.setWindowTitle(texts["edit_text"].format(name=name or "?"))
        self.resize(560, 280)
        layout = QVBoxLayout(self)
        layout.setSpacing(2)
        self.edit = QTextEdit()
        self.edit.setAcceptRichText(False)
        self.edit.setFont(monoFont())
        self.edit.setPlainText(value)
        self.edit.setWordWrapMode(QTextOption.WrapMode.WrapAnywhere)   # corta en la columna exacta
        self.edit.setReadOnly(readOnly)
        layout.addWidget(CharRuler(self.edit))
        layout.addWidget(self.edit, 1)
        self.posLabel = label("", "muted")
        layout.addWidget(self.posLabel)
        self.edit.cursorPositionChanged.connect(self.updatePos)
        self.edit.textChanged.connect(self.updatePos)
        # abajo a la izquierda: ajuste visual (se recuerda entre usos)
        bottom = QHBoxLayout()
        bottom.addWidget(label(texts["wrap"]))
        self.wrapSpin = QSpinBox()
        self.wrapSpin.setRange(0, 255)
        self.wrapSpin.setSpecialValueText(texts["wrap_off"])
        self.wrapSpin.setSuffix(texts["wrap_suffix"])
        self.wrapSpin.setToolTip(texts["wrap_tip"])
        self.wrapSpin.setValue(QSettings("zx-infinity", "map_editor").value("text_wrap", 0, type=int))
        self.wrapSpin.valueChanged.connect(self.setWrap)
        bottom.addWidget(self.wrapSpin)
        bottom.addStretch(1)
        if readOnly:
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        else:
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        bottom.addWidget(buttons)
        layout.addLayout(bottom)
        self.setWrap(self.wrapSpin.value())
        self.edit.setFocus()

    def setWrap(self, columns):
        QSettings("zx-infinity", "map_editor").setValue("text_wrap", columns)
        if columns:
            self.edit.setLineWrapMode(QTextEdit.LineWrapMode.FixedColumnWidth)
            self.edit.setLineWrapColumnOrWidth(columns)
        else:
            self.edit.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.updatePos()

    def updatePos(self):
        """Columna y linea visuales (con ajuste, las de la linea partida) y total de caracteres."""
        cursor = self.edit.textCursor()
        block = cursor.block()
        pos = cursor.positionInBlock()
        line, col = cursor.blockNumber(), pos
        layout = block.layout()
        if layout is not None and layout.lineCount():
            visual = layout.lineForTextPosition(pos)
            if visual.isValid():
                col = pos - visual.textStart()
            # lineas visuales de los bloques anteriores + la de este bloque
            line = sum(max(1, b.layout().lineCount()) for b in self.blocksBefore(block)) + max(0, visual.lineNumber())
        self.posLabel.setText(self.texts["text_pos"].format(
            col=col + 1, line=line + 1, count=len(self.edit.toPlainText())))

    def blocksBefore(self, block):
        b = self.edit.document().begin()
        while b.isValid() and b != block:
            yield b
            b = b.next()

    def value(self):
        return self.edit.toPlainText()


class ScreenPropsDialog(QDialog):
    """Popup con las propiedades (atributos) de la pantalla actual. Al aceptar se aplican al mapa
    (pendientes de guardar); si la pantalla no tenia objeto de atributos se crea."""

    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        t = editor.texts
        n = editor.screenNumber(editor.key)
        self.setWindowTitle(t["screen_props_title"].format(n=n))
        self.resize(560, 480)
        layout = QVBoxLayout(self)
        layout.addWidget(label(t["screen_title"].format(n=n, title=editor.screenTitle(editor.key) or t["empty"]),
                               "heading", wrap=True))
        layout.addWidget(label(t["screen_props_hint"], "muted", wrap=True))
        self.table = editor.newPropTable()
        attrs = editor.tmx.screenAttributes(editor.key)
        if attrs is not None:
            for prop in editor.tmx.properties(attrs):
                editor.appendPropRow(self.table, prop.get("name", ""), prop.get("value", ""), prop.get("type", "string"))
        layout.addWidget(self.table, 1)
        if editor.readOnly:
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            buttons.rejected.connect(self.reject)
        else:
            row = QHBoxLayout()
            row.addWidget(button(t["add_prop"], None, lambda: editor.addPropertyTo(self.table, "screen")))
            row.addWidget(button(t["remove_prop"], None, lambda: editor.removePropertyFrom(self.table)))
            layout.addLayout(row)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.button(QDialogButtonBox.StandardButton.Ok).setText(t["apply"])
            buttons.accepted.connect(self.applyProps)
            buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def applyProps(self):
        editor = self.editor
        props = editor.readProps(self.table)
        if props is None:
            return                      # valor no valido: se avisa y el popup sigue abierto
        attrs = editor.tmx.screenAttributes(editor.key)
        if attrs is None and not props:
            self.accept()
            return
        editor.tmx.pushUndo()
        if attrs is None:
            attrs = editor.tmx.ensureScreenAttributes(editor.key)
        editor.tmx.setProperties(attrs, props)
        self.accept()
        editor.afterChange(editor.texts["applied"])


class MapsDialog(QDialog):
    """Popup de mapas: el mapa completo o el mapa del juego (dos opciones), con tamano de la rejilla
    y exportar imagen. Pulsar una habitacion la abre para editarla y cierra el popup."""

    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        t = editor.texts
        self.setWindowTitle(t["maps_title"])
        self.resize(940, 780)
        layout = QVBoxLayout(self)

        options = QHBoxLayout()
        self.overviewRadio = QRadioButton(t["overview"])
        self.overviewRadio.setToolTip(t["overview_tip"])
        self.gameMapRadio = QRadioButton(t["gamemap"])
        self.gameMapRadio.setToolTip(t["gamemap_tip"])
        group = QButtonGroup(self)
        group.addButton(self.overviewRadio)
        group.addButton(self.gameMapRadio)
        options.addWidget(self.overviewRadio)
        options.addWidget(self.gameMapRadio)
        options.addStretch(1)
        layout.addLayout(options)

        self.canvas = MapCanvas(editor, "overview")
        self.canvas.onPick = self.pick
        self.scroll = FitScrollArea(self.canvas.fit)
        self.scroll.setWidget(self.canvas)
        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.scroll, 1)

        actions = QHBoxLayout()
        self.sizeBtn = button(t["resize_btn"], None, self.changeSize)
        self.sizeBtn.setEnabled(not editor.readOnly)        # cambiar el tamano es editar: en solo lectura no
        self.exportBtn = button(t["export_img"], None, editor.exportImage)
        self.exportBtn.setToolTip(t["export_img_tip"])
        actions.addWidget(self.sizeBtn)
        actions.addWidget(self.exportBtn)
        actions.addStretch(1)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        actions.addWidget(close)
        layout.addLayout(actions)

        self.overviewRadio.toggled.connect(lambda on: self.setMode("overview") if on else None)
        self.gameMapRadio.toggled.connect(lambda on: self.setMode("gamemap") if on else None)
        self.overviewRadio.setChecked(True)

    def setMode(self, mode):
        self.canvas.mapMode = mode
        self.canvas.fit(*self.viewport())
        self.canvas.update()

    def viewport(self):
        return self.scroll.viewport().width(), self.scroll.viewport().height()

    def pick(self, key):
        self.editor.setScreen(key)
        self.accept()

    def changeSize(self):
        self.editor.resizeGrid()             # confirma y aplica; el mapa de esta ventana se ajusta de nuevo
        self.canvas.fit(*self.viewport())
        self.canvas.update()


class MapEditor(EditorPage):
    def __init__(self, app, parent=None):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"], parent)
        self.tmx = None
        self.key = None
        # se puede desbloquear desde la cabecera; con "No volver a preguntar" ya se abre desbloqueado
        self.readOnly = READ_ONLY and not self.unlockRemembered()
        self.mode = "tiles"
        self.target = None            # objeto (o atributos de pantalla) que edita el panel
        self.cell = None              # celda (ax, ay) seleccionada en la pestaña Tiles
        self.clipboard = None         # (sprite, puntos referenciados) copiados con Ctrl+C
        self.lastPoint = None         # ultimo clic en la pestaña Objetos: donde se pega
        self.selectedGid = {"tiles": None, "objects": None}
        self.tileSelection = None     # (conjunto, primero, ultimo) de los tiles elegidos en la paleta
        self.tileBlock = None         # gids que se ponen a la vez, por filas
        self.stroke = None
        self.gridOn = True
        self._viewport = (760, 700)
        self._images = {}
        self._backgrounds = {}
        try:
            self.tmx = TmxMap(MAPS_FILE)
        except (OSError, TmxError, ET.ParseError) as e:
            self.body.addWidget(label(self.texts["error_load"].format(error=e), "error", wrap=True))
            return
        self._buildUi()
        self.setScreen(self.lastScreen())
        self.saveBtn = self.addFooterButton(self.texts["save"], "primary", self.save)
        self.saveBuildBtn = self.addFooterButton(self.texts["save_build"], "primary",
                                                 lambda: self.app.save_and_build(self.save))
        self.undoBtn = self.addFooterButton(self.texts["undo"], None, self.undo, left=True)
        self.screenPrevBtn = self.addFooterButton("◀", None, lambda: self.stepScreen(-1), left=True)
        self.footerLeft.addWidget(self.screenCombo)
        self.screenNextBtn = self.addFooterButton("▶", None, lambda: self.stepScreen(1), left=True)
        self.screenPropsBtn = self.addFooterButton(self.texts["screen_props"], None, self.openScreenProps, left=True)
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
        mapsBtn = button(self.texts["maps_btn"], None, self.openMaps)
        mapsBtn.setToolTip(self.texts["maps_tip"])
        self.headerLayout.addWidget(mapsBtn)
        self.lockBtn = button("", None, self.toggleReadOnly)
        self.headerLayout.addWidget(self.lockBtn)

        columns = QHBoxLayout()
        columns.setSpacing(14)

        # izquierda: propiedades del objeto o celda seleccionados (las dos pestañas usan el mismo panel)
        self.propsBox = self._propertiesTab()
        propsPanel = floatingPanel(QFrame())
        propsLayout = QVBoxLayout(propsPanel)
        propsLayout.setContentsMargins(14, 12, 14, 14)
        propsLayout.addWidget(self.propsBox, 1)
        propsPanel.setFixedWidth(340)
        columns.addWidget(propsPanel)

        # centro: la pantalla actual
        self.canvas = MapCanvas(self)
        canvasScroll = FitScrollArea(self.fitCanvas)
        canvasScroll.setWidget(self.canvas)
        canvasScroll.setWidgetResizable(False)
        canvasScroll.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        columns.addWidget(canvasScroll, 1)

        # derecha: un panel flotante con dos pestañas (las propiedades de pantalla van en un popup).
        # La paleta se coloca en la pestaña activa (una sola instancia).
        panel = floatingPanel(QFrame())
        panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        sideLayout = QVBoxLayout(panel)
        sideLayout.setContentsMargins(14, 12, 14, 14)
        sideLayout.setSpacing(8)
        self.paletteBox = self._paletteTab()
        self.tabs = QTabWidget()
        self.pageLayouts = []
        for name in ("tab_objects", "tab_tiles"):
            page = QWidget()
            layout = QVBoxLayout(page)
            layout.setContentsMargins(0, 8, 0, 0)
            layout.setSpacing(8)
            layout.addStretch(1)
            self.pageLayouts.append(layout)
            self.tabs.addTab(page, self.texts[name])
        self.tabs.setCurrentIndex(1)          # al abrir, la pestaña TILES (modo por defecto)
        self.tabs.currentChanged.connect(self.onTabChanged)
        sideLayout.addWidget(self.tabs, 1)
        self.onTabChanged(self.tabs.currentIndex())

        sideScroll = QScrollArea()
        sideScroll.setWidget(panel)
        sideScroll.setWidgetResizable(True)
        sideScroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)   # todo se ajusta al ancho
        sideScroll.setFrameShape(QFrame.Shape.NoFrame)
        sideScroll.setFixedWidth(380)
        sideScroll.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        columns.addWidget(sideScroll)

        self.body.addLayout(columns, 1)

    def setReadOnly(self, on):
        """Bloquea o desbloquea la edicion: botones, campos de propiedades y la insignia de cabecera."""
        self.readOnly = on
        t = self.texts
        for btn in [self.addPropBtn, self.removePropBtn, self.applyBtn, self.deleteBtn]:
            btn.setEnabled(not on)
        for widget in (self.nameEdit, self.xSpin, self.ySpin):
            widget.setReadOnly(on)
        self.propTable.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers if on else
                                       QAbstractItemView.EditTrigger.DoubleClicked |
                                       QAbstractItemView.EditTrigger.EditKeyPressed)
        self.badgeLabel.setText(t["badge"] if on else t["badge_edit"])
        self.lockBtn.setText(t["unlock"] if on else t["lock"])
        self.saveBtn.setVisible(not on)
        self.saveBuildBtn.setVisible(not on)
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
            # bloquear olvida el "No volver a preguntar": al desbloquear vuelve a salir el aviso
            # y el editor se abre de nuevo en solo lectura
            QSettings("zx-infinity", "map_editor").remove("unlock_remembered")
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
        return container

    def _paletteTab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        # objetos de la pantalla (Objetos) o textos (Tiles): elegir uno lo selecciona en el lienzo y al reves
        self.objectComboLabel = label("", "muted")
        layout.addWidget(self.objectComboLabel)
        self.objectCombo = QComboBox()
        self.objectCombo.currentIndexChanged.connect(self.onObjectPicked)
        layout.addWidget(self.objectCombo)
        self.setCombo = QComboBox()          # los conjuntos dependen de la pestaña (ver fillSets)
        self.setCombo.currentIndexChanged.connect(self.onSetChanged)
        layout.addWidget(self.setCombo)
        self.palette = TilePalette()
        self.palette.picked.connect(self.onPalettePicked)
        scroll = QScrollArea()
        scroll.setWidget(self.palette)
        scroll.setWidgetResizable(True)          # la paleta se ajusta al ancho: sin scroll horizontal
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFixedHeight(260)
        layout.addWidget(scroll)
        self.byTwoCheck = QCheckBox(self.texts["tiles_by_two"])
        self.byTwoCheck.setToolTip(self.texts["tiles_by_two_tip"])
        self.byTwoCheck.toggled.connect(lambda _on: self.updateTileBlock())
        layout.addWidget(self.byTwoCheck)
        self.helpLabel = label("", "muted", wrap=True)
        layout.addWidget(self.helpLabel)
        # solo en la pestaña Tiles (ver onTabChanged)
        self.tileTypesBtn = button(self.texts["tile_types_btn"], None, self.openTileTypes,
                                   tooltip=self.texts["tile_types_tip"])
        layout.addWidget(self.tileTypesBtn)
        return tab

    def onTabChanged(self, index):
        """La pestaña decide el modo: objetos (sprites) o tiles."""
        self.target = None               # al cambiar de pestaña se deselecciona
        self.cell = None
        for layout in self.pageLayouts:
            layout.removeWidget(self.paletteBox)
        self.mode = "objects" if index == 0 else "tiles"
        self.pageLayouts[index].insertWidget(0, self.paletteBox)   # arriba: debajo queda el estiramiento
        self.paletteBox.show()
        self.tileTypesBtn.setVisible(index == 1)
        self.byTwoCheck.setVisible(index == 1)
        self.fillSets(OBJECT_SET_NAMES if index == 0 else TILE_SET_NAMES)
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

        self.propTable = self.newPropTable()
        self.propTable.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        layout.addWidget(self.propTable, 1)

        btnRow = QHBoxLayout()
        self.addPropBtn = button(self.texts["add_prop"], None, self.addProperty)
        self.removePropBtn = button(self.texts["remove_prop"], None, self.removeProperty)
        btnRow.addWidget(self.addPropBtn)
        btnRow.addWidget(self.removePropBtn)
        layout.addLayout(btnRow)

        self.pointBtn = button("", None, self.togglePoint)     # punto de recorrido de un sprite
        layout.addWidget(self.pointBtn)
        actionRow = QHBoxLayout()
        self.applyBtn = button(self.texts["apply"], "primary", self.apply)
        self.deleteBtn = button(self.texts["delete"], "danger", self.deleteTarget)
        actionRow.addWidget(self.applyBtn)
        actionRow.addWidget(self.deleteBtn)
        layout.addLayout(actionRow)
        return tab

    def newPropTable(self):
        """Tabla nombre / tipo / valor (panel de objetos y popup de propiedades de pantalla)."""
        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels([self.texts["key"], self.texts["type"], self.texts["value"]])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers if self.readOnly else
                              QAbstractItemView.EditTrigger.DoubleClicked |
                              QAbstractItemView.EditTrigger.EditKeyPressed)
        table.cellDoubleClicked.connect(lambda row, col: self.editTextValue(table, row) if col == 2 else None)
        return table

    def loadingScreen(self):
        """Pantalla de carga del juego (loading_<idioma> o loading, .scr o .png) o None."""
        lang = str(getGameAttribute("gameLanguage", "en", MAPS_FILE)).lower()
        for name in ("loading_" + lang, "loading"):
            for ext in (".scr", ".png"):
                path = os.path.join(SCREENS_FOLDER, name + ext)
                if os.path.isfile(path):
                    return renderScreen(path)
        return None

    def exportImage(self):
        """Mapa completo a PNG: las areas de juego de todas las pantallas juntas, ampliadas sin suavizar
        (hasta x4; menos si el mapa es muy grande) y sin trayectorias ni objetos de propiedades."""
        t = self.texts
        projectDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(MAPS_FILE))))
        path, _filter = QFileDialog.getSaveFileName(self, t["export_img_title"],
                                                    os.path.join(projectDir, "map.png"), "PNG (*.png)")
        if not path:
            return
        if not path.lower().endswith(".png"):
            path += ".png"
        xs, ys = self.tmx.grid()
        sizes = [self.tmx.chunkSize(key) for key in self.tmx.chunkKeys()]
        cellW, cellH = max(w for w, _h in sizes) * TILE, max(h for _w, h in sizes) * TILE
        width, height = len(xs) * cellW, len(ys) * cellH
        loading = self.loadingScreen()
        gameMap = self._scrImage(["gamemap"])          # mapa in game (gamemap.scr): si existe, a la derecha
        name, version = str(getGameAttribute("gameName", "", MAPS_FILE) or ""), \
            "v" + formatSemver(getProjectVersion())
        # cabecera: pantalla de carga a la izquierda, nombre y version centrados (letra a doble tamano)
        # y mapa in game a la derecha
        margin = TILE
        textW = max(len(name), len(version)) * TILE * 2
        leftW = SCR_W if loading is not None else 0
        rightW = SCR_W if gameMap is not None else 0
        headerH = (SCR_H if (loading is not None or gameMap is not None) else TILE * 6) + margin
        width = max(width, leftW + (margin if leftW else 0) + textW + (margin if rightW else 0) + rightW)
        scale = max(1, min(4, 16000 // max(width, height + headerH)))   # limite razonable de tamano
        image = QImage(width * scale, (height + headerH) * scale, QImage.Format.Format_RGB32)
        image.fill(QColor("#000000"))
        p = QPainter(image)
        if loading is not None:
            p.drawImage(QRectF(0, 0, SCR_W * scale, SCR_H * scale), loading)
        if gameMap is not None:
            p.drawImage(QRectF((width - SCR_W) * scale, 0, SCR_W * scale, SCR_H * scale), gameMap)
        # el texto se centra en el hueco que queda entre las dos pantallas
        freeLeft = leftW + (margin if leftW else 0)
        freeRight = width - rightW - (margin if rightW else 0)
        centerX = (freeLeft + freeRight) / 2 * scale
        char = TILE * 2 * scale
        blockH = char * (2 if name else 1) + (TILE * scale if name else 0)
        y = ((headerH - margin) * scale - blockH) // 2
        fontData = projectFontData()
        for text in ([name] if name else []) + [version]:
            x = int(centerX - len(text) * char / 2)
            for i, ch in enumerate(text):
                code = ord(ch) if 32 <= ord(ch) <= 127 else ord("?")
                paintChar(p, QRect(x + i * char, y, char, char), code, fontData,
                          QColor("#ffffff"), QColor("#000000"))
            y += char + TILE * scale
        top = headerH * scale
        for sprites in (False, True):     # los sprites encima de los tiles de todas las pantallas
            for key in self.tmx.chunkKeys():
                self.canvas.paintClean(p, key, xs.index(key[0]) * cellW * scale,
                                       top + ys.index(key[1]) * cellH * scale, scale, sprites)
        p.end()
        if not image.save(path, "PNG"):
            error(self, t["title"], t["export_img_error"].format(path=path))
            return
        self.setStatus(t["exported_img"].format(path=path, w=image.width(), h=image.height(), scale=scale), "ok")

    def openTileTypes(self):
        ts = self._tileset("tiles")
        if ts is None:
            error(self, self.texts["title"], self.texts["tile_types_missing"])
            return
        TileTypesDialog(self, ts, self.image(ts)).exec()

    def openScreenProps(self):
        if self.key is not None:
            ScreenPropsDialog(self).exec()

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

    def openMaps(self):
        """Popup con los dos mapas (completo y del juego), el tamano de la rejilla y exportar imagen."""
        if self.tmx is not None and self.key is not None:
            MapsDialog(self).exec()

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
        self.palette.multi = self.mode == "tiles"
        sel = self.tileSelection
        if self.mode == "tiles" and sel is not None and sel[0] == ts.name:
            self.palette.setSelected(sel[1], sel[2])
            return
        selected = self.selectedGid[self.mode]
        self.palette.setSelected(ts.index(selected) if selected is not None and ts.contains(selected) else -1)

    def onPalettePicked(self, index):
        ts = self._tileset(self.setCombo.currentData())
        if ts is not None:
            self.selectedGid[self.mode] = ts.firstgid + index
            if self.mode == "tiles":
                self.tileSelection = (ts.name, self.palette.selected, self.palette.last)
                self.updateTileBlock()

    def updateTileBlock(self):
        """Los gids que se ponen a la vez: el rectangulo elegido en la paleta o, de 2 en 2, sus tiles
        en orden (de izquierda a derecha y de arriba abajo) en filas de 2."""
        sel = self.tileSelection
        ts = self._tileset(sel[0]) if sel is not None else None
        if ts is None:
            self.tileBlock = None
            return
        _name, first, last = sel
        c0, c1 = sorted((first % ts.columns, last % ts.columns))
        r0, r1 = sorted((first // ts.columns, last // ts.columns))
        rows = [[ts.firstgid + r * ts.columns + c for c in range(c0, c1 + 1) if r * ts.columns + c < ts.tilecount]
                for r in range(r0, r1 + 1)]
        rows = [row for row in rows if row]
        if self.byTwoCheck.isChecked():
            flat = [gid for row in rows for gid in row]
            rows = [flat[i:i + 2] for i in range(0, len(flat), 2)]
        self.tileBlock = rows or None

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
        sw = getGameAttribute("layoutSkipWidth", 0, MAPS_FILE)     # gameAttributes.json del proyecto manda sobre maps.tmx
        sh = getGameAttribute("layoutSkipHeight", 0, MAPS_FILE)
        return (sw if isinstance(sw, int) and sw > 0 else 0, sh if isinstance(sh, int) and sh > 0 else 0)

    def background(self, key):
        """Fondo de la pantalla como lo pinta el juego: hud2.scr si la pantalla lo tiene, si no hud.scr."""
        attrs = self.tmx.screenAttributes(key)
        wantsHud2 = attrs is not None and any(p.get("name") == "hud2" and p.get("value") == "true"
                                              for p in self.tmx.properties(attrs))
        return self._scrImage((["hud2"] if wantsHud2 else []) + ["hud"])

    def tilesAlternative(self, key):
        """True si el juego pinta la pantalla con tiles_dark: atributo tilesAlternative, o dark sin lanternHalo."""
        attrs = self.tmx.screenAttributes(key)
        if attrs is None:
            return False
        props = {p.get("name"): p.get("value") for p in self.tmx.properties(attrs)}
        if props.get("tilesAlternative") == "true":
            return True
        return props.get("dark") == "true" and not getGameAttribute("lanternHalo", False, MAPS_FILE)

    def gameMapBackground(self):
        """Fondo del mapa del juego: gamemap.scr, y si no existe hud.scr (como el juego y el editor del HUD)."""
        return self._scrImage(["gamemap", "hud"])

    def _scrImage(self, names):
        """Primer .scr (o sus variantes _<idioma>) que exista de la lista de nombres, como imagen; None si no hay."""
        lang = str(getGameAttribute("gameLanguage", "en", MAPS_FILE)).lower()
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

    def lastScreen(self):
        """Ultima pantalla abierta de este proyecto, o la primera si no hay o ya no existe."""
        keys = self.tmx.chunkKeys()
        key = tuple(self.app.app_settings.get("map_screens", {}).get(PROJECT_NAME) or ())
        return key if key in keys else keys[0]

    def setScreen(self, key):
        self.key = key
        screens = self.app.app_settings.setdefault("map_screens", {})
        if screens.get(PROJECT_NAME) != list(key):
            screens[PROJECT_NAME] = list(key)
            self.app.save_settings()
        self.cell = None
        self.target = None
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

    def objectLabel(self, obj):
        """Texto del objeto en el combo: textos con su celda y contenido; el resto como en el titulo del panel."""
        texts = self.texts
        if obj.get("type") == "text":
            col = int(float(obj.get("x", "0"))) // TILE - self.key[0]
            row = int(float(obj.get("y", "0"))) // TILE - self.key[1]
            props = {p.get("name"): p.get("value", "") for p in self.tmx.properties(obj)}
            lang = str(getGameAttribute("gameLanguage", "en", MAPS_FILE)).lower()
            content = props.get(lang) or next((v for v in props.values() if v), "")
            return f"({col}, {row})" + (f"  {content[:40]}" if content else "")
        kind = texts["kind_tile"].format(gid=obj.get("gid")) if obj.get("gid") is not None \
            else texts["kind_marker"].format(type=obj.get("type") or "")
        return f"{obj.get('name') or ('#' + obj.get('id', ''))} · {kind}"

    def refreshObjectCombo(self):
        """Rellena el combo con los objetos de la pestaña en la pantalla y marca el seleccionado."""
        combo = self.objectCombo
        self.objectComboLabel.setText(self.texts["objects_here" if self.mode == "objects" else "texts_here"])
        combo.blockSignals(True)
        combo.clear()
        combo.addItem(self.texts["none_selected"], None)
        current = 0
        for _group, obj in self.tmx.objectsIn(self.key):
            if obj.get("type") == SCREEN_ATTRIBUTES or not self.fitsTab(obj):
                continue
            combo.addItem(self.objectLabel(obj), obj)
            if obj is self.target:
                current = combo.count() - 1
        combo.setCurrentIndex(current)
        combo.blockSignals(False)

    def onObjectPicked(self, index):
        obj = self.objectCombo.itemData(index)
        self.target = obj
        if self.mode == "tiles":
            self.cell = None if obj is None else (int(float(obj.get("x", "0"))) // TILE,
                                                  int(float(obj.get("y", "0"))) // TILE)
        self.refreshPanel()
        self.canvas.update()

    def refreshPanel(self):
        t, texts = self.target, self.texts
        if self.key is None:
            return
        self.refreshObjectCombo()
        n = self.screenNumber(self.key)
        self.stackWidget.hide()
        self.pointBtn.hide()
        if t is None and self.mode == "tiles" and self.cell is not None:
            self.panelTitle.setText(texts["cell_title"].format(x=self.cell[0], y=self.cell[1]))
            self.panelHint.hide()
            self.xyWidget.hide()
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
            self.applyBtn.setEnabled(False)
            self.deleteBtn.setEnabled(False)
            self.propTable.setRowCount(0)
            self.refreshStatus()
            return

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
            self.appendPropRow(self.propTable, p.get("name", ""), p.get("value", ""), p.get("type", "string"))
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

    def appendPropRow(self, table, name, value, ptype="string"):
        row = table.rowCount()
        table.insertRow(row)
        table.setItem(row, 0, QTableWidgetItem(name))
        typeBox = QComboBox()
        typeBox.addItems(TILED_TYPES)
        typeBox.setCurrentIndex(TILED_TYPES.index(ptype) if ptype in TILED_TYPES else 0)
        typeBox.setEnabled(not self.readOnly)
        table.setCellWidget(row, 1, typeBox)
        self.setValueCell(table, row, name, value, ptype)
        # al cambiar el tipo cambia el control del valor (se conserva el valor que tuviera)
        typeBox.currentTextChanged.connect(lambda newType, box=typeBox: self.onTypeChanged(table, box, newType))

    def setValueCell(self, table, row, name, value, ptype):
        """Control del valor segun el tipo: lista cerrada (enum), check (bool), texto en popup (string)
        o edicion en la celda (int, float, color...)."""
        table.removeCellWidget(row, 2)
        table.setItem(row, 2, None)
        if name in ENUM_VALUES and ptype == "string":      # lista cerrada: desplegable
            combo = QComboBox()
            items = ENUM_VALUES[name] + ([value] if value and value not in ENUM_VALUES[name] else [])
            combo.addItems(items)
            combo.setCurrentIndex(items.index(value) if value in items else 0)
            combo.setEnabled(not self.readOnly)
            table.setCellWidget(row, 2, combo)
        elif ptype == "bool":
            check = QCheckBox()
            check.setChecked(str(value).strip().lower() == "true")
            check.setEnabled(not self.readOnly)
            holder = QWidget()                              # centrado en la celda
            box = QHBoxLayout(holder)
            box.setContentsMargins(0, 0, 0, 0)
            box.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.addWidget(check)
            holder.check = check
            table.setCellWidget(row, 2, holder)
        else:
            item = QTableWidgetItem(value)
            if ptype == "string":                          # se edita en un popup (doble clic)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setToolTip(self.texts["edit_text_tip"])
            table.setItem(row, 2, item)

    def rowOfWidget(self, table, widget, col):
        for row in range(table.rowCount()):
            if table.cellWidget(row, col) is widget:
                return row
        return -1

    def onTypeChanged(self, table, box, newType):
        row = self.rowOfWidget(table, box, 1)
        if row < 0:
            return
        name = table.item(row, 0).text().strip() if table.item(row, 0) else ""
        self.setValueCell(table, row, name, self.propValue(table, row), newType)

    def editTextValue(self, table, row):
        """Doble clic en el valor de una propiedad de texto: se edita en un popup."""
        box = table.cellWidget(row, 1)
        if box is None or box.currentText() != "string" or table.cellWidget(row, 2) is not None:
            return
        item = table.item(row, 2)
        name = table.item(row, 0).text().strip() if table.item(row, 0) else ""
        dialog = TextValueDialog(self, self.texts, name, item.text() if item else "", self.readOnly)
        if dialog.exec() == QDialog.DialogCode.Accepted and not self.readOnly:
            if item is None:
                self.setValueCell(table, row, name, dialog.value(), "string")
            else:
                item.setText(dialog.value())

    def propValue(self, table, row):
        widget = table.cellWidget(row, 2)
        if isinstance(widget, QComboBox):
            return widget.currentText().strip()
        if widget is not None and hasattr(widget, "check"):
            return "true" if widget.check.isChecked() else "false"
        item = table.item(row, 2)
        return item.text().strip() if item else ""

    def addProperty(self):
        if self.target is not None:
            category = categoryOf(self.target)
        else:
            category = "text" if self.cell is not None else None     # celda sin texto: se creara un texto
        self.addPropertyTo(self.propTable, category)

    def addPropertyTo(self, table, category):
        """+ prop: menu con las propiedades que admite el objeto (con su tipo) y que aun no tiene."""
        if self.readOnly:
            return
        present = {table.item(r, 0).text().strip() for r in range(table.rowCount()) if table.item(r, 0)}
        options = [(n, t) for n, t in knownProperties(category, self.tmx.observedProperties())
                   if n not in present] if category else []
        menu = QMenu(self)
        for name, ptype in options:
            action = menu.addAction(f"{name}  ({ptype})")
            action.triggered.connect(lambda _c=False, n=name, t=ptype: self._addNamedRow(table, n, t))
        if options:
            menu.addSeparator()
        other = menu.addAction(self.texts["other_prop"])
        other.triggered.connect(lambda _c=False: self._addBlankRow(table))
        menu.exec(QCursor.pos())

    def _addNamedRow(self, table, name, ptype):
        """Propiedad del catalogo: nombre y tipo fijados, valor inicial valido para ese tipo."""
        row = table.rowCount()
        self.appendPropRow(table, name, ENUM_VALUES[name][0] if name in ENUM_VALUES
                           else {"bool": "false", "int": "0", "float": "0"}.get(ptype, ""), ptype)
        table.setCurrentCell(row, 2)
        widget = table.cellWidget(row, 2)
        if isinstance(widget, QComboBox):
            widget.setFocus()
        elif widget is not None and hasattr(widget, "check"):
            widget.check.setFocus()
        elif ptype == "string":
            self.editTextValue(table, row)
        else:
            table.editItem(table.item(row, 2))

    def _addBlankRow(self, table):
        self.appendPropRow(table, "", "")
        table.setCurrentCell(table.rowCount() - 1, 0)
        table.editItem(table.item(table.rowCount() - 1, 0))

    def removeProperty(self):
        self.removePropertyFrom(self.propTable)

    def removePropertyFrom(self, table):
        if self.readOnly:
            return
        rows = sorted({i.row() for i in table.selectedIndexes()}, reverse=True)
        for row in rows:
            table.removeRow(row)

    def readProps(self, table):
        """Propiedades de la tabla validadas (lista de dicts name/type/value) o None si hay un error (se avisa)."""
        props = []
        names = set()
        for row in range(table.rowCount()):
            name = (table.item(row, 0).text() if table.item(row, 0) else "").strip()
            value = self.propValue(table, row)
            ptype = table.cellWidget(row, 1).currentText()
            if not name or name in names:
                warning(self, self.texts["title"], self.texts["bad_name"])
                return None
            names.add(name)
            if ptype == "bool":
                if value.lower() not in ("true", "false"):
                    warning(self, self.texts["title"], self.texts["bad_value"].format(name=name, type=self.texts["bool"]))
                    return None
                value = value.lower()
            elif ptype in ("int", "object") and not INT_RE.match(value):
                warning(self, self.texts["title"], self.texts["bad_value"].format(
                    name=name, type=self.texts["int"] if ptype == "int" else self.texts["object"]))
                return None
            elif ptype == "float":
                try:
                    float(value)
                except ValueError:
                    warning(self, self.texts["title"], self.texts["bad_value"].format(name=name, type=self.texts["float"]))
                    return None
            elif ptype == "color" and value and not COLOR_RE.match(value):
                warning(self, self.texts["title"], self.texts["bad_value"].format(name=name, type=self.texts["color"]))
                return None
            prop = {"name": name, "value": value}
            if ptype != "string":
                prop["type"] = ptype
            props.append(prop)
        return props

    # ------------------------------------------------------------------ acciones del panel

    def apply(self):
        if self.readOnly:
            return
        t = self.target
        cellMode = self.mode == "tiles" and self.cell is not None
        if t is None and not cellMode:
            return
        props = self.readProps(self.propTable)
        if props is None:
            return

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
        self.target = None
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
        """Tiles: solo textos de celda. Objetos: todo salvo textos (son de Tiles) y atributos de pantalla (popup)."""
        if obj is None:
            return True
        if self.mode == "tiles":
            return obj.get("type") == "text"
        return obj.get("type") not in (SCREEN_ATTRIBUTES, "text")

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
        # un enemigo arrastra sus puntos (el punto E de su rango de movimiento): se mueven lo mismo que el
        start = (float(obj.get("x", "0")), float(obj.get("y", "0")))
        points = [(pt, float(pt.get("x", "0")), float(pt.get("y", "0")))
                  for pt in (self.tmx.pointsFor(obj) if obj.get("gid") is not None else [])]
        self.stroke = {"kind": "drag", "obj": obj, "ox": mx, "oy": my, "x": x0, "y": y0, "changed": False,
                       "start": start, "points": points}
        self.refreshPanel()
        self.canvas.update()

    def onPress(self, mx, my, button):
        if self.readOnly:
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
            self.selectCell(mx, my)            # muestra las propiedades de la celda (texto, si lo tiene)
            block = self.currentBlock() if button == Qt.MouseButton.LeftButton else \
                ([[EMPTY_TILE]] if button == Qt.MouseButton.RightButton else None)
            if block is None:
                if button == Qt.MouseButton.LeftButton:
                    self.setStatus(self.texts["no_tile"], "error")
                return
            self.tmx.pushUndo()
            # al arrastrar, los bloques se ponen uno junto a otro (alineados con el primero)
            self.stroke = {"kind": "paint", "block": block, "origin": (col, row), "changed": False}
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
                    self.target = None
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
                dx = float(s["obj"].get("x", "0")) - s["start"][0]
                dy = float(s["obj"].get("y", "0")) - s["start"][1]
                for pt, px, py in s["points"]:
                    self.tmx.moveObject(pt, self.coord(px + dx), self.coord(py + dy))
                self.refreshPanel()
                self.canvas.update()

    @staticmethod
    def coord(value):
        """Coordenada para maps.tmx: entera si lo es (como las deja Tiled)."""
        return int(value) if float(value).is_integer() else round(value, 3)

    def onRelease(self):
        s = self.stroke
        self.stroke = None
        if s is None:
            return
        if s["changed"]:
            self.afterChange(self.texts["applied"])
        else:
            self.tmx.discardUndo()

    def currentBlock(self):
        """Los gids que pone el boton izquierdo (por filas), o None si no hay tile elegido."""
        if self.tileBlock:
            return self.tileBlock
        return [[self.selectedGid["tiles"]]] if self.selectedGid["tiles"] else None

    def stampAt(self, mx, my):
        """(col, fila, bloque) donde caeria el bloque con el raton en (mx, my): mientras se pinta, alineado
        con el primero; si no, en la celda del raton. None fuera de la zona de juego o sin bloque."""
        col, row = self.cellOf(mx, my)
        if not self.inside(col, row):
            return None
        s = self.stroke
        block = s["block"] if s is not None and s["kind"] == "paint" else self.currentBlock()
        if not block:
            return None
        if s is not None and s["kind"] == "paint":
            (oc, orow), w, h = s["origin"], max(len(r) for r in block), len(block)
            col, row = oc + (col - oc) // w * w, orow + (row - orow) // h * h
        return col, row, block

    def paintAt(self, mx, my):
        place = self.stampAt(mx, my)
        if place is None:
            return
        col, row, block = place
        changed = False
        for dy, gids in enumerate(block):
            for dx, gid in enumerate(gids):
                if self.inside(col + dx, row + dy) and self.tmx.setTile(self.key, col + dx, row + dy, gid):
                    changed = True
        if changed:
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
        self.target = None
        self.stroke = None
        self.refreshScreenButtons()
        self.refreshPanel()
        self.canvas.update()
        self.setStatus(self.texts["undone"], "ok")

    def save(self):
        """Guarda maps.tmx. Devuelve True si se ha guardado (lo usa GUARDAR Y COMPILAR)."""
        if self.readOnly:
            self.setStatus(self.texts["readonly"], "warn")
            return False
        if self.tmx is None:
            return False
        try:
            self.tmx.save()
        except OSError as e:
            error(self, self.texts["title"], self.texts["error_save"].format(error=e))
            return False
        self.setStatus(self.texts["saved"], "ok")
        return True

    def canLeave(self):
        if self.readOnly or self.tmx is None or not self.tmx.dirty:
            return True
        answer = askYesNoCancel(self, self.texts["title"], self.texts["unsaved"])
        if answer is None:
            return False
        if answer:
            self.save()
        return True
