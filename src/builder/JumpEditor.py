# -*- coding: utf-8 -*-
"""Editor del array de salto: barras con lo que sube cada frame (se arrastran con el raton) y la
trayectoria completa (subida + caida por gravedad) sobre una cuadricula de tiles.

Al guardar, el proyecto pasa a jumpType = custom con el array en jumpCustomArray (ver JumpTypes.py).
"""
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLineEdit, QScrollArea, QSizePolicy, QWidget

from builder.GameAttributes import getGameAttribute, setGameAttribute
from builder.helper import MAPS_FILE
from builder.JumpTypes import (MAX_STEP, MAX_STEPS, MIN_STEP, PRESETS, UNIT_PIXELS, DEFAULT_CUSTOM, formatSteps,
                               parseSteps, presetSteps, trajectory)
from builder.QtUi import EditorPage, askYesNoCancel, button, colors, error, label, setFlag

TEXTS = {
    "es": {
        "title": "Editor de salto",
        "help": "Cada barra es un frame del salto: arrástrala para fijar cuánto sube en ese frame (0, 1 o 2). "
                "Una unidad son 4 píxeles (medio tile). Al acabar los pasos empieza la caída por gravedad "
                "({fall} por frame). Si cambias el salto de un tipo predefinido, pasa a ser personalizado (custom).",
        "type": "Tipo de salto:", "custom": "custom (personalizado)", "array": "Array:",
        "add": "+ PASO", "remove": "− PASO", "save": "GUARDAR", "close": "CERRAR",
        "save_build": "GUARDAR Y COMPILAR", "build_busy": "Ya hay un script en marcha: guardado, pero sin compilar.",
        "stats": "Sube {height} unidades ({pixels} px, {tiles} tiles) en {up} frames · salto completo: {total} frames",
        "bad": "Array no válido: valores 0, -1 o -2 separados por comas (máximo {count}; negativo = sube).",
        "saved": "Salto guardado: jumpType = {type}",
        "unsaved": "Hay cambios sin guardar. ¿Guardarlos antes de salir?",
        "current": "actual",
        "jetpack": "Con jetPackFuel el salto no usa este array (el personaje vuela con el jetpack).",
    },
    "en": {
        "title": "Jump editor",
        "help": "Each bar is a jump frame: drag it to set how much the character rises in that frame (0, 1 or 2). "
                "One unit is 4 pixels (half a tile). After the steps, gravity takes over ({fall} per frame). "
                "If you change a predefined jump type, it becomes a custom one.",
        "type": "Jump type:", "custom": "custom", "array": "Array:",
        "add": "+ STEP", "remove": "− STEP", "save": "SAVE", "close": "CLOSE",
        "save_build": "SAVE AND BUILD", "build_busy": "A script is already running: saved, but not built.",
        "stats": "Rises {height} units ({pixels} px, {tiles} tiles) in {up} frames · full jump: {total} frames",
        "bad": "Invalid array: values 0, -1 or -2 separated by commas (up to {count}; negative = up).",
        "saved": "Jump saved: jumpType = {type}",
        "unsaved": "There are unsaved changes. Save them before leaving?",
        "current": "current",
        "jetpack": "With jetPackFuel the jump doesn't use this array (the character flies with the jetpack).",
    },
}

LEFT = 40            # margen para las etiquetas
RIGHT = 16
MIN_COLUMN = 12      # ancho minimo de cada frame (para poder arrastrar las barras); por debajo, scroll
BAR_UNIT = 18        # alto de una unidad en las barras
GAP = 30             # separacion entre la trayectoria y las barras
MIN_HEIGHT = 300


class JumpChart(QWidget):
    """Trayectoria (arriba) y barras editables de cada paso (abajo). Ocupa todo el espacio disponible:
    el ancho de cada frame y la escala de la trayectoria se calculan con el tamano del widget."""

    changed = Signal(list)

    def __init__(self, gravityLow, parent=None):
        super().__init__(parent)
        self.gravityLow = gravityLow
        self.steps = []
        self.heights = [0]
        self.dragging = False
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def setSteps(self, steps):
        self.steps = list(steps)
        self.heights = trajectory(self.steps, self.gravityLow)
        self.setMinimumSize(LEFT + RIGHT + self.frames() * MIN_COLUMN, MIN_HEIGHT)
        self.update()

    # ------------------------------------------------------------------ geometria (segun el tamano)
    def frames(self):
        return max(len(self.heights), len(self.steps) + 1)

    def column(self):
        return max(MIN_COLUMN, (self.width() - LEFT - RIGHT) / self.frames())

    def x(self, frame):
        return LEFT + frame * self.column()

    def barsZero(self):
        return self.height() - 24 - MAX_STEP * BAR_UNIT

    def barsTop(self):
        return self.barsZero() + MIN_STEP * BAR_UNIT

    def ground(self):
        return self.barsTop() - GAP

    def unit(self):
        """Alto de una unidad en la trayectoria (cabe el salto entero con 2 unidades de margen)."""
        return max(1.0, (self.ground() - 10) / (max(self.heights + [4]) + 2))

    # ------------------------------------------------------------------ dibujo
    def paintEvent(self, _event):
        c = colors()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(c["field"]))
        grid = QColor(c["border"])
        ground, unit, col = self.ground(), self.unit(), self.column()
        right = self.x(self.frames())

        # cuadricula de tiles (2 unidades) en la trayectoria; etiquetas cada 2 tiles
        tile = 0
        while ground - tile * 2 * unit >= 0:
            y = ground - tile * 2 * unit
            p.setPen(QPen(grid, 1, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(LEFT, y), QPointF(right, y))
            if tile % 2 == 0:
                p.setPen(QColor(c["muted"]))
                p.drawText(QRectF(0, y - 8, 34, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                           str(tile))
            tile += 1
        p.setPen(QPen(QColor(c["text"]), 2))
        p.drawLine(QPointF(LEFT, ground), QPointF(right, ground))

        # trayectoria: subida (acento) y caida (apagada)
        rising = len(self.steps)
        for part, color in (((0, rising + 1), c["accent"]), ((rising, len(self.heights)), c["muted"])):
            path = QPainterPath()
            for i in range(*part):
                point = QPointF(self.x(i) + col / 2, ground - self.heights[i] * unit)
                path.moveTo(point) if i == part[0] else path.lineTo(point)
            p.setPen(QPen(QColor(color), 2))
            p.drawPath(path)
        p.setBrush(QColor(c["accent"]))
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(min(rising + 1, len(self.heights))):
            p.drawEllipse(QPointF(self.x(i) + col / 2, ground - self.heights[i] * unit), 3, 3)

        # barras de los pasos (negativo = sube: la barra va hacia arriba)
        zero = self.barsZero()
        for v in range(MIN_STEP, MAX_STEP + 1):
            y = zero + v * BAR_UNIT
            p.setPen(QPen(grid, 1, Qt.PenStyle.DotLine if v else Qt.PenStyle.SolidLine))
            p.drawLine(QPointF(LEFT, y), QPointF(self.x(len(self.steps)), y))
            p.setPen(QColor(c["muted"]))
            p.drawText(QRectF(0, y - 8, 34, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       str(-v) if v else "0")
        margin = min(3, col / 6)
        every = max(1, int(-(-20 // col)))       # numeros de frame sin que se pisen
        for i, step in enumerate(self.steps):
            top, bottom = sorted((zero, zero + step * BAR_UNIT))
            rect = QRectF(self.x(i) + margin, top, col - 2 * margin, max(2, bottom - top))
            p.fillRect(rect, QColor(c["accent"] if step < 0 else c["border"]))
            if (i + 1) % every == 0 or i == 0:
                p.setPen(QColor(c["text"]))
                p.drawText(QRectF(self.x(i) - 10, zero + 4, col + 20, 16), Qt.AlignmentFlag.AlignCenter, str(i + 1))
        p.end()

    # ------------------------------------------------------------------ raton
    def stepAt(self, pos):
        index = int((pos.x() - LEFT) // self.column())
        if not 0 <= index < len(self.steps) or pos.y() < self.barsTop() - 10:
            return None, None
        value = round((pos.y() - self.barsZero()) / BAR_UNIT)
        return index, max(MIN_STEP, min(MAX_STEP, value))

    def mousePressEvent(self, event):
        index, value = self.stepAt(event.position())
        if index is not None:
            self.dragging = True
            self.setStep(index, value)

    def mouseMoveEvent(self, event):
        index, value = self.stepAt(event.position())
        self.setCursor(Qt.CursorShape.SizeVerCursor if index is not None else Qt.CursorShape.ArrowCursor)
        if self.dragging and index is not None:
            self.setStep(index, value)

    def mouseReleaseEvent(self, _event):
        self.dragging = False

    def setStep(self, index, value):
        if self.steps[index] != value:
            self.steps[index] = value
            self.setSteps(self.steps)
            self.changed.emit(list(self.steps))


class JumpEditor(EditorPage):
    def __init__(self, app):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"])
        self.gravityLow = bool(getGameAttribute("gravityLow", False, MAPS_FILE))
        # tipo de salto guardado y el array personalizado (aunque el tipo sea otro, se conserva)
        self.savedType = str(getGameAttribute("jumpType", "constant", MAPS_FILE))
        if self.savedType not in PRESETS and self.savedType != "custom":
            self.savedType = "constant"
        try:
            self.savedCustom = parseSteps(getGameAttribute("jumpCustomArray", DEFAULT_CUSTOM, MAPS_FILE))
        except ValueError:
            self.savedCustom = parseSteps(DEFAULT_CUSTOM)
        self.jumpType = self.savedType
        self.customSteps = list(self.savedCustom)

        # tipo de salto: los predefinidos y el personalizado
        self.typeCombo = QComboBox()
        for name in PRESETS:
            self.typeCombo.addItem(name, name)
        self.typeCombo.addItem(self.texts["custom"], "custom")
        self.typeCombo.setCurrentIndex(self.typeCombo.findData(self.jumpType))
        self.typeCombo.currentIndexChanged.connect(lambda _i: self.selectType(self.typeCombo.currentData()))
        self.headerLayout.addWidget(label(self.texts["type"], "muted"))
        self.headerLayout.addWidget(self.typeCombo)

        self.body.addWidget(label(self.texts["help"].format(fall=1 if self.gravityLow else 2), "muted", wrap=True))
        if getGameAttribute("jetPackFuel", 0, MAPS_FILE):
            self.body.addWidget(label(self.texts["jetpack"], "warn", wrap=True))

        self.chart = JumpChart(self.gravityLow)
        self.chart.changed.connect(self.onChartChanged)
        # ocupa todo el sitio; solo hay scroll si no cabe con el ancho minimo de cada frame
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.chart)
        self.body.addWidget(scroll, 1)

        self.statsLabel = label("", "accent")
        self.body.addWidget(self.statsLabel)
        row = QHBoxLayout()
        row.addWidget(label(self.texts["array"], "muted"))
        self.arrayEdit = QLineEdit()
        self.arrayEdit.textEdited.connect(self.onTextEdited)
        row.addWidget(self.arrayEdit, 1)
        row.addWidget(button(self.texts["remove"], None, lambda: self.resizeSteps(-1)))
        row.addWidget(button(self.texts["add"], None, lambda: self.resizeSteps(1)))
        self.body.addLayout(row)

        self.addFooterButton(self.texts["close"], "danger", app.show_log)
        self.saveButton = self.addFooterButton(self.texts["save"], "primary", self.save)
        self.saveBuildButton = self.addFooterButton(self.texts["save_build"], "primary", self.saveAndBuild)
        self.selectType(self.jumpType)

    # ------------------------------------------------------------------ estado
    def selectType(self, jumpType):
        """Muestra el salto de un tipo: el predefinido o el personalizado que se esta editando."""
        self.jumpType = jumpType
        if self.typeCombo.currentData() != jumpType:
            self.typeCombo.blockSignals(True)
            self.typeCombo.setCurrentIndex(self.typeCombo.findData(jumpType))
            self.typeCombo.blockSignals(False)
        self.setSteps(self.customSteps if jumpType == "custom" else presetSteps(jumpType, self.gravityLow))

    def edited(self, steps, fromText=False):
        """Cambio hecho a mano (barras, texto o pasos): el salto pasa a ser personalizado."""
        self.customSteps = list(steps)
        if self.jumpType != "custom":
            self.jumpType = "custom"
            self.typeCombo.blockSignals(True)
            self.typeCombo.setCurrentIndex(self.typeCombo.findData("custom"))
            self.typeCombo.blockSignals(False)
        self.setSteps(steps, fromText)

    def setSteps(self, steps, fromText=False):
        self.steps = list(steps)
        self.chart.setSteps(self.steps)
        if not fromText:
            self.arrayEdit.setText(formatSteps(self.steps))
        setFlag(self.arrayEdit, "invalid", False)
        self.saveButton.setEnabled(True)
        self.saveBuildButton.setEnabled(True)
        heights = self.chart.heights
        top = max(heights)
        up = heights.index(top)
        self.statsLabel.setText(self.texts["stats"].format(
            height=top, pixels=top * UNIT_PIXELS, tiles=f"{top / 2:g}", up=up, total=len(heights) - 1))
        if self.statusLabel.text().startswith(self.texts["saved"].split("{")[0]) and self.dirty():
            self.setStatus("")

    def onChartChanged(self, steps):
        self.edited(steps)

    def onTextEdited(self, text):
        try:
            steps = parseSteps(text)
        except ValueError:
            setFlag(self.arrayEdit, "invalid", True)
            self.saveButton.setEnabled(False)
            self.saveBuildButton.setEnabled(False)
            self.setStatus(self.texts["bad"].format(min=MIN_STEP, max=MAX_STEP, count=MAX_STEPS), "error")
            return
        self.setStatus("")
        self.edited(steps, fromText=True)

    def resizeSteps(self, delta):
        if delta > 0 and len(self.steps) < MAX_STEPS:
            self.edited(self.steps + [self.steps[-1] if self.steps else -2])
        elif delta < 0 and len(self.steps) > 1:
            self.edited(self.steps[:-1])

    def dirty(self):
        return self.jumpType != self.savedType or (self.jumpType == "custom" and self.customSteps != self.savedCustom)

    # ------------------------------------------------------------------ guardar
    def save(self):
        if self.jumpType == "custom":
            try:
                steps = parseSteps(self.arrayEdit.text())
            except ValueError:
                error(self, self.texts["title"], self.texts["bad"].format(min=MIN_STEP, max=MAX_STEP, count=MAX_STEPS))
                return False
            setGameAttribute("jumpCustomArray", formatSteps(steps), MAPS_FILE)
            self.savedCustom = self.customSteps = steps
        setGameAttribute("jumpType", self.jumpType, MAPS_FILE)
        self.savedType = self.jumpType
        message = self.texts["saved"].format(type=self.jumpType)
        self.setStatus(message, "ok")
        self.app.log_write(message + (": " + formatSteps(self.customSteps) if self.jumpType == "custom" else "") + "\n")
        return True

    def saveForBuild(self):
        ok = self.save()
        if ok and self.app.script_running:
            self.setStatus(self.texts["build_busy"], "warn")
        return ok

    def saveAndBuild(self):
        self.app.save_and_build(self.saveForBuild)   # guarda y, si no hay otro script, compila

    def canLeave(self):
        if not self.dirty():
            return True
        answer = askYesNoCancel(self, self.texts["title"], self.texts["unsaved"])
        if answer is None:
            return False
        return self.save() if answer else True
