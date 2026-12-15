# -*- coding: utf-8 -*-
"""Selector de caracteres del ZX Spectrum para los atributos del juego (codigo de un caracter).

ZXCharButton es el control que va en la fila del atributo: muestra el caracter con su codigo; al pulsarlo
abre un desplegable con los caracteres 32-127 de la fuente del juego (fontCustom) y los graficos de
bloque 128-143 de la ROM. Con la fuente de la ROM ("default") los caracteres se dibujan con una letra del
sistema (no hay mapa de bits).
"""
import os

from PySide6.QtCore import QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QAbstractButton, QButtonGroup, QFrame, QGridLayout, QLabel, QPushButton, QVBoxLayout

FIRST_CHAR = 32
LAST_CHAR = 143          # 128-143: graficos de bloque
COLUMNS = 16
INK = QColor("#ffffff")
PAPER = QColor("#000000")

# caracteres del Spectrum que no coinciden con ASCII
ROM_SPECIAL = {94: "↑", 96: "£", 127: "©"}

TEXTS = {
    "es": {"value": "Carácter {code}", "space": "espacio"},
    "en": {"value": "Character {code}", "space": "space"},
}


def loadFont(name):
    """Bytes de la fuente (768: caracteres 32-127) o None con la de la ROM o si no se puede leer."""
    from builder.FontEditor import FONT_SIZE, fontPath
    name = str(name or "default")
    if name == "default" or not os.path.isfile(fontPath(name)):
        return None
    try:
        with open(fontPath(name), "rb") as f:
            data = f.read()
    except OSError:
        return None
    return data if len(data) >= FONT_SIZE else None


def charRows(code, fontData):
    """Las 8 filas (bytes) del caracter, o None si se dibuja con la letra del sistema (fuente de la ROM)."""
    if code >= 128:
        # bloque: bit 0 arriba derecha, bit 1 arriba izquierda, bit 2 abajo derecha, bit 3 abajo izquierda
        bits = code - 128
        top = (0xF0 if bits & 2 else 0) | (0x0F if bits & 1 else 0)
        bottom = (0xF0 if bits & 8 else 0) | (0x0F if bits & 4 else 0)
        return [top] * 4 + [bottom] * 4
    if fontData is None:
        return None
    offset = (code - FIRST_CHAR) * 8
    return list(fontData[offset:offset + 8])


def paintChar(painter, rect, code, fontData, ink=INK, paper=PAPER):
    painter.fillRect(rect, paper)
    rows = charRows(code, fontData)
    if rows is None:
        font = QFont("monospace")
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setBold(True)
        font.setPixelSize(max(8, int(rect.height() * 0.8)))
        painter.setFont(font)
        painter.setPen(ink)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, ROM_SPECIAL.get(code, chr(code)))
        return
    # pixeles nitidos: cada pixel del caracter es un rectangulo
    pixel = min(rect.width(), rect.height()) / 8
    left = rect.left() + (rect.width() - pixel * 8) / 2
    top = rect.top() + (rect.height() - pixel * 8) / 2
    for y, byte in enumerate(rows):
        for x in range(8):
            if byte & (0x80 >> x):
                painter.fillRect(QRect(int(left + x * pixel), int(top + y * pixel),
                                       int(left + (x + 1) * pixel) - int(left + x * pixel),
                                       int(top + (y + 1) * pixel) - int(top + y * pixel)), ink)


def describe(code, lang):
    text = TEXTS[lang]["value"].format(code=code)
    if code == 32:
        return f"{text} ({TEXTS[lang]['space']})"
    return text


class CharCell(QAbstractButton):
    """Casilla de un caracter (marcada con doble marco cuando esta elegida)."""

    def __init__(self, code, fontData, tooltip, parent=None):
        super().__init__(parent)
        self.code = code
        self.fontData = fontData
        self.setCheckable(True)
        self.setToolTip(tooltip)
        self.setFixedSize(26, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _event):
        painter = QPainter(self)
        if not self.isEnabled():
            painter.setOpacity(0.25)    # caracter que no se puede elegir
        rect = self.rect().adjusted(1, 1, -1, -1)
        paintChar(painter, rect.adjusted(2, 2, -2, -2), self.code, self.fontData)
        painter.setPen(QPen(QColor("#808080"), 1))
        painter.drawRect(rect.adjusted(0, 0, -1, -1))
        if self.isChecked() or self.underMouse():
            painter.setPen(QPen(QColor("#00ffff"), 2))
            painter.drawRect(rect.adjusted(1, 1, -2, -2))

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)


class CharPopup(QFrame):
    """Desplegable con los caracteres de la fuente: al elegir uno se cierra."""

    changed = Signal(int)

    def __init__(self, value, fontData, lang, parent=None, allowed=None):
        super().__init__(parent, Qt.WindowType.Popup)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        grid = QGridLayout()
        grid.setSpacing(2)
        layout.addLayout(grid)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        for code in range(FIRST_CHAR, LAST_CHAR + 1):
            cell = CharCell(code, fontData, describe(code, lang))
            cell.setEnabled(allowed is None or allowed(code))
            self.group.addButton(cell, code)
            index = code - FIRST_CHAR
            grid.addWidget(cell, index // COLUMNS, index % COLUMNS)
        if self.group.button(value):
            self.group.button(value).setChecked(True)
        self.group.idClicked.connect(self.pick)
        layout.addWidget(QLabel(describe(value, lang)))

    def pick(self, code):
        self.changed.emit(code)
        self.close()


class ZXCharButton(QPushButton):
    """Boton con el caracter y su codigo; abre el desplegable con los caracteres de la fuente.
    fontName: funcion que devuelve la fuente elegida en ese momento (atributo fontCustom).
    allowed: funcion opcional codigo -> bool con los caracteres que se pueden elegir (el resto salen atenuados)."""

    valueChanged = Signal(int)

    def __init__(self, value, fontName, lang="es", parent=None, allowed=None):
        super().__init__(parent)
        self.fontName = fontName
        self.allowed = allowed
        self.lang = lang
        self.value = FIRST_CHAR
        self.setIconSize(QSize(18, 18))
        self.setMinimumWidth(90)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(self.openPopup)
        self.setValue(value)

    def setValue(self, value):
        try:
            code = int(str(value).strip())
        except ValueError:
            code = FIRST_CHAR
        self.value = code if FIRST_CHAR <= code <= 255 else FIRST_CHAR
        self.setText(str(self.value))
        self.setToolTip(describe(self.value, self.lang))
        self.paintIcon()

    def paintIcon(self):
        size = self.iconSize()
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        rect = QRect(0, 0, size.width() - 1, size.height() - 1)
        if self.value <= LAST_CHAR:
            paintChar(painter, rect.adjusted(1, 1, 0, 0), self.value, loadFont(self.fontName()))
        else:
            painter.fillRect(rect, PAPER)
        painter.setPen(QPen(QColor("#808080"), 1))
        painter.drawRect(rect)
        painter.end()
        self.setIcon(QIcon(pixmap))

    def openPopup(self):
        popup = CharPopup(self.value, loadFont(self.fontName()), self.lang, self, self.allowed)
        popup.changed.connect(self.onPicked)
        popup.adjustSize()
        # bajo el boton, alineado a su derecha y sin salirse de la pantalla
        pos = self.mapToGlobal(QPoint(self.width() - popup.width(), self.height()))
        screen = self.screen().availableGeometry()
        pos.setX(max(screen.left(), min(pos.x(), screen.right() - popup.width())))
        if pos.y() + popup.height() > screen.bottom():
            pos.setY(self.mapToGlobal(QPoint(0, 0)).y() - popup.height())
        popup.move(pos)
        popup.show()

    def onPicked(self, value):
        self.setValue(value)
        self.valueChanged.emit(self.value)
