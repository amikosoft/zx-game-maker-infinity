# -*- coding: utf-8 -*-
"""Popup del editor de mapas para configurar los tiles (tileset "tiles" de maps.tmx).

A la izquierda el tileset y a la derecha dos pestañas:
- Tipos: se elige un tipo y se pulsa un tile; en los que admiten rango, Mayusculas+clic marca el ultimo.
  Al aplicar se guardan como type de cada <tile> (el ultimo de un rango como <codigo>_end), que es lo
  que lee tiled-build.py.
  En los de rango se puede ampliar el rango por la izquierda o la derecha haciendo hueco en el tileset:
  se insertan tiles vacios y se corren los siguientes en los graficos, todas las pantallas, los tipos y
  los atributos con numero de tile (ver TilesetShift). Se confirma, se guarda al momento y no se deshace.
- Mover tiles: se eligen tiles en el tileset (arrastrando un rectangulo o con Ctrl+clic) y se llevan a otro
  sitio (arrastrandolos o con las flechas). Los tiles normales que habia en el destino pasan a los huecos
  que deja la seleccion; no se puede pisar un tile con tipo o atributo que no este en la seleccion.
- Atributos: los atributos del juego que tienen que ver con los tiles (los mismos controles que el
  editor de atributos del juego). Se guardan en gameAttributes.json del proyecto.
"""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QHBoxLayout, QListWidget,
                               QListWidgetItem, QScrollArea, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from builder.GameAttributes import attributesFromMap, getProjectPlatform, loadGameAttributes, saveGameAttributes
from builder.GameAttributesEditor import AttributeRow, GameAttributesEditor
from builder.helper import MAPS_FILE, MAPS_PROJECT
from builder.MapProperties import catalogProperties, categoryVisible, loadEnums, withRenamedProperties
from builder.QtUi import button, colors, confirm, error, label, setFlag, setRole
from builder.TileTypes import (ATTRIBUTE_COLORS, SOLID_ROWS, TILE_ATTRIBUTES, TILE_NUMBER_ATTRIBUTES, TILE_TYPE_GROUPS,
                               TYPE_KIND, WARNINGS, attributeTiles, tileTypeWarnings)

ZOOM = 3
SOLID_COLOR = "#d04a4a"
ITEMS_COLOR = "#3fa34d"
PICKED_COLOR = "#ffdd00"     # tiles del tipo elegido
ZONE_BAR = 4                 # alto de la barra de zona bajo cada tile

TEXTS = {
    "es": {
        "title": "Configuración de tiles",
        "hint": "Elige un tipo en la lista y pulsa su tile en el tileset.",
        "tab_types": "Tipos", "tab_attrs": "Atributos",
        "attrs_hint": "Atributos del juego que dicen qué tiles son de algo: cada uno se marca en el tileset con su color.",
        "attrs_map": "Este proyecto aún no tiene atributos propios (gameAttributes.json): cámbialos desde Atributos del juego.",
        "pick": "Elegir en el tileset", "pick_now": "Pulsa en el tileset el tile para «{name}».",
        "picked": "«{name}» = tile {tile}.",
        "modified": "modificada", "default": "por defecto",
        "bad_int": "Hay valores numéricos no válidos: {names}",
        "help_single": "Pulsa un tile para asignarlo.",
        "help_range": "Pulsa el primer tile. Mayúsculas+clic marca el último del rango.",
        "help_multi": "Cada clic añade o quita un tile.",
        "legend": "<span style='color:{solid}'>■</span> Sólidos (3 primeras filas) &nbsp; "
                  "<span style='color:{items}'>■</span> Items (desde la bandera)",
        "none": "sin asignar", "one": "tile {a}", "range": "tiles {a}–{b}", "many": "{n} tiles",
        "remove": "QUITAR", "apply": "APLICAR",
        "replaced": "El tile {tile} era «{name}»: se ha quitado.",
        "range_order": "El último tile del rango tiene que ir después del primero ({tile}).",
        "range_busy": "El tile {tile} ya es «{name}»: el rango no puede pasar por encima.",
        "no_start": "Pulsa primero el tile inicial del rango.",
        "tile_tip": "Tile {tile}: {name}", "tile_free": "Tile {tile}",
        "readonly": "Solo lectura: desbloquea el editor para cambiar los tipos.",
        "grow": "Ampliar el rango (tiles):", "grow_left": "◀ Por la izquierda", "grow_right": "Por la derecha ▶",
        "grow_tip": "Inserta tiles vacíos junto al rango y corre los siguientes: cambia los gráficos, todas las "
                    "pantallas, los tipos y los atributos con número de tile.",
        "grow_title": "Reajustar el tileset",
        "grow_ask": "Se insertarán {n} tiles vacíos {side} de «{name}» y los tiles desde el {pos} se correrán {n} "
                    "posiciones hasta los huecos libres ({gaps}). «{name}» pasará a ser los tiles {a}–{b}.\n\n"
                    "Se cambiarán:\n· {screens} pantallas del mapa\n· los tipos de tiles y los atributos con número de tile\n"
                    "· los gráficos: {files}\n\n"
                    "El mapa y los gráficos se guardan ahora y no se puede deshacer.{pending}{warnings}\n\n¿Seguir?",
        "grow_side_left": "antes", "grow_side_right": "después",
        "grow_pending": "\n\nTambién se guardan los cambios que tengas sin guardar en el mapa y en esta ventana.",
        "grow_warnings": "\n\n⚠ Atención:\n{lines}",
        "grow_solid": "· Los tiles {tiles} dejan de estar en las {rows} primeras filas: ya no serán sólidos.",
        "grow_attr": "· «{name}» marcará otros tiles: {before} → {after}.",
        "grow_no_room": "No hay sitio: hacen falta {n} tiles libres (sin usar en el mapa, sin tipo y sin dibujo) "
                        "desde el {pos} hasta el final del tileset y hay {free}.",
        "grow_blocked": "No hay sitio: algunos gráficos tienen menos tiles que el tileset y se perderían tiles con dibujo.\n\n{lines}",
        "grow_drawn": "· {file}: tiles {tiles} tienen dibujo.",
        "grow_done": "Tileset reajustado: «{name}» = tiles {a}–{b}. {screens} pantallas cambiadas.",
        "grow_error": "No se pudo reajustar el tileset:\n{error}",
        "move_mode": "Mover tiles", "move_apply": "MOVER", "move_reset": "Volver a su sitio",
        "move_tip": "Elige tiles en el tileset (arrastrando o con Ctrl+clic) y llévalos a otro sitio arrastrándolos "
                    "o con las flechas. Los tiles normales del destino pasan a los huecos que deja la selección.",
        "move_hint": "Elige tiles: arrastra un rectángulo o usa Ctrl+clic. Después arrástralos o usa las flechas.",
        "move_state": "{n} tiles elegidos. Desplazamiento: {dx} columnas, {dy} filas.",
        "move_out": "Se sale del tileset.",
        "move_special": "Pisaría tiles con tipo o atributo fuera de la selección: {tiles}.",
        "move_split": "Partiría el rango de «{name}»: elige todos sus tiles o ninguno.",
        "move_ok": "Se puede mover: {swap}.",
        "move_swap": "los tiles {tiles} del destino pasan a {to}", "move_noswap": "el destino está libre de tiles con tipo",
        "move_title": "Mover tiles",
        "move_ask": "Se moverán {n} tiles ({from_} → {to}).{swap}\n\nSe cambiarán:\n· {screens} pantallas del mapa\n"
                    "· los tipos de tiles y los atributos con número de tile\n· los gráficos: {files}\n\n"
                    "El mapa y los gráficos se guardan ahora y no se puede deshacer.{pending}{warnings}\n\n¿Seguir?",
        "move_ask_swap": "\nLos tiles {tiles} que había en el destino pasan a {to}.",
        "move_solid": "· Cambian de zona sólida (3 primeras filas): {tiles}.",
        "move_done": "Tiles movidos. {screens} pantallas cambiadas.",
        "shrink": "Reducir el rango:", "shrink_title": "Reducir el rango",
        "shrink_tip": "Quita tiles del rango por ese lado: se borran de los gráficos y quedan libres; en el mapa se "
                      "cambian por el tile vacío. El resto del tileset no se mueve.",
        "shrink_ask": "Se quitará{plural} {what} de «{name}», que pasará a ser {range}.\n\n"
                      "· Se borran de los gráficos ({files}) y quedan libres.\n· {screens}\n\n"
                      "El mapa y los gráficos se guardan ahora y no se puede deshacer.{pending}{warnings}\n\n¿Seguir?",
        "shrink_screens": "{screens} pantallas los usan: allí se cambian por el tile vacío (0).",
        "shrink_unused": "No se usan en ninguna pantalla.",
        "shrink_attr": "· «{name}» es el tile {tile}, que se quita: queda a 0.",
        "shrink_one": "el tile {tiles}", "shrink_many": "los tiles {tiles}", "shrink_plural": "n",
        "shrink_too_much": "«{name}» tiene {size} tiles: tiene que quedar al menos uno.",
        "shrink_done": "Rango reducido: «{name}» = {range}. {screens} pantallas cambiadas.",
    },
    "en": {
        "title": "Tile settings",
        "hint": "Pick a type in the list and click its tile in the tileset.",
        "tab_types": "Types", "tab_attrs": "Attributes",
        "attrs_hint": "Game attributes that tell which tiles are something: each one is marked in the tileset with its colour.",
        "attrs_map": "This project has no attributes of its own yet (gameAttributes.json): change them in Game attributes.",
        "pick": "Pick in the tileset", "pick_now": "Click in the tileset the tile for «{name}».",
        "picked": "«{name}» = tile {tile}.",
        "modified": "modified", "default": "default",
        "bad_int": "Some numeric values are not valid: {names}",
        "help_single": "Click a tile to assign it.",
        "help_range": "Click the first tile. Shift+click marks the last one of the range.",
        "help_multi": "Each click adds or removes a tile.",
        "legend": "<span style='color:{solid}'>■</span> Solid (first 3 rows) &nbsp; "
                  "<span style='color:{items}'>■</span> Items (from the flag)",
        "none": "not assigned", "one": "tile {a}", "range": "tiles {a}–{b}", "many": "{n} tiles",
        "remove": "REMOVE", "apply": "APPLY",
        "replaced": "Tile {tile} was «{name}»: it has been removed.",
        "range_order": "The last tile of the range must be after the first one ({tile}).",
        "range_busy": "Tile {tile} is already «{name}»: the range cannot go over it.",
        "no_start": "Click the first tile of the range first.",
        "tile_tip": "Tile {tile}: {name}", "tile_free": "Tile {tile}",
        "readonly": "Read only: unlock the editor to change the types.",
        "grow": "Grow the range (tiles):", "grow_left": "◀ On the left", "grow_right": "On the right ▶",
        "grow_tip": "Inserts empty tiles next to the range and moves the following ones: it changes the graphics, "
                    "every screen, the types and the attributes with a tile number.",
        "grow_title": "Rearrange the tileset",
        "grow_ask": "{n} empty tiles will be inserted {side} «{name}» and the tiles from {pos} on will move {n} "
                    "places up to the free gaps ({gaps}). «{name}» will be tiles {a}–{b}.\n\n"
                    "It changes:\n· {screens} screens of the map\n· the tile types and the attributes with a tile number\n"
                    "· the graphics: {files}\n\n"
                    "The map and the graphics are saved now and it cannot be undone.{pending}{warnings}\n\nGo on?",
        "grow_side_left": "before", "grow_side_right": "after",
        "grow_pending": "\n\nYour unsaved changes in the map and in this window are saved too.",
        "grow_warnings": "\n\n⚠ Warning:\n{lines}",
        "grow_solid": "· Tiles {tiles} leave the first {rows} rows: they will not be solid any more.",
        "grow_attr": "· «{name}» will mark other tiles: {before} → {after}.",
        "grow_no_room": "There is no room: {n} free tiles (unused in the map, without a type and not drawn) are needed "
                        "from {pos} to the end of the tileset and there are {free}.",
        "grow_blocked": "There is no room: some graphics have fewer tiles than the tileset and drawn tiles would be lost.\n\n{lines}",
        "grow_drawn": "· {file}: tiles {tiles} are drawn.",
        "grow_done": "Tileset rearranged: «{name}» = tiles {a}–{b}. {screens} screens changed.",
        "grow_error": "Could not rearrange the tileset:\n{error}",
        "move_mode": "Move tiles", "move_apply": "MOVE", "move_reset": "Back to place",
        "move_tip": "Pick tiles in the tileset (dragging or Ctrl+click) and take them elsewhere by dragging them "
                    "or with the arrows. The plain tiles at the destination go to the gaps the selection leaves.",
        "move_hint": "Pick tiles: drag a rectangle or use Ctrl+click. Then drag them or use the arrows.",
        "move_state": "{n} tiles picked. Offset: {dx} columns, {dy} rows.",
        "move_out": "It goes out of the tileset.",
        "move_special": "It would overwrite tiles with a type or attribute outside the selection: {tiles}.",
        "move_split": "It would split the range of «{name}»: pick all of its tiles or none.",
        "move_ok": "It can be moved: {swap}.",
        "move_swap": "tiles {tiles} at the destination go to {to}", "move_noswap": "the destination has no typed tiles",
        "move_title": "Move tiles",
        "move_ask": "{n} tiles will be moved ({from_} → {to}).{swap}\n\nIt changes:\n· {screens} screens of the map\n"
                    "· the tile types and the attributes with a tile number\n· the graphics: {files}\n\n"
                    "The map and the graphics are saved now and it cannot be undone.{pending}{warnings}\n\nGo on?",
        "move_ask_swap": "\nTiles {tiles} that were at the destination go to {to}.",
        "move_solid": "· They change solid zone (first 3 rows): {tiles}.",
        "move_done": "Tiles moved. {screens} screens changed.",
        "shrink": "Shrink the range:", "shrink_title": "Shrink the range",
        "shrink_tip": "Removes tiles from the range on that side: they are erased from the graphics and become free; "
                      "in the map they are replaced by the empty tile. The rest of the tileset does not move.",
        "shrink_ask": "{What} will be removed from «{name}», which will be {range}.\n\n"
                      "· They are erased from the graphics ({files}) and become free.\n· {screens}\n\n"
                      "The map and the graphics are saved now and it cannot be undone.{pending}{warnings}\n\nGo on?",
        "shrink_screens": "{screens} screens use them: there they are replaced by the empty tile (0).",
        "shrink_unused": "No screen uses them.",
        "shrink_attr": "· «{name}» is tile {tile}, which is removed: it becomes 0.",
        "shrink_one": "tile {tiles}", "shrink_many": "tiles {tiles}", "shrink_plural": "",
        "shrink_too_much": "«{name}» has {size} tiles: at least one must be left.",
        "shrink_done": "Range shrunk: «{name}» = {range}. {screens} screens changed.",
    },
}


class TileTypeModel:
    """Tipos asignados: single (codigo -> tile), range (codigo -> [primero, ultimo]) y multi
    (codigo -> conjunto de tiles). Los tipos que no son del catalogo (solid...) se conservan."""

    def __init__(self, tileTypes):
        self.single, self.range, self.multi, self.other = {}, {}, {}, {}
        ends = {}
        for tid, kind in sorted(tileTypes.items()):
            code = kind[:-4] if kind.endswith("_end") else None
            if code is not None and TYPE_KIND.get(code) == "range":
                ends[code] = tid
            elif TYPE_KIND.get(kind) == "single":
                self.single[kind] = tid
            elif TYPE_KIND.get(kind) == "range":
                self.range[kind] = [tid, tid]
            elif TYPE_KIND.get(kind) == "multi":
                self.multi.setdefault(kind, set()).add(tid)
            else:
                self.other[tid] = kind
        for code, end in ends.items():
            if code in self.range and end > self.range[code][0]:
                self.range[code][1] = end
            else:
                self.other[end] = code + "_end"       # fin sin inicio valido: se deja como estaba

    def tilesOf(self, code):
        if code in self.single:
            return [self.single[code]]
        if code in self.range:
            first, last = self.range[code]
            return list(range(first, last + 1))
        return sorted(self.multi.get(code, ()))

    def ownerOf(self, tid):
        for code in TYPE_KIND:
            if tid in self.tilesOf(code):
                return code
        return None

    def remove(self, code):
        self.single.pop(code, None)
        self.range.pop(code, None)
        self.multi.pop(code, None)

    def _free(self, tid, keep):
        """Quita el tipo que tenga el tile (salvo keep). Devuelve el codigo quitado o None."""
        self.other.pop(tid, None)
        owner = self.ownerOf(tid)
        if owner is None or owner == keep:
            return None
        if TYPE_KIND[owner] == "multi":
            self.multi[owner].discard(tid)
            if not self.multi[owner]:
                del self.multi[owner]
        else:
            self.remove(owner)
        return owner

    def assign(self, code, tid, extend):
        """Asigna el tile al tipo. Devuelve (codigo quitado o None, error o None)."""
        kind = TYPE_KIND[code]
        if kind == "range" and extend:
            if code not in self.range:
                return None, ("no_start", {})
            first = self.range[code][0]
            if tid <= first:
                return None, ("range_order", {"tile": first})
            for t in range(first + 1, tid + 1):
                owner = self.ownerOf(t)
                if owner is not None and owner != code:
                    return None, ("range_busy", {"tile": t, "code": owner})
            for t in range(first + 1, tid + 1):
                self.other.pop(t, None)
            self.range[code][1] = tid
            return None, None
        if kind == "multi" and tid in self.multi.get(code, ()):
            self.multi[code].discard(tid)
            if not self.multi[code]:
                del self.multi[code]
            return None, None
        replaced = self._free(tid, code)
        if kind == "single":
            self.single[code] = tid
        elif kind == "range":
            self.range[code] = [tid, tid]
        else:
            self.multi.setdefault(code, set()).add(tid)
        return replaced, None

    def toTileTypes(self):
        types = dict(self.other)
        for code, tid in self.single.items():
            types[tid] = code
        for code, (first, last) in self.range.items():
            types[first] = code
            if last > first:
                types[last] = code + "_end"
        for code, tids in self.multi.items():
            for tid in tids:
                types[tid] = code
        return types

    def assigned(self):
        return {code: self.tilesOf(code) for code in TYPE_KIND if self.tilesOf(code)}


class TileAttributes:
    """Atributos del juego de los tiles, con lo que necesita AttributeRow (la fila del editor de
    atributos del juego): kinds, values, original, saved, enums, invalid, texts, setValue, onEntry..."""

    normalize = GameAttributesEditor.normalize      # solo usa self.kinds

    def __init__(self, lang, texts):
        self.lang = lang
        self.texts = texts
        self.catalog = catalogProperties()
        own = loadGameAttributes()
        self.hasOwn = own is not None
        self.saved = withRenamedProperties(own if self.hasOwn else attributesFromMap(MAPS_FILE))
        platform = getProjectPlatform()
        names = [n for n in TILE_ATTRIBUTES if categoryVisible(self.catalog[n][0], platform)]
        self.names = names
        self.kinds = {n: self.catalog[n][1] for n in names}
        self.enums = loadEnums(MAPS_PROJECT)
        self.original = {n: self.normalize(n, self.saved[n]) if n in self.saved else self.catalog[n][2]
                         for n in names}
        self.values = dict(self.original)
        self.invalid = set()
        self.rows = {}
        self.onChange = None                 # se llama al cambiar un valor (repinta el tileset)

    def description(self, name):
        return self.catalog[name][3 if self.lang == "es" else 4]

    def setValue(self, name, value, source=None):
        self.values[name] = value
        row = self.rows.get(name)
        if row is not None:
            if row is not source:
                row.showValue()
            row.refresh()
        if self.onChange:
            self.onChange()

    def onEntry(self, name, row):
        text = row.widget.text()
        if self.kinds[name] == "int":
            try:
                value = int(text.strip())
            except ValueError:
                self.invalid.add(name)
                setFlag(row.widget, "invalid", True)
                row.refresh()
                return
            self.invalid.discard(name)
            setFlag(row.widget, "invalid", False)
            self.setValue(name, value, row)
        else:
            self.setValue(name, text, row)

    def changes(self):
        return {n: v for n, v in self.values.items() if n not in self.invalid and v != self.original[n]}

    def save(self):
        """Guarda los cambios en gameAttributes.json (el resto de atributos se conserva)."""
        changed = self.changes()
        if changed:
            attributes = loadGameAttributes()
            attributes.update(changed)
            saveGameAttributes(attributes)
        return len(changed)


class TileTypesCanvas(QWidget):
    """Tileset ampliado con las zonas (sólidos e items), los tiles con tipo y los del tipo elegido."""
    clicked = Signal(int, bool)        # indice del tile, Mayusculas pulsada
    moved = Signal()                   # cambia la seleccion o el desplazamiento (modo mover)

    def __init__(self, image, ts, model, describe):
        super().__init__()
        self.image, self.model, self.describe = image, model, describe
        self.tw, self.th = ts.tileWidth, ts.tileHeight
        self.columns, self.count = ts.columns, ts.tilecount
        self.code = None
        self.attrTiles = {}              # atributo -> tiles (pestaña Atributos)
        # modo mover: tiles elegidos, desplazamiento (columnas, filas), si el destino vale y el gesto en curso
        self.moveMode = False
        self.moveSel = set()
        self.offset = (0, 0)
        self.moveValid = True
        self.gesture = None              # ("rect", ancla) / ("drag", celda de inicio, desplazamiento inicial)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        rows = (self.count + self.columns - 1) // self.columns
        self.setFixedSize(self.columns * self.tw * ZOOM, rows * self.th * ZOOM)
        self.setMouseTracking(True)

    def cellRect(self, index, inset=0):
        col, row = index % self.columns, index // self.columns
        return QRectF(col * self.tw * ZOOM + inset, row * self.th * ZOOM + inset,
                      self.tw * ZOOM - 2 * inset, self.th * ZOOM - 2 * inset)

    def indexAt(self, pos):
        col, row = int(pos.x() // (self.tw * ZOOM)), int(pos.y() // (self.th * ZOOM))
        index = row * self.columns + col
        return index if 0 <= col < self.columns and 0 <= index < self.count else None

    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#000000"))
        if self.image is not None and not self.image.isNull():
            for i in range(self.count):
                col, row = i % self.columns, i // self.columns
                p.drawImage(self.cellRect(i), self.image,
                            QRectF(col * self.tw, row * self.th, self.tw, self.th))
        # zonas: una barra bajo cada tile
        flag = self.model.single.get("flag")
        for i in range(self.count):
            zone = SOLID_COLOR if i < SOLID_ROWS * self.columns else \
                ITEMS_COLOR if flag is not None and i >= flag else None
            if zone:
                r = self.cellRect(i)
                p.fillRect(QRectF(r.x(), r.bottom() - ZONE_BAR, r.width(), ZONE_BAR), QColor(zone))
        # tiles con tipo (fino) y los del tipo elegido (grueso)
        typed = self.model.toTileTypes()
        p.setPen(QPen(QColor(255, 255, 255, 150), 1))
        for tid in typed:
            if tid < self.count:
                p.drawRect(self.cellRect(tid, 1))
        # atributos: cada uno con su color; las escaleras (dentro de los traspasables) mas adentro
        for name, tids in self.attrTiles.items():
            p.setPen(QPen(QColor(ATTRIBUTE_COLORS[name]), 3))
            inset = 6 if name == "stepsCount" else 2
            for tid in tids:
                if tid < self.count:
                    p.drawRect(self.cellRect(tid, inset))
        if self.code and not self.moveMode:
            p.setPen(QPen(QColor(PICKED_COLOR), 3))
            for tid in self.model.tilesOf(self.code):
                if tid < self.count:
                    p.drawRect(self.cellRect(tid, 2))
        if self.moveMode:
            self.paintMove(p)
        p.end()

    def destination(self, tid):
        """Tile al que va tid con el desplazamiento, o None si se sale del tileset."""
        col, row = tid % self.columns + self.offset[0], tid // self.columns + self.offset[1]
        index = row * self.columns + col
        return index if 0 <= col < self.columns and row >= 0 and index < self.count else None

    def paintMove(self, p):
        """Seleccion (punteada) y, si se ha desplazado, sus tiles en el destino (verde vale, rojo no)."""
        p.setPen(QPen(QColor("#00c8ff"), 2, Qt.PenStyle.DashLine))
        for tid in self.moveSel:
            p.drawRect(self.cellRect(tid, 1))
        if self.offset == (0, 0):
            return
        color = QColor("#3fd35a" if self.moveValid else "#ff4040")
        for tid in self.moveSel:
            to = self.destination(tid)
            if to is None:
                continue
            col, row = tid % self.columns, tid // self.columns
            p.setOpacity(0.85)
            p.drawImage(self.cellRect(to), self.image, QRectF(col * self.tw, row * self.th, self.tw, self.th))
            p.setOpacity(1)
            p.setPen(QPen(color, 2))
            p.drawRect(self.cellRect(to, 1))

    def cellAt(self, pos):
        return int(pos.x() // (self.tw * ZOOM)), int(pos.y() // (self.th * ZOOM))

    def setMoveSel(self, tids):
        self.moveSel = set(tids)
        self.offset = (0, 0)
        self.moved.emit()
        self.update()

    def mousePressEvent(self, event):
        index = self.indexAt(event.position())
        if index is None or event.button() != Qt.MouseButton.LeftButton:
            return
        if not self.moveMode:
            self.clicked.emit(index, bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))
            return
        cell = self.cellAt(event.position())
        src = (cell[1] - self.offset[1]) * self.columns + cell[0] - self.offset[0]
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.setMoveSel(self.moveSel ^ {index} if self.offset == (0, 0) else {index})
        elif src in self.moveSel and 0 <= cell[0] - self.offset[0] < self.columns:
            self.gesture = ("drag", cell, self.offset)        # se arrastra la seleccion
        else:
            self.gesture = ("rect", index)
            self.setMoveSel({index})

    def mouseMoveEvent(self, event):
        index = self.indexAt(event.position())
        if self.gesture is None or not self.moveMode:
            if not self.moveMode:
                self.setToolTip("" if index is None else self.describe(index))
            return
        if self.gesture[0] == "rect" and index is not None:
            a, b = self.gesture[1], index
            c0, c1 = sorted((a % self.columns, b % self.columns))
            r0, r1 = sorted((a // self.columns, b // self.columns))
            tids = {r * self.columns + c for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)}
            self.setMoveSel({tid for tid in tids if tid < self.count})
        elif self.gesture[0] == "drag":
            (c0, r0), (dx, dy) = self.gesture[1], self.gesture[2]
            c, r = self.cellAt(event.position())
            offset = (dx + c - c0, dy + r - r0)
            if offset != self.offset:
                self.offset = offset
                self.moved.emit()
                self.update()

    def mouseReleaseEvent(self, _event):
        self.gesture = None

    def nudge(self, dx, dy):
        if self.moveMode and self.moveSel:
            self.offset = (self.offset[0] + dx, self.offset[1] + dy)
            self.moved.emit()
            self.update()

    def keyPressEvent(self, event):
        steps = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, -1), Qt.Key.Key_Down: (0, 1)}
        if self.moveMode and event.key() in steps:
            self.nudge(*steps[event.key()])
        else:
            super().keyPressEvent(event)



class TileTypesDialog(QDialog):
    def __init__(self, editor, ts, image):
        super().__init__(editor)
        self.editor = editor
        self.ts = ts
        self.lang = editor.lang
        self.t = TEXTS[self.lang]
        self.names = {code: (des if self.lang == "es" else den)
                      for _es, _en, types in TILE_TYPE_GROUPS for code, _k, des, den in types}
        self.original = editor.tmx.tileTypes()
        self.model = TileTypeModel(self.original)
        self.setWindowTitle(self.t["title"])
        self.resize(1340, 680)

        layout = QVBoxLayout(self)
        layout.addWidget(label(self.t["hint"] if not editor.readOnly else self.t["readonly"],
                               "muted" if not editor.readOnly else "warn", wrap=True))
        columns = QHBoxLayout()
        left = QVBoxLayout()
        self.canvas = TileTypesCanvas(image, ts, self.model, self.describeTile)
        self.canvas.clicked.connect(self.onTileClicked)
        left.addWidget(self.canvas)        # el tileset cabe entero: sin scroll
        left.addWidget(label(self.t["legend"].format(solid=SOLID_COLOR, items=ITEMS_COLOR)))
        # mover tiles dentro del tileset
        moveRow = QHBoxLayout()
        self.moveModeBtn = button(self.t["move_mode"], "toggle", self.toggleMoveMode, tooltip=self.t["move_tip"])
        self.moveModeBtn.setCheckable(True)
        self.moveModeBtn.setEnabled(not editor.readOnly)
        moveRow.addWidget(self.moveModeBtn)
        self.moveApplyBtn = button(self.t["move_apply"], "primary", self.applyMove)
        self.moveResetBtn = button(self.t["move_reset"], None, lambda: self.canvas.setMoveSel(self.canvas.moveSel))
        moveRow.addWidget(self.moveApplyBtn)
        moveRow.addWidget(self.moveResetBtn)
        moveRow.addStretch(1)
        left.addLayout(moveRow)
        self.moveLabel = label("", "muted", wrap=True)
        left.addWidget(self.moveLabel)
        self.canvas.moved.connect(self.onMoveChanged)
        left.addStretch(1)
        columns.addLayout(left, 1)

        self.attrs = TileAttributes(self.lang, self.t)
        self.pickAttr = None                 # atributo que espera un clic en el tileset
        self.tabs = QTabWidget()
        typesPage = QWidget()
        right = QVBoxLayout(typesPage)
        right.setContentsMargins(0, 8, 0, 0)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list.setWordWrap(True)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.currentItemChanged.connect(lambda *_: self.onTypePicked())
        right.addWidget(self.list, 1)
        self.helpLabel = label("", "muted", wrap=True)
        right.addWidget(self.helpLabel)
        self.removeBtn = button(self.t["remove"], None, self.removeType)
        right.addWidget(self.removeBtn)
        # rangos: ampliar haciendo hueco en el tileset
        growRow = QHBoxLayout()
        growRow.addWidget(label(self.t["grow"], "muted"))
        self.growSpin = QSpinBox()
        self.growSpin.setRange(1, 32)
        growRow.addWidget(self.growSpin)
        self.growLeftBtn = button(self.t["grow_left"], None, lambda: self.growRange("left"), tooltip=self.t["grow_tip"])
        self.growRightBtn = button(self.t["grow_right"], None, lambda: self.growRange("right"), tooltip=self.t["grow_tip"])
        growRow.addWidget(self.growLeftBtn)
        growRow.addWidget(self.growRightBtn)
        growRow.addStretch(1)
        right.addLayout(growRow)
        shrinkRow = QHBoxLayout()
        shrinkRow.addWidget(label(self.t["shrink"], "muted"))
        self.shrinkLeftBtn = button(self.t["grow_left"], None, lambda: self.shrinkRange("left"), tooltip=self.t["shrink_tip"])
        self.shrinkRightBtn = button(self.t["grow_right"], None, lambda: self.shrinkRange("right"), tooltip=self.t["shrink_tip"])
        shrinkRow.addWidget(self.shrinkLeftBtn)
        shrinkRow.addWidget(self.shrinkRightBtn)
        shrinkRow.addStretch(1)
        right.addLayout(shrinkRow)
        self.tabs.addTab(typesPage, self.t["tab_types"])
        self.tabs.addTab(self.attributesPage(), self.t["tab_attrs"])
        self.tabs.setFixedWidth(510)
        self.tabs.currentChanged.connect(lambda _i: self.updateAttributeTiles())
        columns.addWidget(self.tabs)
        layout.addLayout(columns, 1)

        self.statusLabel = label("", "muted", wrap=True)
        layout.addWidget(self.statusLabel)
        if editor.readOnly:
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            buttons.rejected.connect(self.reject)
        else:
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.button(QDialogButtonBox.StandardButton.Ok).setText(self.t["apply"])
            buttons.accepted.connect(self.applyTypes)
            buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.fillList()
        self.onTypePicked()
        self.onMoveChanged()

    # ------------------------------------------------------------------ atributos

    def attributesPage(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 8, 0, 0)
        editable = self.attrs.hasOwn and not self.editor.readOnly
        layout.addWidget(label(self.t["attrs_hint"] if self.attrs.hasOwn else self.t["attrs_map"],
                               "muted" if self.attrs.hasOwn else "warn", wrap=True))
        content = QWidget()
        rows = QVBoxLayout(content)
        rows.setContentsMargins(0, 0, 6, 0)
        for name in self.attrs.names:
            row = AttributeRow(self.attrs, name)
            row.setEnabled(editable)
            self.attrs.rows[name] = row
            top = row.layout().itemAt(0).layout()
            if name in ATTRIBUTE_COLORS:
                # su color en el tileset
                top.insertWidget(0, label(f"<span style='color:{ATTRIBUTE_COLORS[name]}'>■</span>"))
            if name in TILE_NUMBER_ATTRIBUTES:
                pick = button("◎", None, lambda n=name: self.startPick(n), tooltip=self.t["pick"])
                pick.setFixedWidth(36)
                top.insertWidget(top.count() - 1, pick)
            rows.addWidget(row)
        self.attrs.onChange = self.updateAttributeTiles
        rows.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidget(content)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(scroll, 1)
        return page

    def attributeTiles(self):
        unlockable = self.model.range.get("unlockable")
        sideView = self.attrs.saved.get("gameView", "side") != "overhead"
        return attributeTiles(self.attrs.values, unlockable[1] if unlockable else None, sideView)

    def updateAttributeTiles(self):
        """En la pestaña Atributos el tileset marca los tiles de cada atributo; en Tipos, el tipo elegido."""
        attrsTab = self.tabs.currentIndex() == 1
        self.canvas.attrTiles = self.attributeTiles() if attrsTab else {}
        self.canvas.code = None if attrsTab else self.currentCode()
        self.canvas.update()

    def startPick(self, name):
        self.pickAttr = name
        self.setStatus(self.t["pick_now"].format(name=name), "warn")

    # ------------------------------------------------------------------ lista de tipos

    def summary(self, code):
        tiles = self.model.tilesOf(code)
        if not tiles:
            return self.t["none"]
        if len(tiles) == 1:
            return self.t["one"].format(a=tiles[0])
        if TYPE_KIND[code] == "range":
            return self.t["range"].format(a=tiles[0], b=tiles[-1])
        return self.t["many"].format(n=len(tiles))

    def fillList(self):
        current = self.currentCode()
        warnings = tileTypeWarnings(self.model.assigned())
        self.list.blockSignals(True)
        self.list.clear()
        bold = QFont()
        bold.setBold(True)
        for es, en, types in TILE_TYPE_GROUPS:
            header = QListWidgetItem(es if self.lang == "es" else en)
            header.setFlags(Qt.ItemFlag.NoItemFlags)
            header.setFont(bold)
            self.list.addItem(header)
            for code, _kind, _des, _den in types:
                warning = warnings.get(code)
                item = QListWidgetItem(("⚠ " if warning else "    ") + self.names[code] + "  ·  " + self.summary(code))
                item.setData(Qt.ItemDataRole.UserRole, code)
                if warning:
                    item.setForeground(QColor(colors()["warn"]))
                    item.setToolTip(WARNINGS[self.lang][warning])
                self.list.addItem(item)
                if code == current:
                    self.list.setCurrentItem(item)
        self.list.blockSignals(False)

    def currentCode(self):
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def onTypePicked(self):
        code = self.currentCode()
        self.canvas.code = code if self.tabs.currentIndex() == 0 else None
        self.canvas.update()
        self.helpLabel.setText(self.t["help_" + TYPE_KIND[code]] if code else "")
        self.removeBtn.setEnabled(bool(code) and bool(self.model.tilesOf(code)) and not self.editor.readOnly)
        canGrow = bool(code) and TYPE_KIND[code] == "range" and code in self.model.range and not self.editor.readOnly
        for widget in (self.growSpin, self.growLeftBtn, self.growRightBtn):
            widget.setEnabled(canGrow)
        canShrink = canGrow and self.model.range[code][1] > self.model.range[code][0]
        for widget in (self.shrinkLeftBtn, self.shrinkRightBtn):
            widget.setEnabled(canShrink)

    # ------------------------------------------------------------------ edicion

    def describeTile(self, tid):
        code = self.model.ownerOf(tid)
        text = self.t["tile_free"].format(tile=tid) if code is None else \
            self.t["tile_tip"].format(tile=tid, name=self.names[code])
        attrs = [name for name, tids in self.canvas.attrTiles.items() if tid in tids]
        return text + "".join("\n" + name for name in attrs)

    def setStatus(self, text, role="muted"):
        self.statusLabel.setText(text)
        setRole(self.statusLabel, role)

    def onTileClicked(self, tid, shift):
        if self.pickAttr:
            name, self.pickAttr = self.pickAttr, None
            self.attrs.invalid.discard(name)
            self.attrs.setValue(name, tid)
            self.setStatus(self.t["picked"].format(name=name, tile=tid))
            return
        if self.tabs.currentIndex() != 0:
            return
        code = self.currentCode()
        if code is None or self.editor.readOnly:
            return
        replaced, err = self.model.assign(code, tid, shift and TYPE_KIND[code] == "range")
        if err:
            key, args = err
            if "code" in args:
                args["name"] = self.names[args.pop("code")]
            self.setStatus(self.t[key].format(**args), "warn")
            return
        self.setStatus(self.t["replaced"].format(tile=tid, name=self.names[replaced]) if replaced else "",
                       "warn" if replaced else "muted")
        self.refresh()

    def removeType(self):
        code = self.currentCode()
        if code:
            self.model.remove(code)
            self.setStatus("")
            self.refresh()

    def refresh(self):
        self.fillList()
        self.onTypePicked()
        self.updateAttributeTiles()

    # ------------------------------------------------------------------ hacer hueco en el tileset

    def growRange(self, side):
        """Amplia el rango del tipo elegido n tiles por un lado, corriendo los siguientes del tileset."""
        from builder.TilesetShift import loadTilesetGraphics, shiftMapping
        code, n, t = self.currentCode(), self.growSpin.value(), self.t
        if code not in self.model.range or self.editor.readOnly:
            return
        if self.attrs.invalid:
            error(self, t["title"], t["bad_int"].format(names=", ".join(sorted(self.attrs.invalid))))
            return
        tmx, ts = self.editor.tmx, self.ts
        first, last = self.model.range[code]
        pos = first if side == "left" else last + 1
        count = ts.tilecount
        try:
            graphics = loadTilesetGraphics(tmx.folder)
        except (OSError, ValueError, IndexError) as e:
            error(self, t["grow_title"], t["grow_error"].format(error=e))
            return
        # huecos: los primeros n tiles libres despues de pos (sin usar, sin tipo, sin atributo y sin dibujo)
        used = tmx.usedTileIds()
        usedIds = set().union(*used.values()) if used else set()
        types = self.model.toTileTypes()
        referenced = {self.attrs.values.get(name) for name in TILE_NUMBER_ATTRIBUTES}
        gaps = [tid for tid in range(pos, count)
                if tid not in usedIds and tid not in types and tid not in referenced
                and all(g.isEmpty(tid) for g in graphics)][:n]
        if len(gaps) < n:
            error(self, t["grow_title"], t["grow_no_room"].format(n=n, pos=pos, free=len(gaps)))
            return
        mapping = shiftMapping(pos, gaps)
        blocked = []
        for g in graphics:
            drawn = g.lost(pos, gaps, mapping)
            if drawn:
                blocked.append(t["grow_drawn"].format(file=g.name, tiles=self.tileList(drawn)))
        if blocked:
            error(self, t["grow_title"], t["grow_blocked"].format(lines="\n".join(blocked)))
            return
        # avisos: tiles que salen de las filas solidas y atributos que marcarian otros tiles
        warnings = []
        solidEnd = SOLID_ROWS * ts.columns
        leaving = [tid for tid in range(pos, solidEnd) if tid not in gaps and mapping(tid) >= solidEnd
                   and (tid in usedIds or tid in types or any(not g.isEmpty(tid) for g in graphics))]
        if leaving:
            warnings.append(t["grow_solid"].format(tiles=self.tileList(leaving), rows=SOLID_ROWS))
        newTypes = {mapping(tid): kind for tid, kind in types.items()}
        newModel = TileTypeModel(newTypes)
        newModel.range[code] = [first, last + n]
        newValues = self.remappedValues(mapping)
        sideView = self.attrs.saved.get("gameView", "side") != "overhead"
        unlockable = newModel.range.get("unlockable")
        before = {name: sorted(mapping(tid) for tid in tids) for name, tids in self.attributeTiles().items()}
        after = attributeTiles(newValues, unlockable[1] if unlockable else None, sideView)
        for name in sorted(set(before) | set(after)):
            if before.get(name, []) != after.get(name, []):
                warnings.append(t["grow_attr"].format(name=name, before=self.tileList(before.get(name, [])),
                                                      after=self.tileList(after.get(name, []))))
        screens = sum(1 for ids in used.values() if any(mapping(tid) != tid for tid in ids))
        pending = tmx.dirty or types != self.original or bool(self.attrs.changes())
        text = t["grow_ask"].format(
            n=n, side=t["grow_side_" + side], name=self.names[code], pos=pos, a=first, b=last + n,
            gaps=self.tileList(gaps),
            screens=screens, files=", ".join(g.name for g in graphics) or "—",
            pending=t["grow_pending"] if pending else "",
            warnings=t["grow_warnings"].format(lines="\n".join(warnings)) if warnings else "")
        if not confirm(self, t["grow_title"], text, warn=True):
            return
        if self.commitTileset(graphics, lambda g: g.shift(pos, gaps, mapping), mapping, newModel, newValues):
            self.setStatus(t["grow_done"].format(name=self.names[code], a=first, b=last + n, screens=screens), "ok")

    def commitTileset(self, graphics, changeGraphics, mapping, newModel, newValues, typesFirst=False):
        """Aplica y guarda un reajuste del tileset: graficos, atributos con numero de tile, pantallas (con
        mapping), tipos (newModel) y maps.tmx; vacia el deshacer del mapa. typesFirst: los tipos nuevos van
        con los numeros viejos (al reducir) y se ponen antes de cambiar las pantallas."""
        tmx, t = self.editor.tmx, self.t
        try:
            for g in graphics:
                changeGraphics(g)
                g.save()
            # atributos del juego (gameAttributes.json) con numero de tile
            self.attrs.values = newValues
            if self.attrs.hasOwn:
                self.attrs.save()
                self.attrs.original = dict(newValues)
            for row in self.attrs.rows.values():
                row.showValue()
                row.refresh()
            # mapa: pantallas, tipos y propiedades; se guarda y se vacia el deshacer
            if typesFirst:
                tmx.setTileTypes(newModel.toTileTypes())
            tmx.remapTiles(mapping)
            if not typesFirst:
                tmx.setTileTypes(newModel.toTileTypes())
            self.model = newModel
            self.canvas.model = newModel
            self.original = newModel.toTileTypes()
            if not self.editor.save():
                raise OSError(tmx.path)
            tmx.clearUndo()
        except (OSError, ValueError) as e:
            error(self, t["grow_title"], t["grow_error"].format(error=e))
            return False
        self.editor._images.clear()
        self.canvas.image = self.editor.image(self.ts)
        self.editor.canvas.update()
        self.editor.showSet()
        self.refresh()
        return True

    # ------------------------------------------------------------------ mover tiles

    def toggleMoveMode(self):
        on = self.moveModeBtn.isChecked()
        self.canvas.moveMode = on
        self.canvas.gesture = None
        self.canvas.setMoveSel(set())
        if on:
            self.canvas.setFocus()

    def specialTiles(self):
        """Tiles que no se pueden pisar: con tipo (tambien los de dentro de un rango) o con atributo."""
        special = set(self.model.toTileTypes())
        for code in TYPE_KIND:
            special.update(self.model.tilesOf(code))
        for name in TILE_NUMBER_ATTRIBUTES:
            value = self.attrs.values.get(name)
            if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                special.add(value)
        return special

    def movePlan(self):
        """(mapping, desplazados, huecos, error) del movimiento del lienzo. mapping es una permutacion: la
        seleccion va a su destino y los tiles del destino que no son de la seleccion pasan a los huecos."""
        c, t = self.canvas, self.t
        sel = sorted(c.moveSel)
        if not sel or c.offset == (0, 0):
            return None, [], [], None
        dest = {tid: c.destination(tid) for tid in sel}
        if any(to is None for to in dest.values()):
            return None, [], [], t["move_out"]
        displaced = sorted(set(dest.values()) - set(sel))
        holes = sorted(set(sel) - set(dest.values()))
        blocked = [tid for tid in displaced if tid in self.specialTiles()]
        if blocked:
            return None, [], [], t["move_special"].format(tiles=self.tileList(blocked))
        table = dict(dest)
        table.update(zip(displaced, holes))
        mapping = lambda tid: table.get(tid, tid)
        # los rangos tienen que seguir seguidos y en orden
        for code, (first, last) in self.model.range.items():
            moved = [mapping(tid) for tid in range(first, last + 1)]
            if moved != list(range(moved[0], moved[0] + len(moved))):
                return None, [], [], t["move_split"].format(name=self.names.get(code, code))
        return mapping, displaced, holes, None

    def onMoveChanged(self):
        c, t = self.canvas, self.t
        on = c.moveMode
        self.moveApplyBtn.setVisible(on)
        self.moveResetBtn.setVisible(on)
        self.moveLabel.setVisible(on)
        if not on:
            return
        mapping, displaced, holes, err = self.movePlan()
        c.moveValid = err is None
        if not c.moveSel:
            text, role = t["move_hint"], "muted"
        else:
            text = t["move_state"].format(n=len(c.moveSel), dx=c.offset[0], dy=c.offset[1])
            if err:
                text, role = text + " " + err, "warn"
            elif mapping is not None:
                swap = t["move_swap"].format(tiles=self.tileList(displaced), to=self.tileList(holes)) if displaced \
                    else t["move_noswap"]
                text, role = text + " " + t["move_ok"].format(swap=swap), "ok"
            else:
                role = "muted"
        self.moveLabel.setText(text)
        setRole(self.moveLabel, role)
        self.moveApplyBtn.setEnabled(mapping is not None)
        self.moveResetBtn.setEnabled(c.offset != (0, 0))
        c.update()

    def applyMove(self):
        from builder.TilesetShift import loadTilesetGraphics
        t, tmx = self.t, self.editor.tmx
        if self.editor.readOnly:
            return
        if self.attrs.invalid:
            error(self, t["title"], t["bad_int"].format(names=", ".join(sorted(self.attrs.invalid))))
            return
        mapping, displaced, holes, err = self.movePlan()
        if mapping is None:
            return
        try:
            graphics = loadTilesetGraphics(tmx.folder)
        except (OSError, ValueError, IndexError) as e:
            error(self, t["move_title"], t["grow_error"].format(error=e))
            return
        sel = sorted(self.canvas.moveSel)
        changedTiles = set(sel) | set(displaced)
        used = tmx.usedTileIds()
        screens = sum(1 for ids in used.values() if ids & changedTiles)
        solidEnd = SOLID_ROWS * self.ts.columns
        usedIds = set().union(*used.values()) if used else set()
        crossing = [tid for tid in sorted(changedTiles) if (tid < solidEnd) != (mapping(tid) < solidEnd)
                    and (tid in usedIds or any(not g.isEmpty(tid) for g in graphics))]
        warnings = [t["move_solid"].format(tiles=self.tileList(crossing))] if crossing else []
        types = self.model.toTileTypes()
        newModel = TileTypeModel({mapping(tid): kind for tid, kind in types.items()})
        newValues = self.remappedValues(mapping)
        pending = tmx.dirty or types != self.original or bool(self.attrs.changes())
        text = t["move_ask"].format(
            n=len(sel), from_=self.tileList(sel), to=self.tileList(mapping(tid) for tid in sel),
            swap=t["move_ask_swap"].format(tiles=self.tileList(displaced), to=self.tileList(holes)) if displaced else "",
            screens=screens, files=", ".join(g.name for g in graphics) or "—",
            pending=t["grow_pending"] if pending else "",
            warnings=t["grow_warnings"].format(lines="\n".join(warnings)) if warnings else "")
        if not confirm(self, t["move_title"], text, warn=True):
            return
        if self.commitTileset(graphics, lambda g: g.permute(mapping, changedTiles), mapping, newModel, newValues):
            self.canvas.setMoveSel({mapping(tid) for tid in sel})       # la seleccion sigue en su sitio nuevo
            self.setStatus(t["move_done"].format(screens=screens), "ok")

    def shrinkRange(self, side):
        """Quita n tiles del rango del tipo elegido por un lado: se borran de los graficos y quedan libres;
        en el mapa, donde estaban se pone el tile 0 (vacio). El resto del tileset no se mueve."""
        from builder.TilesetShift import loadTilesetGraphics
        code, n, t = self.currentCode(), self.growSpin.value(), self.t
        if code not in self.model.range or self.editor.readOnly:
            return
        if self.attrs.invalid:
            error(self, t["title"], t["bad_int"].format(names=", ".join(sorted(self.attrs.invalid))))
            return
        tmx = self.editor.tmx
        first, last = self.model.range[code]
        if n > last - first:
            error(self, t["grow_title"], t["shrink_too_much"].format(name=self.names[code], size=last - first + 1))
            return
        removed = list(range(first, first + n)) if side == "left" else list(range(last - n + 1, last + 1))
        newRange = [first + n, last] if side == "left" else [first, last - n]
        try:
            graphics = loadTilesetGraphics(tmx.folder)
        except (OSError, ValueError, IndexError) as e:
            error(self, t["grow_title"], t["grow_error"].format(error=e))
            return
        gone = set(removed)
        mapping = lambda tid: 0 if tid in gone else tid
        newModel = TileTypeModel(self.model.toTileTypes())
        newModel.range[code] = newRange
        newValues = self.remappedValues(mapping)
        used = tmx.usedTileIds()
        screens = sum(1 for ids in used.values() if ids & gone)
        warnings = []
        for name in sorted(TILE_NUMBER_ATTRIBUTES):
            if self.attrs.values.get(name) in gone:
                warnings.append(t["shrink_attr"].format(name=name, tile=self.attrs.values[name]))
        sideView = self.attrs.saved.get("gameView", "side") != "overhead"
        unlockable = newModel.range.get("unlockable")
        before = {name: sorted(tids) for name, tids in self.attributeTiles().items()}
        after = attributeTiles(newValues, unlockable[1] if unlockable else None, sideView)
        for name in sorted(set(before) | set(after)):
            if before.get(name, []) != after.get(name, []):
                warnings.append(t["grow_attr"].format(name=name, before=self.tileList(before.get(name, [])),
                                                      after=self.tileList(after.get(name, []))))
        pending = tmx.dirty or self.model.toTileTypes() != self.original or bool(self.attrs.changes())
        text = t["shrink_ask"].format(
            what=t["shrink_one" if n == 1 else "shrink_many"].format(tiles=self.tileList(removed)),
            What=t["shrink_one" if n == 1 else "shrink_many"].format(tiles=self.tileList(removed)).capitalize(),
            plural=t["shrink_plural"] if n > 1 else "", name=self.names[code], range=self.tileList(range(newRange[0], newRange[1] + 1)),
            screens=t["shrink_screens"].format(screens=screens) if screens else t["shrink_unused"],
            files=", ".join(g.name for g in graphics) or "—",
            pending=t["grow_pending"] if pending else "",
            warnings=t["grow_warnings"].format(lines="\n".join(warnings)) if warnings else "")
        if not confirm(self, t["shrink_title"], text, warn=True):
            return
        if self.commitTileset(graphics, lambda g: g.clear(removed), mapping, newModel, newValues, typesFirst=True):
            self.setStatus(t["shrink_done"].format(name=self.names[code],
                                                   range=self.tileList(range(newRange[0], newRange[1] + 1)),
                                                   screens=screens), "ok")

    def remappedValues(self, mapping):
        """Atributos de esta ventana con los numeros de tile corridos."""
        values = dict(self.attrs.values)
        for name in TILE_NUMBER_ATTRIBUTES:
            value = values.get(name)
            if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                values[name] = mapping(value)
        return values

    @staticmethod
    def tileList(tids):
        """1, 2, 5–9: los tiles seguidos se juntan en un rango."""
        tids, parts = sorted(tids), []
        for tid in tids:
            if parts and tid == parts[-1][1] + 1:
                parts[-1][1] = tid
            else:
                parts.append([tid, tid])
        return ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in parts) or "—"

    def applyTypes(self):
        if self.attrs.invalid:
            error(self, self.t["title"], self.t["bad_int"].format(names=", ".join(sorted(self.attrs.invalid))))
            return
        changed = self.attrs.save() if self.attrs.hasOwn else 0
        types = self.model.toTileTypes()
        if types != self.original:
            self.editor.tmx.pushUndo()
            self.editor.tmx.setTileTypes(types)
            changed += 1
        if changed:
            self.editor.afterChange(self.editor.texts["tile_types_applied"])
        self.accept()
