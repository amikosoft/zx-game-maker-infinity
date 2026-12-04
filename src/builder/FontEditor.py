import os
import re
import shutil

from PIL import Image
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from builder import QtUi
from builder.GameAttributes import loadGameAttributes, saveGameAttributes

FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bin", "fnts")
FIRST_CHAR = 32
CHAR_COUNT = 96          # caracteres 32..127, 8 bytes cada uno (768 bytes)
FONT_SIZE = CHAR_COUNT * 8
VALID_NAME = re.compile(r"^[A-Za-z0-9_-]+$")

MAP_COLUMNS = 16
MAP_ROWS = (CHAR_COUNT + MAP_COLUMNS - 1) // MAP_COLUMNS
PREVIEW_TEXT = "ZX Infinity 0123456789 !?"

# Colores del Spectrum para los lienzos (no dependen del tema)
INK = QColor("#ffffff")
PAPER = QColor("#000000")
GRID_LINE = QColor("#333333")
SELECTION = QColor("#00ffff")

TEXTS = {
    "Spanish": {
        "title": "Editor de fuente",
        "char": "Caracter {code}  '{chr}'",
        "clear": "Limpiar", "invert": "Invertir", "flip_h": "Espejo H", "flip_v": "Espejo V",
        "copy": "Copiar", "paste": "Pegar",
        "save": "GUARDAR", "close": "CERRAR", "save_build": "GUARDAR Y COMPILAR",
        "help": "Clic en el mapa para elegir caracter; clic o arrastrar en la rejilla para pintar.",
        "unsaved": "Hay cambios sin guardar. ¿Guardar antes de salir?",
        "saved": "Fuente guardada: {path}",
        "save_error": "No se pudo guardar la fuente:\n{error}",
        "name_prompt": "Nombre de la nueva fuente:",
        "rename_prompt": "Nuevo nombre para '{name}':",
        "bad_name": "Nombre no valido. Usa solo letras, numeros, '_' y '-'.",
        "exists": "Ya existe una fuente con ese nombre.",
    },
    "English": {
        "title": "Font editor",
        "char": "Character {code}  '{chr}'",
        "clear": "Clear", "invert": "Invert", "flip_h": "Flip H", "flip_v": "Flip V",
        "copy": "Copy", "paste": "Paste",
        "save": "SAVE", "close": "CLOSE", "save_build": "SAVE AND BUILD",
        "help": "Click the font map to pick a character; click or drag on the grid to paint.",
        "unsaved": "There are unsaved changes. Save before leaving?",
        "saved": "Font saved: {path}",
        "save_error": "The font could not be saved:\n{error}",
        "name_prompt": "Name for the new font:",
        "rename_prompt": "New name for '{name}':",
        "bad_name": "Invalid name. Use only letters, digits, '_' and '-'.",
        "exists": "A font with that name already exists.",
    },
}


def texts(app):
    return TEXTS.get(app.current_lang, TEXTS["English"])


def fontPath(name):
    return os.path.join(FONTS_DIR, name + ".fnt")


def askFontName(app, prompt, initial=""):
    """Pide un nombre de fuente valido y que no exista. Devuelve None si se cancela."""
    t = texts(app)
    while True:
        name = QtUi.askText(app, t["title"], prompt, initial)
        if name is None:
            return None
        if not VALID_NAME.match(name) or name.lower() == "default":
            QtUi.error(app, t["title"], t["bad_name"])
        elif os.path.exists(fontPath(name)):
            QtUi.error(app, t["title"], t["exists"])
        else:
            return name
        initial = name


def duplicateFont(app, name):
    """Copia la fuente con un nombre nuevo. Devuelve el nombre nuevo o None."""
    newName = askFontName(app, texts(app)["name_prompt"], name + "_copy")
    if newName:
        shutil.copyfile(fontPath(name), fontPath(newName))
    return newName


def renameFont(app, name, mapsFile):
    """Renombra la fuente; si el mapa la usaba (fontCustom), se actualiza tambien. Devuelve el nombre nuevo o None."""
    newName = askFontName(app, texts(app)["rename_prompt"].format(name=name), name)
    if not newName:
        return None
    os.rename(fontPath(name), fontPath(newName))
    if os.path.isfile(mapsFile):
        with open(mapsFile, "r", encoding="utf-8") as f:
            content = f.read()
        pattern = r'(<property name="fontCustom"[^>]*value=")' + re.escape(name) + r'"'
        updated = re.sub(pattern, lambda m: m.group(1) + newName + '"', content)
        if updated != content:
            with open(mapsFile, "w", encoding="utf-8") as f:
                f.write(updated)
    # y en los atributos del juego del proyecto, si los tiene
    attributes = loadGameAttributes()
    if attributes is not None and attributes.get("fontCustom") == name:
        attributes["fontCustom"] = newName
        saveGameAttributes(attributes)
    return newName


def renderText(data, text, scale=2, fg=(255, 255, 255), bg=(0, 0, 0)):
    img = Image.new("RGB", (len(text) * 8, 8), bg)
    pixels = img.load()
    for i, ch in enumerate(text):
        code = ord(ch) - FIRST_CHAR
        if not 0 <= code < CHAR_COUNT:
            continue
        for row in range(8):
            byte = data[code * 8 + row]
            for bit in range(8):
                if byte & (0x80 >> bit):
                    pixels[i * 8 + bit, row] = fg
    return img.resize((img.width * scale, img.height * scale), Image.NEAREST)


def toQImage(img):
    """Imagen de PIL a QImage (copia propia, no depende del buffer de PIL)."""
    img = img.convert("RGB")
    data = img.tobytes()
    return QImage(data, img.width, img.height, img.width * 3, QImage.Format.Format_RGB888).copy()


class PixelImageView(QWidget):
    """Muestra una imagen pixelada ampliada al mayor factor entero que cabe, centrada y sin suavizar."""

    def __init__(self, parent=None, minScale=1):
        super().__init__(parent)
        self.image = None
        self.minScale = minScale
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def setImage(self, image):
        self.image = image
        if image is not None:
            self.setMinimumSize(image.width() * self.minScale, image.height() * self.minScale)
        self.update()

    def paintEvent(self, _event):
        if self.image is None or self.image.isNull():
            return
        w, h = self.image.width(), self.image.height()
        scale = max(1, min(self.width() // w, self.height() // h))
        target = QRect((self.width() - w * scale) // 2, (self.height() - h * scale) // 2, w * scale, h * scale)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        painter.drawImage(target, self.image)


class FontMapView(QWidget):
    """Mapa con todos los caracteres de la fuente (clic para elegir uno) y debajo el texto de prueba."""

    MAP_W = MAP_COLUMNS * 9 + 1            # ancho del mapa en pixeles del Spectrum (8 + 1 de separacion)
    MAP_H = MAP_ROWS * 9 + 1
    PREVIEW_W = len(PREVIEW_TEXT) * 8
    GAP = 4                                # separacion entre el mapa y el texto de prueba

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(self.PREVIEW_W, (self.MAP_H + self.GAP + 8) * 2)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def sizeHint(self):
        return QSize(self.MAP_W * 3, (self.MAP_H + self.GAP + 8) * 3)

    def geometryInfo(self):
        # escala entera del mapa; el texto de prueba usa la mayor que no sea mas ancha que el mapa
        scale = max(1, min(self.width() // self.MAP_W, self.height() // (self.MAP_H + self.GAP + 6)))
        previewScale = max(1, self.MAP_W * scale // self.PREVIEW_W)
        cell = 9 * scale
        totalW = self.MAP_W * scale
        totalH = self.MAP_H * scale + self.GAP * scale + 8 * previewScale
        x0, y0 = (self.width() - totalW) // 2, max(0, (self.height() - totalH) // 2)
        return scale, cell, x0, y0, previewScale

    def paintEvent(self, _event):
        scale, cell, x0, y0, previewScale = self.geometryInfo()
        data = self.editor.data
        painter = QPainter(self)
        painter.fillRect(x0, y0, self.MAP_W * scale, self.MAP_H * scale, PAPER)
        for code in range(CHAR_COUNT):
            cx = x0 + scale + (code % MAP_COLUMNS) * cell
            cy = y0 + scale + (code // MAP_COLUMNS) * cell
            for row in range(8):
                byte = data[code * 8 + row]
                if not byte:
                    continue
                for bit in range(8):
                    if byte & (0x80 >> bit):
                        painter.fillRect(cx + bit * scale, cy + row * scale, scale, scale, INK)
        # recuadro del caracter seleccionado
        current = self.editor.current
        pen = QPen(SELECTION)
        pen.setWidth(max(2, scale // 2))
        painter.setPen(pen)
        sx = x0 + (current % MAP_COLUMNS) * cell + scale // 2
        sy = y0 + (current // MAP_COLUMNS) * cell + scale // 2
        painter.drawRect(sx, sy, cell, cell)
        # texto de prueba centrado bajo el mapa
        image = toQImage(renderText(data, PREVIEW_TEXT, scale=1))
        w, h = image.width() * previewScale, image.height() * previewScale
        painter.drawImage(QRect(x0 + (self.MAP_W * scale - w) // 2, y0 + (self.MAP_H + self.GAP) * scale, w, h), image)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        scale, cell, x0, y0, _previewScale = self.geometryInfo()
        x, y = int(event.position().x()) - x0 - scale, int(event.position().y()) - y0 - scale
        if 0 <= x < MAP_COLUMNS * cell and 0 <= y < MAP_ROWS * cell:
            code = (y // cell) * MAP_COLUMNS + x // cell
            if code < CHAR_COUNT:
                self.editor.selectChar(code)


class CharGridView(QWidget):
    """Rejilla 8x8 del caracter actual; clic o arrastrar para pintar."""

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(8 * 20, 8 * 20)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def sizeHint(self):
        return QSize(8 * 40, 8 * 40)

    def geometryInfo(self):
        pixel = max(4, min(self.width(), self.height()) // 8)
        x0, y0 = (self.width() - pixel * 8) // 2, (self.height() - pixel * 8) // 2
        return pixel, x0, y0

    def paintEvent(self, _event):
        pixel, x0, y0 = self.geometryInfo()
        rows = self.editor.charRows()
        painter = QPainter(self)
        painter.setPen(QPen(GRID_LINE, 1))
        for row, byte in enumerate(rows):
            for bit in range(8):
                rect = QRect(x0 + bit * pixel, y0 + row * pixel, pixel, pixel)
                painter.fillRect(rect, INK if byte & (0x80 >> bit) else PAPER)
                painter.drawRect(rect.adjusted(0, 0, -1, -1))

    def cellAt(self, event):
        pixel, x0, y0 = self.geometryInfo()
        x, y = int(event.position().x()) - x0, int(event.position().y()) - y0
        if x < 0 or y < 0:
            return None
        bit, row = x // pixel, y // pixel
        return (bit, row) if bit < 8 and row < 8 else None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.editor.paintValue = None
            self.editor.setPixel(self.cellAt(event))

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.editor.setPixel(self.cellAt(event))

    def mouseReleaseEvent(self, _event):
        self.editor.paintValue = None


class FontCharEditor(QtUi.EditorPage):
    """Editor de los caracteres de una fuente .fnt dentro del area de contenido del launcher."""

    def __init__(self, app, fontName, onClose):
        self.t = texts(app)
        super().__init__(app, "")
        self.fontName = fontName
        self.onClose = onClose
        with open(fontPath(fontName), "rb") as f:
            self.data = bytearray(f.read(FONT_SIZE).ljust(FONT_SIZE, b"\0"))
        self.current = ord("A") - FIRST_CHAR
        self.dirty = False
        self.paintValue = None
        self.clipboard = None
        self.build()
        self.selectChar(self.current)

    # ------------------------------------------------------------------ interfaz
    def build(self):
        t = self.t
        self.body.addWidget(QtUi.label(t["help"], "muted", wrap=True))

        columns = QHBoxLayout()
        columns.setSpacing(20)
        self.body.addLayout(columns, 1)

        # --- mapa de la fuente (todos los caracteres) con la vista previa del texto debajo
        self.mapView = FontMapView(self)
        columns.addWidget(self.mapView, 3)

        # --- editor del caracter
        right = QVBoxLayout()
        right.setSpacing(8)
        self.charLabel = QtUi.label("", "heading")
        right.addWidget(self.charLabel)
        self.gridView = CharGridView(self)
        right.addWidget(self.gridView, 1)

        tools = QGridLayout()
        tools.setSpacing(4)
        buttons = [
            (t["clear"], lambda: self.transform(lambda rows: [0] * 8)),
            (t["invert"], lambda: self.transform(lambda rows: [b ^ 0xFF for b in rows])),
            (t["flip_h"], lambda: self.transform(lambda rows: [int(f"{b:08b}"[::-1], 2) for b in rows])),
            (t["flip_v"], lambda: self.transform(lambda rows: rows[::-1])),
            (t["copy"], self.copyChar),
            ("←", lambda: self.transform(lambda rows: [(b << 1) & 0xFF for b in rows])),
            ("→", lambda: self.transform(lambda rows: [b >> 1 for b in rows])),
            ("↑", lambda: self.transform(lambda rows: rows[1:] + [0])),
            ("↓", lambda: self.transform(lambda rows: [0] + rows[:-1])),
            (t["paste"], self.pasteChar),
        ]
        for index, (text, command) in enumerate(buttons):
            tools.addWidget(QtUi.button(text, None, command), index // 5, index % 5)
        right.addLayout(tools)
        columns.addLayout(right, 2)

        # --- pie (de derecha a izquierda)
        self.addFooterButton(t["save_build"], "primary", self.saveAndBuild)
        self.addFooterButton(t["save"], "primary", self.saveAndStay)
        self.addFooterButton(t["close"], "danger", self.closeEditor)

    # ------------------------------------------------------------------ dibujo
    def charRows(self, code=None):
        code = self.current if code is None else code
        return list(self.data[code * 8:code * 8 + 8])

    def refreshCurrent(self):
        self.gridView.update()
        self.mapView.update()
        self.titleLabel.setText(f"{self.t['title']}: {self.fontName}{' *' if self.dirty else ''}")

    # ------------------------------------------------------------------ edicion
    def selectChar(self, code):
        self.current = code
        ch = chr(code + FIRST_CHAR)
        self.charLabel.setText(self.t["char"].format(code=code + FIRST_CHAR, chr=ch if code else " "))
        self.refreshCurrent()

    def setRows(self, rows):
        rows = [b & 0xFF for b in rows]
        if rows != self.charRows():
            self.data[self.current * 8:self.current * 8 + 8] = bytes(rows)
            if not self.dirty:
                self.dirty = True
                self.setStatus("")
        self.refreshCurrent()

    def transform(self, function):
        self.setRows(function(self.charRows()))

    def copyChar(self):
        self.clipboard = self.charRows()

    def pasteChar(self):
        if self.clipboard:
            self.setRows(self.clipboard)

    def setPixel(self, cell):
        if cell is None:
            return
        bit, row = cell
        rows = self.charRows()
        mask = 0x80 >> bit
        if self.paintValue is None:
            # el primer clic decide si se pinta o se borra durante todo el arrastre
            self.paintValue = 0 if rows[row] & mask else 1
        rows[row] = rows[row] | mask if self.paintValue else rows[row] & ~mask
        self.setRows(rows)

    # ------------------------------------------------------------------ acciones
    def save(self):
        """Guarda la fuente. Devuelve True si se ha guardado (lo usa app.save_and_build)."""
        path = fontPath(self.fontName)
        try:
            with open(path, "wb") as f:
                f.write(self.data)
        except OSError as e:
            QtUi.error(self.app, self.t["title"], self.t["save_error"].format(error=e))
            return False
        self.dirty = False
        self.refreshCurrent()
        self.app.log_write(self.t["saved"].format(path=path) + "\n")
        return True

    def saveAndStay(self):
        if self.save():
            self.setStatus(self.t["saved"].format(path=os.path.basename(fontPath(self.fontName))), "ok")

    def saveAndBuild(self):
        self.app.save_and_build(self.save)

    def canLeave(self):
        if not self.dirty:
            return True
        answer = QtUi.askYesNoCancel(self.app, self.t["title"], self.t["unsaved"])
        if answer is None:
            return False
        if answer:
            return self.save()
        self.dirty = False      # descartados: que no se vuelva a preguntar al cambiar de pagina
        return True

    def closeEditor(self):
        if self.canLeave():
            self.onClose(self.fontName)
