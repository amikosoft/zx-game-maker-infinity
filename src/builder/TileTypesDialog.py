# -*- coding: utf-8 -*-
"""Popup del editor de mapas para configurar los tiles (tileset "tiles" de maps.tmx).

A la izquierda el tileset y a la derecha dos pestañas:
- Tipos: se elige un tipo y se pulsa un tile; en los que admiten rango, Mayusculas+clic marca el ultimo.
  Al aplicar se guardan como type de cada <tile> (el ultimo de un rango como <codigo>_end), que es lo
  que lee tiled-build.py.
- Atributos: los atributos del juego que tienen que ver con los tiles (los mismos controles que el
  editor de atributos del juego). Se guardan en gameAttributes.json del proyecto.
"""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QHBoxLayout, QListWidget,
                               QListWidgetItem, QScrollArea, QTabWidget, QVBoxLayout, QWidget)

from builder.GameAttributes import attributesFromMap, getProjectPlatform, loadGameAttributes, saveGameAttributes
from builder.GameAttributesEditor import AttributeRow, GameAttributesEditor
from builder.helper import MAPS_FILE, MAPS_PROJECT
from builder.MapProperties import catalogProperties, categoryVisible, loadEnums, withRenamedProperties
from builder.QtUi import button, colors, error, label, setFlag, setRole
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

    def __init__(self, image, ts, model, describe):
        super().__init__()
        self.image, self.model, self.describe = image, model, describe
        self.tw, self.th = ts.tileWidth, ts.tileHeight
        self.columns, self.count = ts.columns, ts.tilecount
        self.code = None
        self.attrTiles = {}              # atributo -> tiles (pestaña Atributos)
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
        if self.code:
            p.setPen(QPen(QColor(PICKED_COLOR), 3))
            for tid in self.model.tilesOf(self.code):
                if tid < self.count:
                    p.drawRect(self.cellRect(tid, 2))
        p.end()

    def mousePressEvent(self, event):
        index = self.indexAt(event.position())
        if index is not None and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(index, bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))

    def mouseMoveEvent(self, event):
        index = self.indexAt(event.position())
        self.setToolTip("" if index is None else self.describe(index))


class TileTypesDialog(QDialog):
    def __init__(self, editor, ts, image):
        super().__init__(editor)
        self.editor = editor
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
