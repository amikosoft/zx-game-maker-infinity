"""Editor de los PNG del proyecto (los de Next): tiles, sprites y pantallas.

Lienzo con zoom y rejilla, lapiz, goma, cuentagotas, relleno, rectangulo, seleccion con copiar y pegar,
deshacer / rehacer. Se pinta con colores de 9 bits de Next (3 bits por canal, RGB333), asi todo lo que
se pinta se convierte sin perdidas. Debajo de la paleta se avisa de los limites de cada tipo de imagen.

Tambien edita los .zxp de ZX-Paintbrush (modo Spectrum): cada pixel es tinta o papel y cada caracter de 8x8
tiene su atributo (tinta, papel, brillo y flash). Al guardar solo se cambian los bits y los atributos de las
lineas del fichero: el compilador lo lee por numero de linea.
"""
import re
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
        "gradient": "Degradado", "gradient2": "2º color del degradado:", "gradient_set": "Usar el actual",
        "gradient_swap": "⇄", "gradient_swap_tip": "Intercambia el color actual y el 2º color",
        "gradient_help": "Degradado: arrastra en la dirección que quieras, del color actual al 2º color. Solo cambia "
                         "lo ya dibujado de la selección (o, sin selección, del tile o sprite donde empiezas).",
        "gradient_no_color": "El degradado necesita dos colores (no transparentes).",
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
        "view": "Ver:", "view_all": "Tileset completo", "view_type": "{name} · {n} tiles", "view_type_one": "{name} · 1 tile",
        "view_tip": "Edita los tiles de un tipo de 2 en 2 (los 2 primeros arriba y los 2 siguientes abajo). "
                    "En el fichero siguen seguidos.",
        "attr": "Color", "ink": "Tinta", "paper": "Papel", "bright": "Brillo", "flash": "Flash",
        "attr_paint": "El lápiz y la goma también pintan el color",
        "attr_help": "La herramienta Color pinta el color en cada carácter de 8×8. El cuentagotas coge el de un carácter.",
        "zx_info": "{w}×{h} píxeles. Cada carácter de 8×8 tiene 2 colores: tinta y papel.",
        "zx_mono": "{w}×{h} píxeles. Solo tinta: el color lo pone el juego.",
    },
    "English": {
        "title": "PNG EDITOR · {file}",
        "pencil": "Pencil", "eraser": "Eraser", "picker": "Picker", "fill": "Fill", "rect": "Rectangle",
        "gradient": "Gradient", "gradient2": "Gradient 2nd colour:", "gradient_set": "Use current",
        "gradient_swap": "⇄", "gradient_swap_tip": "Swaps the current colour and the 2nd colour",
        "gradient_help": "Gradient: drag in the direction you want, from the current colour to the 2nd colour. It only "
                         "changes what is already drawn in the selection (or, without one, in the tile or sprite where you start).",
        "gradient_no_color": "The gradient needs two colours (not transparent).",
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
        "view": "View:", "view_all": "Whole tileset", "view_type": "{name} · {n} tiles", "view_type_one": "{name} · 1 tile",
        "view_tip": "Edit the tiles of a type 2 by 2 (the first 2 on top and the next 2 below). "
                    "In the file they stay one after another.",
        "attr": "Colour", "ink": "Ink", "paper": "Paper", "bright": "Bright", "flash": "Flash",
        "attr_paint": "Pencil and eraser also paint the colour",
        "attr_help": "The Colour tool paints the colour on each 8×8 character. The picker takes a character's colour.",
        "zx_info": "{w}×{h} pixels. Each 8×8 character has 2 colours: ink and paper.",
        "zx_mono": "{w}×{h} pixels. Ink only: the game sets the colour.",
    },
}

TOOLS = ("pencil", "eraser", "picker", "fill", "rect", "select", "text")
ZOOMS = (1, 2, 3, 4, 6, 8, 12, 16, 24)
UNDO_LIMIT = 100
ALPHA_LIMIT = 128            # como NextGraphics: alfa menor = transparente
VIEW_COLUMNS = 2             # vista de un tipo de tile: de 2 en 2 (1 2 / 3 4)
# los otros tiles cuyos colores comparten la paleta de Layer 2
TILE_PARTNERS = {"tiles.png": "darktiles.png", "darktiles.png": "tiles.png"}
# los de 8x8 (balas, espada) van detras de cada hoja de sprites y comparten sus 15 colores
SPRITE_EXTRAS = ("bullet.png", "bulletOverhead.png", "enemyBullet.png", "sword.png", "crosshair.png")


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


ZXP_BITS = re.compile(r"^[01]+$")
ZXP_ATTRS = re.compile(r"^[0-9A-Fa-f]{2}( [0-9A-Fa-f]{2})*\s*$")
INK = QColor(255, 255, 255)          # .zxp: los pixels de tinta (los de papel quedan transparentes)


def zxColor(attr, ink):
    from builder.ZXColorPicker import ZX_RGB
    return QColor(ZX_RGB[(attr >> 6) & 1][attr & 7 if ink else (attr >> 3) & 7])


def loadZxp(path):
    """(lineas con su fin de linea, indices de las de bits, de las de atributos, bits, atributos).
    bits: QImage con la tinta opaca y el papel transparente. atributos: QImage de una celda por caracter
    (el atributo en el byte bajo del pixel)."""
    with open(path, "r", encoding="latin-1", newline="") as f:
        lines = f.read().splitlines(keepends=True)
    bitRows = []
    for i, line in enumerate(lines):
        text = line.rstrip("\r\n")
        if ZXP_BITS.match(text) and (not bitRows or bitRows[-1] == i - 1):
            bitRows.append(i)
        elif bitRows and text.strip():
            break
    if not bitRows:
        raise ValueError(path)
    attrRows = [i for i in range(bitRows[-1] + 1, len(lines)) if ZXP_ATTRS.match(lines[i].rstrip("\r\n"))]
    width, height = len(lines[bitRows[0]].rstrip("\r\n")), len(bitRows)
    bits = QImage(width, height, QImage.Format.Format_ARGB32)
    bits.fill(QColor(0, 0, 0, 0))
    ink = INK.rgba()
    for y, i in enumerate(bitRows):
        for x, bit in enumerate(lines[i].rstrip("\r\n")[:width]):
            if bit == "1":
                bits.setPixel(x, y, ink)
    attrs = QImage((width + 7) // 8, (height + 7) // 8, QImage.Format.Format_ARGB32)
    attrs.fill(QColor(0, 0, 0x07))
    for cy, i in enumerate(attrRows[:attrs.height()]):
        for cx, value in enumerate(lines[i].split()[:attrs.width()]):
            attrs.setPixel(cx, cy, 0xFF000000 | int(value, 16))
    return lines, bitRows, attrRows, bits, attrs


def writeZxp(path, zxp, bits, attrs):
    """Reescribe solo las lineas de bits y de atributos del .zxp (con su fin de linea y su numero de
    valores): el resto del fichero queda igual. zxp: lo que devuelve loadZxp. Devuelve las lineas nuevas."""
    lines, bitRows, attrRows = list(zxp[0]), zxp[1], zxp[2]

    def keepEnd(i, text):
        line = lines[i]
        return text + line[len(line.rstrip()):]

    for y, i in enumerate(bitRows):
        lines[i] = keepEnd(i, "".join("1" if (bits.pixel(x, y) >> 24) >= ALPHA_LIMIT else "0"
                                      for x in range(bits.width())))
    for cy, i in enumerate(attrRows[:attrs.height()]):
        old = lines[i].split()
        values = [f"{attrs.pixel(cx, cy) & 0xFF:02X}" if cx < attrs.width() else value
                  for cx, value in enumerate(old)]
        lines[i] = keepEnd(i, " ".join(values))
    with open(path, "w", encoding="latin-1", newline="") as f:
        f.write("".join(lines))
    return lines


def renderZx(bits, attrs):
    """Los bits con los colores de los atributos (papel de fondo y tinta encima)."""
    out = QImage(bits.size(), QImage.Format.Format_ARGB32)
    ink = bits.copy()
    pOut, pInk = QPainter(out), QPainter(ink)
    pInk.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    for cy in range(attrs.height()):
        for cx in range(attrs.width()):
            attr = attrs.pixel(cx, cy) & 0xFF
            rect = QRect(cx * 8, cy * 8, 8, 8)
            pOut.fillRect(rect, zxColor(attr, False))
            pInk.fillRect(rect, zxColor(attr, True))
    pInk.end()
    pOut.drawImage(0, 0, ink)
    pOut.end()
    return out


class ZxColorRow(QWidget):
    """Los 8 colores del Spectrum (con el brillo elegido); marca el elegido."""
    CELL = 26

    def __init__(self, editor, paper):
        super().__init__()
        self.editor, self.paper = editor, paper
        self.setFixedSize(8 * self.CELL, self.CELL)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _event):
        attr = self.editor.attr
        current = (attr >> 3) & 7 if self.paper else attr & 7
        c = self.CELL
        p = QPainter(self)
        for i in range(8):
            p.fillRect(i * c, 0, c, c, zxColor((attr & 0x40) | i, True))
        p.setPen(QPen(QColor(255, 255, 255), 2))
        p.drawRect(current * c + 1, 1, c - 2, c - 2)
        p.setPen(QPen(QColor(0, 0, 0), 1))
        p.drawRect(current * c + 3, 3, c - 7, c - 7)
        p.end()

    def mousePressEvent(self, event):
        i = int(event.position().x()) // self.CELL
        if 0 <= i < 8:
            attr = self.editor.attr
            self.editor.setAttr((attr & 0xC7) | (i << 3) if self.paper else (attr & 0xF8) | i)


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
        p.drawImage(QRect(0, 0, w * z, h * z), ed.shownImage())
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
        if ed.gradLine is not None:             # degradado: flecha del color actual al 2º
            a, b = ed.gradLine
            pa = QPoint(int((a.x() + 0.5) * z), int((a.y() + 0.5) * z))
            pb = QPoint(int((b.x() + 0.5) * z), int((b.y() + 0.5) * z))
            p.setPen(QPen(QColor(0, 0, 0), 3))
            p.drawLine(pa, pb)
            p.setPen(QPen(QColor(255, 255, 255), 1, Qt.PenStyle.DashLine))
            p.drawLine(pa, pb)
            for point, color in ((pa, ed.color), (pb, ed.color2)):
                p.setPen(QPen(QColor(0, 0, 0), 1))
                p.setBrush(ed.qcolor(color or (0, 0, 0)))
                p.drawEllipse(point, 5, 5)
            p.setBrush(Qt.BrushStyle.NoBrush)
        stamp = ed.clipboardShown if ed.pasting else ed.currentTextImage() if ed.tool == "text" else None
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
        # .zxp: modo Spectrum (bits de tinta y atributos por caracter)
        self.zx = path.lower().endswith(".zxp")
        self.zxp = None
        self.fullAttrs = self.attrs = None
        if self.zx:
            try:
                self.zxp = loadZxp(path)
                loaded = self.zxp[3]
                self.fullAttrs = self.attrs = self.zxp[4]
            except (OSError, ValueError, IndexError):
                loaded = QImage()
        else:
            loaded = QImage(path)
        # en los sprites del .zxp solo hay tinta (el juego les pone el color): sin atributos que pintar
        self.attrMode = self.zx and kind not in ("sprites", "extra")
        self.attr = 0x07
        if loaded.isNull():
            self.body.addWidget(QtUi.label(self.t["load_error"].format(path=path), "error", wrap=True))
            self.body.addStretch(1)
            self.addFooterButton(self.t["close"], "danger", onClose)
            self.image = None
            return
        # la goma deja transparente si el PNG tiene transparencia (sprites, balas); si no, negro
        self.hasAlpha = loaded.hasAlphaChannel() or kind in ("sprites", "extra") or self.zx
        self.image = loaded.convertToFormat(QImage.Format.Format_ARGB32)
        # self.full: el PNG entero. Con la vista de un tipo de tile, self.image es solo ese tipo (sus tiles
        # de 2 en 2) y self.viewTiles sus numeros; sin ella, self.image es self.full
        self.full = self.image
        self.viewTiles = None
        self.cellSize = 16 if kind == "sprites" else 8
        self.color = (7, 7, 7)       # None = transparente
        self.color2 = (0, 0, 7)      # 2º color del degradado
        self.gradLine = None         # degradado en curso: (inicio, fin) en pixeles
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
        self.clipboardShown = None   # lo que se ve al pegar (en .zxp, con sus colores)
        self.clipboardAttrs = None   # .zxp: (atributos de los caracteres copiados, x % 8, y % 8 del origen)
        self.pasting = False
        self.pastePos = None
        self.fontCache = {}
        self.partnerColors = ([], set()) if self.zx else self.loadPartnerColors()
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
        # tiles: ver los de un tipo (llave, puerta...) de 2 en 2
        groups = self.tileGroups() if self.kind == "tiles" else []
        if groups:
            self.headerLayout.addWidget(QtUi.label(t["view"], "muted"))
            self.viewCombo = QComboBox()
            self.viewCombo.setToolTip(t["view_tip"])
            self.viewCombo.addItem(t["view_all"], None)
            for name, tiles in groups:
                self.viewCombo.addItem(t["view_type" if len(tiles) > 1 else "view_type_one"].format(
                    name=name, n=len(tiles)), tiles)
            self.viewCombo.currentIndexChanged.connect(lambda _i: self.setView(self.viewCombo.currentData()))
            self.headerLayout.addWidget(self.viewCombo)

        columns = QHBoxLayout()
        columns.setSpacing(12)
        self.body.addLayout(columns, 1)

        # --- herramientas
        toolsBox = QVBoxLayout()
        toolsBox.setSpacing(4)
        self.toolButtons = {}
        for tool in TOOLS + (("attr",) if self.attrMode else ()) + (() if self.zx else ("gradient",)):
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
        if self.zx:
            self.buildZxPanel(side)
        else:
            self.buildColorPanel(side)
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

    def buildZxPanel(self, side):
        """.zxp: tinta, papel, brillo y flash del caracter (en los sprites no hay color que elegir)."""
        t = self.t
        if not self.attrMode:
            return
        side.addWidget(QtUi.label(t["color"], "heading"))
        self.swatch = QLabel()
        self.swatch.setFixedHeight(32)
        self.swatch.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side.addWidget(self.swatch)
        self.inkRow, self.paperRow = ZxColorRow(self, False), ZxColorRow(self, True)
        for key, row in (("ink", self.inkRow), ("paper", self.paperRow)):
            side.addWidget(QtUi.label(t[key], "muted"))
            side.addWidget(row)
        checks = QHBoxLayout()
        self.brightCheck, self.flashCheck = QCheckBox(t["bright"]), QCheckBox(t["flash"])
        for check, bit in ((self.brightCheck, 0x40), (self.flashCheck, 0x80)):
            check.toggled.connect(lambda on, b=bit: self.setAttr((self.attr | b) if on else (self.attr & ~b)))
            checks.addWidget(check)
        checks.addStretch(1)
        side.addLayout(checks)
        self.attrPaintCheck = QCheckBox(t["attr_paint"])
        self.attrPaintCheck.setChecked(True)
        side.addWidget(self.attrPaintCheck)
        side.addWidget(QtUi.label(t["attr_help"], "muted", wrap=True))
        side.addSpacing(8)
        self.setAttr(self.attr)

    def setAttr(self, attr):
        self.attr = attr & 0xFF
        if not hasattr(self, "swatch"):
            return
        for check, bit in ((self.brightCheck, 0x40), (self.flashCheck, 0x80)):
            check.blockSignals(True)
            check.setChecked(bool(self.attr & bit))
            check.blockSignals(False)
        ink, paper = zxColor(self.attr, True), zxColor(self.attr, False)
        self.swatch.setText(self.t["ink"])
        self.swatch.setStyleSheet(f"background: {paper.name()}; color: {ink.name()}; font-weight: bold; "
                                  "border: 1px solid gray;")
        self.inkRow.update()
        self.paperRow.update()

    def buildColorPanel(self, side):
        t = self.t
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
        side.addWidget(QtUi.label(t["gradient2"], "muted"))
        gradRow = QHBoxLayout()
        self.swatch2 = QLabel()
        self.swatch2.setFixedSize(48, 24)
        gradRow.addWidget(self.swatch2)
        gradRow.addWidget(QtUi.button(t["gradient_set"], None, lambda: self.setColor2(self.color)))
        swap = QtUi.button(t["gradient_swap"], None, self.swapColors)
        swap.setToolTip(t["gradient_swap_tip"])
        gradRow.addWidget(swap)
        gradRow.addStretch(1)
        side.addLayout(gradRow)
        self.setColor2(self.color2)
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

    # ------------------------------------------------------------------ estado
    def setColor2(self, color):
        if color is None:
            return
        self.color2 = color
        r, g, b = (level8(c) for c in color)
        self.swatch2.setStyleSheet(f"background: rgb({r},{g},{b}); border: 1px solid gray;")

    def swapColors(self):
        if self.color is not None:
            first, second = self.color, self.color2
            self.setColor2(first)
            self.setColor(second)

    def setTool(self, tool):
        self.tool = tool
        for name, btn in self.toolButtons.items():
            btn.setChecked(name == tool)
        if tool not in ("select", "gradient"):         # el degradado se aplica dentro de la seleccion
            self.selection = None
        if tool == "gradient":
            self.setStatus(self.t["gradient_help"])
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
        if self.zx:                  # .zxp: el lapiz siempre pone tinta (el color va en los atributos)
            self.canvas.update()
            return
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

    def shownImage(self):
        """Lo que se ve: la imagen o, en .zxp, sus bits con los colores de los atributos."""
        return renderZx(self.image, self.attrs) if self.zx else self.image

    def cellAttr(self, pixel, attr=None):
        """Atributo del caracter del pixel (o lo cambia)."""
        cx, cy = pixel.x() // 8, pixel.y() // 8
        if not (0 <= cx < self.attrs.width() and 0 <= cy < self.attrs.height()):
            return None
        if attr is not None:
            self.attrs.setPixel(cx, cy, 0xFF000000 | attr)
        return self.attrs.pixel(cx, cy) & 0xFF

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
        self.syncView()
        self.undoStack.append((self.full.copy(), self.fullAttrs.copy() if self.zx else None))
        if len(self.undoStack) > UNDO_LIMIT:
            self.undoStack.pop(0)
        self.redoStack.clear()
        self.dirty = True
        self.updateButtons()

    def undo(self):
        if self.undoStack:
            self.syncView()
            self.redoStack.append((self.full, self.fullAttrs))
            self.restore(self.undoStack.pop())

    def redo(self):
        if self.redoStack:
            self.syncView()
            self.undoStack.append((self.full, self.fullAttrs))
            self.restore(self.redoStack.pop())

    def restore(self, state):
        self.full, self.fullAttrs = state
        if self.viewTiles:
            self.image, self.attrs = self.composeView()
        else:
            self.image, self.attrs = self.full, self.fullAttrs
        self.changed()

    def changed(self):
        """Tras cada cambio terminado: lienzo, vista previa, colores y limites."""
        self.syncView()
        self.dirty = True
        self.updateButtons()
        self.canvas.update()
        self.refreshColors()

    # ------------------------------------------------------------------ dibujo
    def plot(self, pixel, color):
        if self.inside(pixel):
            self.image.setPixelColor(pixel, self.qcolor(color))
            if self.attrMode and self.attrPaintCheck.isChecked():
                self.cellAttr(pixel, self.attr)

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
                self.pasteAttrs(pixel)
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
        if self.zx and tool == "picker":
            if self.attrMode:
                self.setAttr(self.cellAttr(pixel))
        elif tool == "attr":
            self.pushUndo()
            self.lastPixel = pixel
            self.cellAttr(pixel, self.attr)
            self.canvas.update()
        elif tool == "picker":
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
        elif tool == "gradient":
            self.gradLine = (pixel, pixel)
            self.canvas.update()

    def move(self, pixel, pressed):
        status = self.t["pos"].format(x=pixel.x(), y=pixel.y()) if self.inside(pixel) else ""
        if self.pasting or self.tool == "text":
            self.pastePos = pixel
            self.canvas.update()
            status = self.t["pasting" if self.pasting else "placing_text"]
        elif pressed and self.tool == "attr" and self.lastPixel is not None:
            if self.inside(pixel):
                self.cellAttr(pixel, self.attr)
            self.lastPixel = pixel
            self.canvas.update()
        elif pressed and self.tool in ("pencil", "eraser") and self.lastPixel is not None:
            self.line(self.lastPixel, pixel, self.color if self.tool == "pencil" else self.eraserColor())
            self.lastPixel = pixel
            self.canvas.update()
        elif pressed and self.tool == "gradient" and self.gradLine is not None:
            self.gradLine = (self.gradLine[0], pixel)
            self.canvas.update()
        elif pressed and self.dragStart is not None:
            self.dragRect = self.rectFrom(self.dragStart, pixel)
            status += " · " + self.t["selection"].format(w=self.dragRect.width(), h=self.dragRect.height())
            self.canvas.update()
        self.setStatus(status)

    def release(self, _pixel):
        if self.tool == "gradient" and self.gradLine is not None:
            line, self.gradLine = self.gradLine, None
            self.applyGradient(*line)
            self.canvas.update()
        elif self.tool in ("pencil", "eraser", "attr") and self.lastPixel is not None:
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

    def applyGradient(self, a, b):
        """Del color actual (en a) al 2º color (en b), por la proyeccion de cada pixel sobre la linea a-b.
        Solo en lo ya dibujado (lo opaco; sin transparencia, lo que no es negro) de la seleccion o, sin
        ella, de la celda (tile o sprite) donde empieza la linea. Los colores quedan en RGB333."""
        if self.color is None or self.color2 is None:
            self.setStatus(self.t["gradient_no_color"], "error")
            return
        if self.selection is not None:
            region = self.selection
        else:
            cell = self.cellSize
            region = QRect(a.x() // cell * cell, a.y() // cell * cell, cell, cell).intersected(
                QRect(0, 0, self.image.width(), self.image.height()))
        ax, ay = a.x() + 0.5, a.y() + 0.5
        dx, dy = b.x() - a.x(), b.y() - a.y()
        length2 = dx * dx + dy * dy
        drawn = []
        for y in range(region.top(), region.bottom() + 1):
            for x in range(region.left(), region.right() + 1):
                c = self.image.pixelColor(x, y)
                if c.alpha() >= ALPHA_LIMIT and (self.hasAlpha or c.rgb() & 0xFFFFFF):
                    drawn.append((x, y))
        if not drawn:
            return
        self.pushUndo()
        for x, y in drawn:
            t = 0.0 if not length2 else max(0.0, min(1.0, ((x + 0.5 - ax) * dx + (y + 0.5 - ay) * dy) / length2))
            color = tuple(round(c1 + (c2 - c1) * t) for c1, c2 in zip(self.color, self.color2))
            self.image.setPixelColor(x, y, self.qcolor(color))
        self.changed()

    # ------------------------------------------------------------------ seleccion
    def copy(self):
        if self.selection is not None:
            r = self.selection
            self.clipboard = self.image.copy(r)
            self.clipboardShown = self.shownImage().copy(r) if self.zx else self.clipboard
            if self.attrMode:
                cells = QRect(r.x() // 8, r.y() // 8, r.right() // 8 - r.x() // 8 + 1, r.bottom() // 8 - r.y() // 8 + 1)
                self.clipboardAttrs = (self.attrs.copy(cells), r.x() % 8, r.y() % 8)
            self.updateButtons()

    def pasteAttrs(self, pos):
        """.zxp: cada caracter donde se pega toma el color del caracter copiado que cae en su centro."""
        if not (self.attrMode and self.clipboardAttrs):
            return
        attrs, ox, oy = self.clipboardAttrs
        w, h = self.clipboard.width(), self.clipboard.height()
        for cy in range(max(0, pos.y()) // 8, min(self.attrs.height() - 1, (pos.y() + h - 1) // 8) + 1):
            ly = max(0, min(h - 1, cy * 8 + 4 - pos.y()))
            for cx in range(max(0, pos.x()) // 8, min(self.attrs.width() - 1, (pos.x() + w - 1) // 8) + 1):
                lx = max(0, min(w - 1, cx * 8 + 4 - pos.x()))
                self.attrs.setPixel(cx, cy, attrs.pixel((ox + lx) // 8, (oy + ly) // 8))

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
        if self.zx:
            w, h = self.full.width(), self.full.height()
            self.limitsLabel.setText(self.t["zx_info" if self.attrMode else "zx_mono"].format(w=w, h=h))
            self.preview.setPixmap(QPixmap.fromImage(self.shownImage()))
            return
        colors, transparent = imageColors(self.full)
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
        w, h = self.full.width(), self.full.height()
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

    # ------------------------------------------------------------------ vista de un tipo de tile
    def tileGroups(self):
        """[(descripcion, [tiles])] de los tipos asignados en maps.tmx (tileset "tiles"), en el orden del
        catalogo. darktiles.png tiene los tiles en las mismas posiciones: usa los mismos tipos."""
        import xml.etree.ElementTree as ET
        from builder.helper import MAPS_FILE
        from builder.TileTypes import TILE_TYPE_GROUPS
        from builder.TileTypesDialog import TileTypeModel
        try:
            root = ET.parse(MAPS_FILE).getroot()
        except (OSError, ET.ParseError):
            return []
        types = {}
        for el in root.findall("tileset"):
            if el.get("name") == "tiles":
                for tile in el.findall("tile"):
                    kind = tile.get("type") or tile.get("class")
                    if kind:
                        types[int(tile.get("id"))] = kind
        count = (self.full.width() // 8) * (self.full.height() // 8)
        spanish = self.app.current_lang == "Spanish"
        groups = []
        for _es, _en, kinds in TILE_TYPE_GROUPS:
            for code, kind, des, den in kinds:
                tiles = [tid for tid in TileTypeModel(types).tilesOf(code) if tid < count]
                if kind == "range" and tiles:         # los que son un tile o varios seguidos (llaves, puertas...)
                    groups.append((des if spanish else den, tiles))
        return groups

    def tileRect(self, tid):
        columns = self.full.width() // 8
        return QRect((tid % columns) * 8, (tid // columns) * 8, 8, 8)

    def viewRect(self, i):
        return QRect((i % VIEW_COLUMNS) * 8, (i // VIEW_COLUMNS) * 8, 8, 8)

    def composeView(self):
        """(imagen, atributos) de los tiles de la vista de 2 en 2, sacados de self.full (y self.fullAttrs)."""
        rows = (len(self.viewTiles) + VIEW_COLUMNS - 1) // VIEW_COLUMNS
        image = QImage(VIEW_COLUMNS * 8, rows * 8, QImage.Format.Format_ARGB32)
        image.fill(QColor(0, 0, 0, 0))
        attrs = None
        p = QPainter(image)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        for i, tid in enumerate(self.viewTiles):
            p.drawImage(self.viewRect(i), self.full, self.tileRect(tid))
        p.end()
        if self.zx:
            attrs = QImage(VIEW_COLUMNS, rows, QImage.Format.Format_ARGB32)
            attrs.fill(QColor(0, 0, 0x07))
            for i, tid in enumerate(self.viewTiles):
                cell = self.tileRect(tid)
                attrs.setPixel(i % VIEW_COLUMNS, i // VIEW_COLUMNS, self.fullAttrs.pixel(cell.x() // 8, cell.y() // 8))
        return image, attrs

    def syncView(self):
        """Copia los tiles de la vista (y sus atributos) a su sitio en self.full."""
        if not self.viewTiles:
            return
        p = QPainter(self.full)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        for i, tid in enumerate(self.viewTiles):
            p.drawImage(self.tileRect(tid), self.image, self.viewRect(i))
        p.end()
        if self.zx:
            for i, tid in enumerate(self.viewTiles):
                cell = self.tileRect(tid)
                self.fullAttrs.setPixel(cell.x() // 8, cell.y() // 8,
                                        self.attrs.pixel(i % VIEW_COLUMNS, i // VIEW_COLUMNS))

    def setView(self, tiles):
        self.syncView()
        self.viewTiles = tiles
        if tiles:
            self.image, self.attrs = self.composeView()
        else:
            self.image, self.attrs = self.full, self.fullAttrs
        self.selection = self.dragRect = self.dragStart = None
        self.pasting = False
        zoom = min(24 if tiles else 16, 960 // max(1, self.image.width()), 640 // max(1, self.image.height()))
        self.zoomCombo.setCurrentIndex(ZOOMS.index(max(z for z in ZOOMS if z <= max(1, zoom))))
        self.canvas.refreshSize()
        self.updateButtons()
        self.refreshColors()

    # ------------------------------------------------------------------ guardar
    def save(self):
        """Guarda el PNG. Devuelve True si se ha guardado (lo usa app.save_and_build)."""
        self.syncView()
        if self.zx:
            return self.saveZxp()
        image = self.full if self.hasAlpha else self.full.convertToFormat(QImage.Format.Format_RGB888)
        if not image.save(self.path, "PNG"):
            QtUi.error(self.app, self.t["title"].format(file=os.path.basename(self.path)),
                       self.t["save_error"].format(error=self.path))
            return False
        self.dirty = False
        self.app.log_write(self.t["saved"].format(path=self.path) + "\n")
        return True

    def saveZxp(self):
        try:
            lines = writeZxp(self.path, self.zxp, self.full, self.fullAttrs)
        except OSError as e:
            QtUi.error(self.app, self.t["title"].format(file=os.path.basename(self.path)),
                       self.t["save_error"].format(error=e))
            return False
        self.zxp = (lines,) + self.zxp[1:]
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
