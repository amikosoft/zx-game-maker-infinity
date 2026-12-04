# -*- coding: utf-8 -*-
"""Selector de colores del ZX Spectrum para los atributos del juego.

ZXColorButton es el control que va en la fila del atributo: muestra el color (y parpadea si el
atributo tiene flash) con su valor numerico; al pulsarlo abre un desplegable para elegirlo.

Modos:
    "color"  un color de 0 a 7 (tinta, papel o borde)
    "attr"   un atributo completo: tinta + papel*8 + brillo*64 + parpadeo*128
    "attr0"  igual que "attr", pero 0 significa "sin color" (desactivado / el del fondo)
    "attrNoFlash"  igual que "attr", sin parpadeo (el bit de parpadeo siempre es 0)
    "paperNoFlash" solo papel y brillo (sin parpadeo; la tinta se guarda pero no se muestra)
"""
from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout)

# Colores normales y con brillo
ZX_RGB = [
    ["#000000", "#0000D7", "#D70000", "#D700D7", "#00D700", "#00D7D7", "#D7D700", "#D7D7D7"],
    ["#000000", "#0000FF", "#FF0000", "#FF00FF", "#00FF00", "#00FFFF", "#FFFF00", "#FFFFFF"],
]

FLASH_MS = 320    # el Spectrum invierte tinta y papel cada 16 frames

TEXTS = {
    "es": {"names": ["negro", "azul", "rojo", "magenta", "verde", "cian", "amarillo", "blanco"],
           "ink": "Tinta", "paper": "Papel", "color": "Color", "bright": "Brillo", "flash": "Parpadeo",
           "value": "Valor: {value}", "none": "Sin color (0)", "noneShort": "sin color"},
    "en": {"names": ["black", "blue", "red", "magenta", "green", "cyan", "yellow", "white"],
           "ink": "Ink", "paper": "Paper", "color": "Colour", "bright": "Bright", "flash": "Flash",
           "value": "Value: {value}", "none": "No colour (0)", "noneShort": "no colour"},
}


def attrParts(value):
    """(tinta, papel, brillo, parpadeo) de un atributo."""
    return value & 7, (value >> 3) & 7, (value >> 6) & 1, (value >> 7) & 1


def makeAttr(ink, paper, bright, flash):
    return ink + paper * 8 + bright * 64 + flash * 128


def toInt(value):
    try:
        return int(str(value).strip()) & 255
    except ValueError:
        return 0


def paintAttr(painter, rect, mode, value, inverted=False):
    """Pinta el color o el atributo en rect: papel de fondo y una letra con la tinta."""
    if mode == "color":
        painter.fillRect(rect, QColor(ZX_RGB[0][value & 7]))
        return
    ink, paper, bright, flash = attrParts(value)
    if flash and inverted:
        ink, paper = paper, ink
    painter.fillRect(rect, QColor(ZX_RGB[bright][paper]))
    if mode == "attr0" and value == 0:
        # sin color: aspa sobre el fondo
        painter.setPen(QPen(QColor("#d43a3a"), 2))
        painter.drawLine(rect.topLeft(), rect.bottomRight())
        painter.drawLine(rect.bottomLeft(), rect.topRight())
        return
    font = painter.font()
    font.setBold(True)
    font.setPixelSize(max(8, int(rect.height() * 0.8)))
    painter.setFont(font)
    painter.setPen(QColor(ZX_RGB[bright][ink]))
    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "Aa")


def describe(mode, value, lang):
    texts = TEXTS[lang]
    names = texts["names"]
    if mode == "color":
        return f"{value} ({names[value & 7]})"
    if mode == "attr0" and value == 0:
        return f"0 ({texts['noneShort']})"
    ink, paper, bright, flash = attrParts(value)
    parts = [f"{texts['paper']}: {names[paper]}"]
    if mode != "paperNoFlash":
        parts.insert(0, f"{texts['ink']}: {names[ink]}")
    if bright:
        parts.append(texts["bright"])
    if flash:
        parts.append(texts["flash"])
    return f"{value} — " + ", ".join(parts)


class Swatch(QAbstractButton):
    """Cuadro de un color de la paleta (marcado con doble marco cuando esta elegido)."""

    def __init__(self, color, tooltip, parent=None):
        super().__init__(parent)
        self.color = QColor(color)
        self.setCheckable(True)
        self.setToolTip(tooltip)
        self.setFixedSize(26, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def setColor(self, color):
        self.color = QColor(color)
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        rect = self.rect().adjusted(1, 1, -1, -1)
        painter.fillRect(rect, self.color)
        painter.setPen(QPen(QColor("#808080"), 1))
        painter.drawRect(rect.adjusted(0, 0, -1, -1))
        if self.isChecked():
            # marco blanco y negro: se ve sobre cualquier color
            painter.setPen(QPen(QColor("#000000"), 2))
            painter.drawRect(rect.adjusted(1, 1, -2, -2))
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.drawRect(rect.adjusted(3, 3, -4, -4))


class Preview(QFrame):
    """Muestra grande del atributo (parpadea si tiene flash)."""

    def __init__(self, mode, parent=None):
        super().__init__(parent)
        self.mode = mode
        self.value = 0
        self.inverted = False
        self.setFixedSize(64, 36)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.blink)

    def setValue(self, value):
        self.value = value
        flashing = self.mode != "color" and attrParts(value)[3]
        if flashing and not self.timer.isActive():
            self.timer.start(FLASH_MS)
        elif not flashing:
            self.timer.stop()
            self.inverted = False
        self.update()

    def blink(self):
        self.inverted = not self.inverted
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        paintAttr(painter, self.rect().adjusted(0, 0, -1, -1), self.mode, self.value, self.inverted)
        painter.setPen(QPen(QColor("#808080"), 1))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))


class ColorPopup(QFrame):
    """Desplegable con la paleta: tinta y papel (o un solo color), brillo y parpadeo."""

    changed = Signal(int)

    def __init__(self, mode, value, lang, parent=None):
        super().__init__(parent, Qt.WindowType.Popup)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.mode = mode
        self.texts = TEXTS[lang]
        self.value = value
        self.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        grid = QGridLayout()
        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(6)
        layout.addLayout(grid)
        if mode == "color":
            rows = [("color", 0)]
        elif mode == "paperNoFlash":
            rows = [("paper", 3)]
        else:
            rows = [("ink", 0), ("paper", 3)]
        self.groups = {}
        for row, (key, _shift) in enumerate(rows):
            grid.addWidget(QLabel(self.texts[key]), row, 0)
            group = QButtonGroup(self)
            group.setExclusive(True)
            for color in range(8):
                swatch = Swatch(ZX_RGB[0][color], f"{color} ({self.texts['names'][color]})")
                group.addButton(swatch, color)
                grid.addWidget(swatch, row, color + 1)
            group.idClicked.connect(lambda color, key=key: self.pick(key, color))
            self.groups[key] = group

        self.bright = self.flash = None
        if mode != "color":
            checks = QHBoxLayout()
            self.bright = QCheckBox(self.texts["bright"])
            self.bright.toggled.connect(lambda _on: self.update_value())
            checks.addWidget(self.bright)
            if mode not in ("attrNoFlash", "paperNoFlash"):
                self.flash = QCheckBox(self.texts["flash"])
                self.flash.toggled.connect(lambda _on: self.update_value())
                checks.addWidget(self.flash)
            checks.addStretch(1)
            layout.addLayout(checks)

        bottom = QHBoxLayout()
        self.preview = Preview(mode)
        self.valueLabel = QLabel()
        bottom.addWidget(self.preview)
        bottom.addWidget(self.valueLabel)
        bottom.addStretch(1)
        if mode == "attr0":
            none = QPushButton(self.texts["none"])
            none.clicked.connect(lambda: self.setValue(0, emit=True))
            bottom.addWidget(none)
        layout.addLayout(bottom)
        self.setValue(value)

    def setValue(self, value, emit=False):
        if self.mode == "attrNoFlash":
            value &= 127
        elif self.mode == "paperNoFlash":
            value &= 127    # sin parpadeo; la tinta queda guardada aunque no se muestre
        self.value = value
        ink, paper, bright, flash = attrParts(value)
        noColor = self.mode == "attr0" and value == 0
        if self.mode == "color":
            self.check("color", value & 7)
        else:
            if self.mode != "paperNoFlash":
                self.check("ink", None if noColor else ink)
            self.check("paper", None if noColor else paper)
            for box, on in ((self.bright, bright), (self.flash, flash)):
                if box is None:
                    continue
                box.blockSignals(True)
                box.setChecked(bool(on))
                box.blockSignals(False)
            # las muestras con o sin brillo, segun el atributo
            for group in self.groups.values():
                for color in range(8):
                    group.button(color).setColor(ZX_RGB[bright][color])
        self.preview.setValue(value)
        self.valueLabel.setText(self.texts["value"].format(value=value))
        if emit:
            self.changed.emit(value)

    def check(self, key, color):
        group = self.groups[key]
        if color is None:
            group.setExclusive(False)
            for button in group.buttons():
                button.setChecked(False)
            group.setExclusive(True)
        else:
            group.button(color).setChecked(True)

    def pick(self, key, color):
        if self.mode == "color":
            self.setValue(color, emit=True)
            return
        ink, paper, bright, flash = attrParts(self.value)
        if self.mode == "attr0" and self.value == 0:
            # desde "sin color": se completa con el contrario para que se vea algo
            ink, paper = (color, 0 if color else 7) if key == "ink" else (0 if color else 7, color)
        elif key == "ink":
            ink = color
        else:
            paper = color
        self.setValue(makeAttr(ink, paper, bright, flash), emit=True)

    def update_value(self):
        ink, paper, _bright, _flash = attrParts(self.value)
        if self.mode == "attr0" and self.value == 0:
            ink = 7
        flashOn = self.flash is not None and self.flash.isChecked()
        self.setValue(makeAttr(ink, paper, int(self.bright.isChecked()), int(flashOn)), emit=True)


class ZXColorButton(QPushButton):
    """Boton con la muestra del color y su valor; abre el desplegable de la paleta."""

    valueChanged = Signal(int)

    def __init__(self, mode, value, lang="es", parent=None):
        super().__init__(parent)
        self.mode = mode
        self.lang = lang
        self.value = 0
        self.inverted = False
        self.setIconSize(QSize(30, 18))
        self.setMinimumWidth(90)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.blink)
        self.clicked.connect(self.openPopup)
        self.setValue(value)

    def setValue(self, value):
        mask = {"color": 7, "attrNoFlash": 127, "paperNoFlash": 127}.get(self.mode, 255)
        self.value = toInt(value) & mask
        flashing = self.mode != "color" and attrParts(self.value)[3]
        if flashing and not self.timer.isActive():
            self.timer.start(FLASH_MS)
        elif not flashing:
            self.timer.stop()
            self.inverted = False
        self.setText(str(self.value))
        self.setToolTip(describe(self.mode, self.value, self.lang))
        self.paintIcon()

    def blink(self):
        self.inverted = not self.inverted
        self.paintIcon()

    def paintIcon(self):
        size = self.iconSize()
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        rect = QRect(0, 0, size.width() - 1, size.height() - 1)
        paintAttr(painter, rect, self.mode, self.value, self.inverted)
        painter.setPen(QPen(QColor("#808080"), 1))
        painter.drawRect(rect)
        painter.end()
        self.setIcon(QIcon(pixmap))

    def openPopup(self):
        popup = ColorPopup(self.mode, self.value, self.lang, self)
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
