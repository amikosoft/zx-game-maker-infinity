"""Editor de los PNG del proyecto (los de Next): tiles, sprites y pantallas.

Lienzo con zoom y rejilla, lapiz, goma, cuentagotas, relleno, rectangulo, seleccion con copiar y pegar,
deshacer / rehacer. Se pinta con colores de 9 bits de Next (3 bits por canal, RGB333), asi todo lo que
se pinta se convierte sin perdidas. Debajo de la paleta se avisa de los limites de cada tipo de imagen.
"""
import os
from collections import deque

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QImage, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QScrollArea, QSlider, QVBoxLayout, QWidget)

from builder import QtUi

TEXTS = {
    "Spanish": {
        "title": "EDITOR PNG · {file}",
        "pencil": "Lápiz", "eraser": "Goma", "picker": "Cuentagotas", "fill": "Relleno", "rect": "Rectángulo",
        "select": "Selección", "filled": "Rectángulo relleno", "text": "Texto",
        "text_placeholder": "Texto a escribir", "font": "Fuente:", "palette": "Paleta de Next (512 colores)",
        "placing_text": "Texto: clic para escribirlo, Esc cancela",
        "undo": "Deshacer", "redo": "Rehacer", "copy": "Copiar", "paste": "Pegar",
        "zoom": "Zoom:", "grid": "Rejilla", "color": "Color", "transparent": "Transparente",
        "used": "Colores de la imagen", "preview": "Tamaño real",
        "save": "GUARDAR", "save_build": "GUARDAR Y COMPILAR", "close": "CERRAR",
        "saved": "Guardado {path}", "save_error": "No se pudo guardar:\n{error}",
        "load_error": "No se pudo abrir {path}", "unsaved": "Hay cambios sin guardar. ¿Guardar antes de salir?",
        "pos": "x {x}, y {y}", "selection": "selección {w}×{h}", "pasting": "Pegando: clic para colocar, Esc cancela",
        "sprites_ok": "Sprites: {n} de 15 colores (más el transparente) entre {files}.",
        "sprites_bad": "Sprites: {n} colores entre {files}. Máximo 15 por hoja (más el transparente): no compilará.",
        "sprites_size": "El ancho y el alto deben ser múltiplos de 16.",
        "tiles_ok": "Tiles: {n} de 256 colores entre {files} (los tiles de delante y los que parpadean cuentan aparte).",
        "tiles_bad": "Tiles: {n} colores entre {files}. Máximo 256: no compilará.",
        "tiles_size": "El ancho y el alto deben ser múltiplos de 8.",
        "screen_ok": "Pantalla de 256×192 con {n} colores (si no caben en la paleta se reducen al compilar).",
        "screen_size": "La pantalla mide {w}×{h}: debe medir 256×192.",
        "other": "{w}×{h} píxeles, {n} colores.",
    },
    "English": {
        "title": "PNG EDITOR · {file}",
        "pencil": "Pencil", "eraser": "Eraser", "picker": "Picker", "fill": "Fill", "rect": "Rectangle",
        "select": "Select", "filled": "Filled rectangle", "text": "Text",
        "text_placeholder": "Text to write", "font": "Font:", "palette": "Next palette (512 colours)",
        "placing_text": "Text: click to write it, Esc cancels",
        "undo": "Undo", "redo": "Redo", "copy": "Copy", "paste": "Paste",
        "zoom": "Zoom:", "grid": "Grid", "color": "Colour", "transparent": "Transparent",
        "used": "Image colours", "preview": "Actual size",
        "save": "SAVE", "save_build": "SAVE AND BUILD", "close": "CLOSE",
        "saved": "Saved {path}", "save_error": "Could not save:\n{error}",
        "load_error": "Could not open {path}", "unsaved": "There are unsaved changes. Save before leaving?",
        "pos": "x {x}, y {y}", "selection": "selection {w}×{h}", "pasting": "Pasting: click to place, Esc cancels",
        "sprites_ok": "Sprites: {n} of 15 colours (plus transparent) between {files}.",
        "sprites_bad": "Sprites: {n} colours between {files}. 15 max per sheet (plus transparent): it won't build.",
        "sprites_size": "Width and height must be multiples of 16.",
        "tiles_ok": "Tiles: {n} of 256 colours between {files} (front and blinking tiles count apart).",
        "tiles_bad": "Tiles: {n} colours between {files}. 256 max: it won't build.",
        "tiles_size": "Width and height must be multiples of 8.",
        "screen_ok": "256×192 screen with {n} colours (reduced when building if they don't fit the palette).",
        "screen_size": "The screen is {w}×{h}: it must be 256×192.",
        "other": "{w}×{h} pixels, {n} colours.",
    },
}

TOOLS = ("pencil", "eraser", "picker", "fill", "rect", "select", "text")
ZOOMS = (1, 2, 3, 4, 6, 8, 12, 16, 24)
UNDO_LIMIT = 100
ALPHA_LIMIT = 128            # como NextGraphics: alfa menor = transparente
# los otros tiles cuyos colores comparten la paleta de Layer 2
TILE_PARTNERS = {"tiles.png": "darktiles.png", "darktiles.png": "tiles.png"}
# los de 8x8 (balas, espada) van detras de cada hoja de sprites y comparten sus 15 colores
SPRITE_EXTRAS = ("bullet.png", "bulletOverhead.png", "enemyBullet.png", "sword.png")


def level8(c3):
    return round(c3 * 255 / 7)


def level3(c8):
    return round(c8 * 7 / 255)


def imageColors(image):
    """Colores opacos (RGB333) de una QImage y si tiene pixeles transparentes."""
    img = image.convertToFormat(QImage.Format.Format_ARGB32)
    data = bytes(img.constBits())[:img.sizeInBytes()]
    values = set(memoryview(data).cast("I"))
    colors, transparent = set(), False
    for v in values:
        if (v >> 24) < ALPHA_LIMIT:
            transparent = True
        else:
            colors.add((level3((v >> 16) & 255), level3((v >> 8) & 255), level3(v & 255)))
    return colors, transparent


def fontData(name):
    """768 bytes (caracteres 32..127) de una fuente de bin/fnts. "default" es la de la ROM: se lee del
    48.rom de los emuladores si esta; si no, SEBasic (parecida)."""
    from builder.FontEditor import FONT_SIZE, FONTS_DIR, fontPath
    if name and name != "default" and os.path.isfile(fontPath(name)):
        with open(fontPath(name), "rb") as f:
            return f.read(FONT_SIZE).ljust(FONT_SIZE, b"\0")
    root = os.path.dirname(os.path.dirname(FONTS_DIR.rstrip(os.sep).rsplit(os.sep, 1)[0]))
    emulators = os.path.join(root, "emulators")
    if os.path.isdir(emulators):
        for folder, _dirs, files in os.walk(emulators):
            if "48.rom" in files:
                with open(os.path.join(folder, "48.rom"), "rb") as f:
                    data = f.read()
                if len(data) >= 0x4000:
                    return data[0x3D00:0x3D00 + FONT_SIZE]
    with open(fontPath("SEBasic"), "rb") as f:
        return f.read(FONT_SIZE).ljust(FONT_SIZE, b"\0")


def textImage(data, text, color):
    """Texto con la fuente (8x8 por caracter): la tinta en color y el resto transparente."""
    image = QImage(max(1, len(text)) * 8, 8, QImage.Format.Format_ARGB32)
    image.fill(0)
    ink = color.rgba()
    for i, ch in enumerate(text):
        code = ord(ch) - 32
        if not 0 <= code < 96:
            continue
        for row in range(8):
            byte = data[code * 8 + row]
            for bit in range(8):
                if byte & (0x80 >> bit):
                    image.setPixel(i * 8 + bit, row, ink)
    return image


class Rgb333Picker(QWidget):
    """Los 512 colores de Next: 8 bloques de 8x8 (uno por nivel de rojo; verde hacia abajo, azul a la derecha)."""
    CELL = 8

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setFixedSize(32 * self.CELL, 16 * self.CELL)
        self.setCursor(Qt.CursorShape.CrossCursor)

    @staticmethod
    def cellOf(color):
        r, g, b = color
        return (r % 4) * 8 + b, (r // 4) * 8 + g

    def paintEvent(self, _event):
        c = self.CELL
        p = QPainter(self)
        for r in range(8):
            for g in range(8):
                for b in range(8):
                    x, y = self.cellOf((r, g, b))
                    p.fillRect(x * c, y * c, c, c, QColor(level8(r), level8(g), level8(b)))
        if self.editor.color is not None:
            x, y = self.cellOf(self.editor.color)
            p.setPen(QPen(QColor(255, 255, 255), 1))
            p.drawRect(x * c - 1, y * c - 1, c + 1, c + 1)
            p.setPen(QPen(QColor(0, 0, 0), 1))
            p.drawRect(x * c - 2, y * c - 2, c + 3, c + 3)
        p.end()

    def mousePressEvent(self, event):
        x, y = int(event.position().x()) // self.CELL, int(event.position().y()) // self.CELL
        if 0 <= x < 32 and 0 <= y < 16:
            self.editor.setColor((x // 8 + (y // 8) * 4, y % 8, x % 8))

    mouseMoveEvent = mousePressEvent


class PngCanvas(QWidget):
    """Imagen ampliada con rejilla; traduce el raton a pixeles para el editor."""

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.checker = QPixmap(16, 16)
        # cuadros oscuros: los graficos del Spectrum suelen ser claros (sprites blancos)
        self.checker.fill(QColor(40, 40, 40))
        p = QPainter(self.checker)
        p.fillRect(0, 0, 8, 8, QColor(64, 64, 64))
        p.fillRect(8, 8, 8, 8, QColor(64, 64, 64))
        p.end()

    def sizeHint(self):
        image, zoom = self.editor.image, self.editor.zoom
        return QSize(image.width() * zoom, image.height() * zoom)

    def refreshSize(self):
        self.setFixedSize(self.sizeHint())
        self.update()

    def pixelAt(self, pos):
        z = self.editor.zoom
        return QPoint(int(pos.x()) // z, int(pos.y()) // z)

    def paintEvent(self, _event):
        ed = self.editor
        z = ed.zoom
        w, h = ed.image.width(), ed.image.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        p.drawTiledPixmap(0, 0, w * z, h * z, self.checker)
        p.drawImage(QRect(0, 0, w * z, h * z), ed.image)
        # rejilla: celdas de 8 (o 16 en sprites) y, con zoom grande, cada pixel
        if ed.gridCheck.isChecked():
            if z >= 8:
                p.setPen(QPen(QColor(128, 128, 128, 60), 1))
                for x in range(0, w):
                    p.drawLine(x * z, 0, x * z, h * z)
                for y in range(0, h):
                    p.drawLine(0, y * z, w * z, y * z)
            if z >= 2:
                cell = ed.cellSize
                p.setPen(QPen(QColor(0, 160, 255, 150), 1))
                for x in range(0, w + 1, cell):
                    p.drawLine(x * z, 0, x * z, h * z)
                for y in range(0, h + 1, cell):
                    p.drawLine(0, y * z, w * z, y * z)
        # rectangulo o seleccion en curso, seleccion hecha y bloque que se pega
        dashed = QPen(QColor(255, 255, 255), 1, Qt.PenStyle.DashLine)
        if ed.dragRect is not None:
            r = ed.dragRect
            if ed.tool == "rect":
                p.fillRect(QRect(r.x() * z, r.y() * z, r.width() * z, r.height() * z), QColor(255, 255, 255, 60))
            p.setPen(dashed)
            p.drawRect(r.x() * z, r.y() * z, r.width() * z - 1, r.height() * z - 1)
        elif ed.selection is not None:
            r = ed.selection
            p.setPen(QPen(QColor(0, 0, 0), 1))
            p.drawRect(r.x() * z, r.y() * z, r.width() * z - 1, r.height() * z - 1)
            p.setPen(dashed)
            p.drawRect(r.x() * z, r.y() * z, r.width() * z - 1, r.height() * z - 1)
        stamp = ed.clipboard if ed.pasting else ed.currentTextImage() if ed.tool == "text" else None
        if stamp is not None and ed.pastePos is not None:
            c = stamp
            target = QRect(ed.pastePos.x() * z, ed.pastePos.y() * z, c.width() * z, c.height() * z)
            p.setOpacity(0.8)
            p.drawImage(target, c)
            p.setOpacity(1)
            p.setPen(dashed)
            p.drawRect(target.adjusted(0, 0, -1, -1))
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.editor.press(self.pixelAt(event.position()))

    def mouseMoveEvent(self, event):
        pixel = self.pixelAt(event.position())
        self.editor.move(pixel, bool(event.buttons() & Qt.MouseButton.LeftButton))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.editor.release(self.pixelAt(event.position()))

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.editor.stepZoom(1 if event.angleDelta().y() > 0 else -1)
            event.accept()
        else:
            event.ignore()


class PngEditorPage(QtUi.EditorPage):
    """kind: "sprites", "tiles", "screen" u "other" (decide rejilla, goma y limites que se avisan).
    onClose: se llama al cerrar (vuelve a la lista de la que se abrio)."""

    def __init__(self, app, path, kind, onClose):
        self.t = TEXTS.get(app.current_lang, TEXTS["English"])
        super().__init__(app, self.t["title"].format(file=os.path.basename(path)))
        self.path, self.kind, self.onClose = path, kind, onClose
        loaded = QImage(path)
        if loaded.isNull():
            self.body.addWidget(QtUi.label(self.t["load_error"].format(path=path), "error", wrap=True))
            self.body.addStretch(1)
            self.addFooterButton(self.t["close"], "danger", onClose)
            self.image = None
            return
        # la goma deja transparente si el PNG tiene transparencia (sprites, balas); si no, negro
        self.hasAlpha = loaded.hasAlphaChannel() or kind in ("sprites", "extra")
        self.image = loaded.convertToFormat(QImage.Format.Format_ARGB32)
        self.cellSize = 16 if kind == "sprites" else 8
        self.color = (7, 7, 7)       # None = transparente
        self.tool = "pencil"
        self.zoom = max(1, min(16, 960 // max(1, self.image.width()), 640 // max(1, self.image.height())))
        self.zoom = max(z for z in ZOOMS if z <= self.zoom)
        self.undoStack, self.redoStack = [], []
        self.dirty = False
        self.lastPixel = None
        self.dragStart = None
        self.dragRect = None
        self.selection = None
        self.clipboard = None
        self.pasting = False
        self.pastePos = None
        self.fontCache = {}
        self.partnerColors = self.loadPartnerColors()
        self.build()
        self.refreshColors()

    # ------------------------------------------------------------------ interfaz
    def build(self):
        t = self.t
        # cabecera: zoom y rejilla
        self.headerLayout.addWidget(QtUi.label(t["zoom"], "muted"))
        self.zoomCombo = QComboBox()
        for z in ZOOMS:
            self.zoomCombo.addItem(f"{z}x", z)
        self.zoomCombo.setCurrentIndex(ZOOMS.index(self.zoom))
        self.zoomCombo.currentIndexChanged.connect(lambda _i: self.setZoom(self.zoomCombo.currentData()))
        self.headerLayout.addWidget(self.zoomCombo)
        self.gridCheck = QCheckBox(t["grid"])
        self.gridCheck.setChecked(True)
        self.gridCheck.toggled.connect(lambda _c: self.canvas.update())
        self.headerLayout.addWidget(self.gridCheck)

        columns = QHBoxLayout()
        columns.setSpacing(12)
        self.body.addLayout(columns, 1)

        # --- herramientas
        toolsBox = QVBoxLayout()
        toolsBox.setSpacing(4)
        self.toolButtons = {}
        for tool in TOOLS:
            btn = QtUi.button(t[tool], "toggle", lambda _c=False, name=tool: self.setTool(name))
            btn.setCheckable(True)
            toolsBox.addWidget(btn)
            self.toolButtons[tool] = btn
        self.filledCheck = QCheckBox(t["filled"])
        toolsBox.addWidget(self.filledCheck)
        # texto con una fuente del juego (por defecto, la del proyecto)
        self.textEdit = QLineEdit()
        self.textEdit.setPlaceholderText(t["text_placeholder"])
        self.textEdit.textChanged.connect(lambda _t: self.textChanged())
        toolsBox.addWidget(self.textEdit)
        toolsBox.addWidget(QtUi.label(t["font"], "muted"))
        self.fontCombo = QComboBox()
        from builder.FontsList import findFonts
        from builder.GameAttributes import getGameAttribute
        from builder.helper import MAPS_FILE
        self.fontCombo.addItems(findFonts())
        projectFont = str(getGameAttribute("fontCustom", "default", MAPS_FILE))
        if self.fontCombo.findText(projectFont) >= 0:
            self.fontCombo.setCurrentText(projectFont)
        self.fontCombo.currentIndexChanged.connect(lambda _i: self.canvas.update())
        toolsBox.addWidget(self.fontCombo)
        toolsBox.addWidget(QtUi.separator())
        for key, callback in (("undo", self.undo), ("redo", self.redo), ("copy", self.copy), ("paste", self.startPaste)):
            btn = QtUi.button(t[key], None, callback)
            toolsBox.addWidget(btn)
            setattr(self, key + "Button", btn)
        toolsBox.addStretch(1)
        columns.addLayout(toolsBox)

        # --- lienzo
        self.canvas = PngCanvas(self)
        scroll = QScrollArea()
        scroll.setWidget(self.canvas)
        scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        columns.addWidget(scroll, 1)
        self.canvas.refreshSize()

        # --- color, colores de la imagen, limites y vista previa
        panel = QtUi.floatingPanel(QFrame())
        panel.setFixedWidth(300)
        side = QVBoxLayout(panel)
        side.setContentsMargins(12, 12, 12, 12)
        side.setSpacing(6)
        side.addWidget(QtUi.label(t["color"], "heading"))
        self.swatch = QLabel()
        self.swatch.setFixedHeight(32)
        side.addWidget(self.swatch)
        self.sliders = []
        sliders = QGridLayout()
        for row, name in enumerate("RGB"):
            sliders.addWidget(QtUi.label(name, "muted"), row, 0)
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, 7)
            slider.valueChanged.connect(lambda _v: self.slidersChanged())
            sliders.addWidget(slider, row, 1)
            value = QtUi.label("0", "muted")
            sliders.addWidget(value, row, 2)
            self.sliders.append((slider, value))
        side.addLayout(sliders)
        side.addWidget(QtUi.label(t["palette"], "muted"))
        self.picker = Rgb333Picker(self)
        side.addWidget(self.picker, 0, Qt.AlignmentFlag.AlignHCenter)
        if self.hasAlpha:
            side.addWidget(QtUi.button(t["transparent"], None, lambda: self.setColor(None)))
        side.addWidget(QtUi.label(t["used"], "muted"))
        self.usedGrid = QGridLayout()
        self.usedGrid.setSpacing(2)
        usedBox = QWidget()
        usedBox.setLayout(self.usedGrid)
        usedScroll = QScrollArea()
        usedScroll.setWidgetResizable(True)
        usedScroll.setFrameShape(QFrame.Shape.NoFrame)
        usedScroll.setWidget(usedBox)
        usedScroll.setMaximumHeight(100)
        side.addWidget(usedScroll)
        self.limitsLabel = QtUi.label("", "muted", wrap=True)
        side.addWidget(self.limitsLabel)
        side.addWidget(QtUi.label(t["preview"], "muted"))
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setObjectName("viewer")       # fondo gris en el tema claro: se ven los blancos
        previewScroll = QScrollArea()
        previewScroll.setWidget(self.preview)
        previewScroll.setWidgetResizable(True)
        previewScroll.setFrameShape(QFrame.Shape.NoFrame)
        side.addWidget(previewScroll, 1)
        columns.addWidget(panel)

        self.addFooterButton(t["save_build"], "primary", lambda: self.app.save_and_build(self.save))
        self.addFooterButton(t["save"], "primary", self.saveAndStay)
        self.addFooterButton(t["close"], "danger", self.closeEditor)

        shortcuts = ((QKeySequence.StandardKey.Undo, self.undo), (QKeySequence.StandardKey.Redo, self.redo),
                     (QKeySequence.StandardKey.Copy, self.copy), (QKeySequence.StandardKey.Paste, self.startPaste),
                     (QKeySequence(Qt.Key.Key_Escape), self.cancel), (QKeySequence.StandardKey.Delete, self.clearSelection))
        for keys, callback in shortcuts:
            QShortcut(keys, self, callback)
        self.setTool("pencil")
        self.setColor(self.color)
        self.updateButtons()

    # ------------------------------------------------------------------ estado
    def setTool(self, tool):
        self.tool = tool
        for name, btn in self.toolButtons.items():
            btn.setChecked(name == tool)
        if tool != "select":
            self.selection = None
        self.pasting = False
        self.updateButtons()
        self.canvas.update()

    def setZoom(self, zoom):
        self.zoom = zoom
        self.canvas.refreshSize()

    def stepZoom(self, step):
        index = max(0, min(len(ZOOMS) - 1, ZOOMS.index(self.zoom) + step))
        self.zoomCombo.setCurrentIndex(index)

    def setColor(self, color):
        self.color = color
        for (slider, value), c in zip(self.sliders, color or (0, 0, 0)):
            slider.blockSignals(True)
            slider.setValue(c)
            slider.blockSignals(False)
            value.setText(str(c))
        if color is None:
            self.swatch.setText(self.t["transparent"])
            self.swatch.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.swatch.setStyleSheet("background: transparent; border: 1px dashed gray;")
        else:
            self.swatch.setText("")
            r, g, b = (level8(c) for c in color)
            self.swatch.setStyleSheet(f"background: rgb({r},{g},{b}); border: 1px solid gray;")
        self.colorShown()

    def colorShown(self):
        if hasattr(self, "picker"):
            self.picker.update()
        self.canvas.update()

    def textChanged(self):
        if self.textEdit.text() and self.tool != "text":
            self.setTool("text")
        self.canvas.update()

    def currentTextImage(self):
        text = self.textEdit.text()
        if not text:
            return None
        font = self.fontCombo.currentText()
        if font not in self.fontCache:
            self.fontCache[font] = fontData(font)
        return textImage(self.fontCache[font], text, self.qcolor(self.color or (0, 0, 0)))

    def slidersChanged(self):
        self.setColor(tuple(slider.value() for slider, _v in self.sliders))

    def qcolor(self, color):
        if color is None:
            return QColor(0, 0, 0, 0)
        return QColor(*(level8(c) for c in color))

    def eraserColor(self):
        return None if self.hasAlpha else (0, 0, 0)

    def updateButtons(self):
        self.undoButton.setEnabled(bool(self.undoStack))
        self.redoButton.setEnabled(bool(self.redoStack))
        self.copyButton.setEnabled(self.selection is not None)
        self.pasteButton.setEnabled(self.clipboard is not None)

    def inside(self, pixel):
        return 0 <= pixel.x() < self.image.width() and 0 <= pixel.y() < self.image.height()

    # ------------------------------------------------------------------ deshacer
    def pushUndo(self):
        self.undoStack.append(self.image.copy())
        if len(self.undoStack) > UNDO_LIMIT:
            self.undoStack.pop(0)
        self.redoStack.clear()
        self.dirty = True
        self.updateButtons()

    def undo(self):
        if self.undoStack:
            self.redoStack.append(self.image)
            self.image = self.undoStack.pop()
            self.changed()

    def redo(self):
        if self.redoStack:
            self.undoStack.append(self.image)
            self.image = self.redoStack.pop()
            self.changed()

    def changed(self):
        """Tras cada cambio terminado: lienzo, vista previa, colores y limites."""
        self.dirty = True
        self.updateButtons()
        self.canvas.update()
        self.refreshColors()

    # ------------------------------------------------------------------ dibujo
    def plot(self, pixel, color):
        if self.inside(pixel):
            self.image.setPixelColor(pixel, self.qcolor(color))

    def line(self, a, b, color):
        """Bresenham: el trazo no deja huecos al mover rapido el raton."""
        x0, y0, x1, y1 = a.x(), a.y(), b.x(), b.y()
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.plot(QPoint(x0, y0), color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def floodFill(self, start, color):
        target = self.image.pixel(start)
        new = self.qcolor(color).rgba()
        if target == new:
            return
        w, h = self.image.width(), self.image.height()
        queue = deque([(start.x(), start.y())])
        seen = {(start.x(), start.y())}
        while queue:
            x, y = queue.popleft()
            if self.image.pixel(x, y) != target:
                continue
            self.image.setPixel(x, y, new)
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen:
                    seen.add((nx, ny))
                    queue.append((nx, ny))

    def fillRect(self, rect, color, filled):
        p = QPainter(self.image)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        c = self.qcolor(color)
        if filled or rect.width() <= 2 or rect.height() <= 2:
            p.fillRect(rect, c)
        else:
            x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
            p.fillRect(QRect(x, y, w, 1), c)
            p.fillRect(QRect(x, y + h - 1, w, 1), c)
            p.fillRect(QRect(x, y, 1, h), c)
            p.fillRect(QRect(x + w - 1, y, 1, h), c)
        p.end()

    def rectFrom(self, a, b):
        r = QRect(a, b).normalized()
        return r.intersected(QRect(0, 0, self.image.width(), self.image.height()))

    # ------------------------------------------------------------------ raton
    def press(self, pixel):
        if self.pasting:
            if self.clipboard is not None:
                self.pushUndo()
                p = QPainter(self.image)
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
                p.drawImage(pixel, self.clipboard)
                p.end()
                self.changed()
            return
        if self.tool == "text":
            stamp = self.currentTextImage()
            if stamp is not None:
                self.pushUndo()
                p = QPainter(self.image)
                p.drawImage(pixel, stamp)       # encima: el fondo del texto es transparente
                p.end()
                self.changed()
            return
        if not self.inside(pixel):
            return
        tool = self.tool
        if tool == "picker":
            c = self.image.pixelColor(pixel)
            if c.alpha() < ALPHA_LIMIT:
                if self.hasAlpha:
                    self.setColor(None)
            else:
                self.setColor((level3(c.red()), level3(c.green()), level3(c.blue())))
        elif tool == "fill":
            self.pushUndo()
            self.floodFill(pixel, self.color)
            self.changed()
        elif tool in ("pencil", "eraser"):
            self.pushUndo()
            self.lastPixel = pixel
            self.plot(pixel, self.color if tool == "pencil" else self.eraserColor())
            self.canvas.update()
        elif tool in ("rect", "select"):
            self.dragStart = pixel
            self.dragRect = self.rectFrom(pixel, pixel)
            self.selection = None
            self.canvas.update()

    def move(self, pixel, pressed):
        status = self.t["pos"].format(x=pixel.x(), y=pixel.y()) if self.inside(pixel) else ""
        if self.pasting or self.tool == "text":
            self.pastePos = pixel
            self.canvas.update()
            status = self.t["pasting" if self.pasting else "placing_text"]
        elif pressed and self.tool in ("pencil", "eraser") and self.lastPixel is not None:
            self.line(self.lastPixel, pixel, self.color if self.tool == "pencil" else self.eraserColor())
            self.lastPixel = pixel
            self.canvas.update()
        elif pressed and self.dragStart is not None:
            self.dragRect = self.rectFrom(self.dragStart, pixel)
            status += " · " + self.t["selection"].format(w=self.dragRect.width(), h=self.dragRect.height())
            self.canvas.update()
        self.setStatus(status)

    def release(self, _pixel):
        if self.tool in ("pencil", "eraser") and self.lastPixel is not None:
            self.lastPixel = None
            self.changed()
        elif self.dragRect is not None:
            rect, self.dragRect, self.dragStart = self.dragRect, None, None
            if rect.isValid() and not rect.isEmpty():
                if self.tool == "rect":
                    self.pushUndo()
                    self.fillRect(rect, self.color, self.filledCheck.isChecked())
                    self.changed()
                else:
                    self.selection = rect
            self.updateButtons()
            self.canvas.update()

    # ------------------------------------------------------------------ seleccion
    def copy(self):
        if self.selection is not None:
            self.clipboard = self.image.copy(self.selection)
            self.updateButtons()

    def startPaste(self):
        if self.clipboard is not None:
            self.pasting = True
            self.selection = None
            self.setStatus(self.t["pasting"])
            self.canvas.update()

    def clearSelection(self):
        if self.selection is not None:
            self.pushUndo()
            self.fillRect(self.selection, self.eraserColor(), True)
            self.changed()

    def cancel(self):
        if self.tool == "text":
            self.textEdit.clear()
        self.pasting = False
        self.selection = None
        self.dragRect = self.dragStart = None
        self.setStatus("")
        self.updateButtons()
        self.canvas.update()

    # ------------------------------------------------------------------ colores y limites
    def loadPartnerColors(self):
        """(nombres, colores) de los otros PNG con los que comparte paleta: tiles / darktiles (Layer 2) y
        cada hoja de sprites con los de 8x8 (balas, espada). Con 8x8 se cuenta con sprites.png."""
        name = os.path.basename(self.path)
        if self.kind == "tiles":
            partners = [TILE_PARTNERS[name]] if name in TILE_PARTNERS else []
        elif self.kind == "sprites":
            partners = list(SPRITE_EXTRAS)
        elif self.kind == "extra":
            partners = ["sprites.png"] + [p for p in SPRITE_EXTRAS if p != name]
        else:
            partners = []
        names, colors = [], set()
        for partner in partners:
            image = QImage(os.path.join(os.path.dirname(self.path), partner))
            if not image.isNull():
                names.append(partner)
                colors |= imageColors(image)[0]
        return names, colors

    def refreshColors(self):
        colors, transparent = imageColors(self.image)
        # colores usados: botones para elegirlos
        while self.usedGrid.count():
            item = self.usedGrid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for i, color in enumerate(sorted(colors)):
            btn = QtUi.button("", None, lambda _c=False, col=color: self.setColor(col))
            btn.setFixedSize(26, 22)
            r, g, b = (level8(c) for c in color)
            btn.setStyleSheet(f"background: rgb({r},{g},{b}); border: 1px solid gray; min-width: 0; padding: 0;")
            btn.setToolTip(f"RGB333 {color[0]} {color[1]} {color[2]}")
            self.usedGrid.addWidget(btn, i // 9, i % 9)
        # limites del tipo de imagen
        w, h = self.image.width(), self.image.height()
        t, n, bad = self.t, len(colors), False
        partners, partnerColors = self.partnerColors
        files = ", ".join([os.path.basename(self.path)] + partners)
        if self.kind in ("sprites", "extra"):
            total = len(colors | partnerColors)
            bad = total > 15
            text = t["sprites_bad" if bad else "sprites_ok"].format(n=total, files=files)
            if self.kind == "sprites" and (w % 16 or h % 16):
                text, bad = text + " " + t["sprites_size"], True
        elif self.kind == "tiles":
            total = len(colors | partnerColors)
            bad = total > 256
            text = t["tiles_bad" if bad else "tiles_ok"].format(n=total, files=files)
            if w % 8 or h % 8:
                text, bad = text + " " + t["tiles_size"], True
        elif self.kind == "screen":
            bad = (w, h) != (256, 192)
            text = t["screen_size"].format(w=w, h=h) if bad else t["screen_ok"].format(n=n)
        else:
            text = t["other"].format(w=w, h=h, n=n)
        self.limitsLabel.setText(text)
        QtUi.setRole(self.limitsLabel, "error" if bad else "muted")
        self.preview.setPixmap(QPixmap.fromImage(self.image))

    # ------------------------------------------------------------------ guardar
    def save(self):
        """Guarda el PNG. Devuelve True si se ha guardado (lo usa app.save_and_build)."""
        image = self.image if self.hasAlpha else self.image.convertToFormat(QImage.Format.Format_RGB888)
        if not image.save(self.path, "PNG"):
            QtUi.error(self.app, self.t["title"].format(file=os.path.basename(self.path)),
                       self.t["save_error"].format(error=self.path))
            return False
        self.dirty = False
        self.app.log_write(self.t["saved"].format(path=self.path) + "\n")
        return True

    def saveAndStay(self):
        if self.save():
            self.setStatus(self.t["saved"].format(path=os.path.basename(self.path)), "ok")

    def canLeave(self):
        if self.image is None or not self.dirty:
            return True
        answer = QtUi.askYesNoCancel(self.app, self.t["title"].format(file=os.path.basename(self.path)),
                                     self.t["unsaved"])
        if answer is None:
            return False
        if answer:
            return self.save()
        self.dirty = False      # descartados: que no se vuelva a preguntar al cambiar de pagina
        return True

    def closeEditor(self):
        if self.canLeave():
            self.onClose()
