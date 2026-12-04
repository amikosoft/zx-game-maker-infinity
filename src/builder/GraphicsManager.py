# -*- coding: utf-8 -*-
"""Graficos del proyecto (assets/map/*.zxp): tiles, sprites, balas... con su previsualizacion y botones
para abrirlos con las herramientas externas marcadas como editor de graficos (ver ExternalTools.py).

La vista se refresca sola cuando el editor externo guarda el fichero.
"""
import os
import re
import shutil

from PySide6.QtCore import QFileSystemWatcher, QSize, Qt, QTimer
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem, QScrollArea, QVBoxLayout,
                               QWidget)

from builder.ExternalTools import appLogger, graphicsTools, runTool
from builder.helper import MAP_FOLDER
from builder.QtUi import EditorPage, button, confirm, error, floatingPanel, label
from builder.ZXColorPicker import ZX_RGB

# nombre -> (descripcion es, descripcion en), en el orden en que se muestran
KNOWN_GRAPHICS = {
    "tiles":          ("Tiles del mapa", "Map tiles"),
    "tiles_dark":     ("Tiles de las pantallas oscuras", "Dark screens tiles"),
    "tiles_ulaplus":  ("Tiles con paleta ULAplus: sustituyen a tiles.zxp con ulaPlusValidation (la paleta del juego sale de aquí)",
                       "Tiles with ULAplus palette: replace tiles.zxp with ulaPlusValidation (the game palette comes from here)"),
    "tiles_dark_ulaplus": ("Tiles oscuros para ULAplus: sustituyen a tiles_dark.zxp con ulaPlusValidation",
                           "Dark tiles for ULAplus: replace tiles_dark.zxp with ulaPlusValidation"),
    "sprites":        ("Sprites (protagonista, enemigos...)", "Sprites (player, enemies...)"),
    "sprites_alt":    ("Sprites alternativos (spritesAlternativeMode)", "Alternative sprites (spritesAlternativeMode)"),
    "bullet":         ("Balas del protagonista (con animación de bala o boomerang): 2 sprites de 8x8",
                       "Player bullets (with bullet animation or boomerang): 2 sprites of 8x8"),
    "bulletOverhead": ("Balas del protagonista (sin animación): derecha, izquierda, arriba y abajo",
                       "Player bullets (no animation): right, left, up and down"),
    "enemyBullet":    ("Disparo enemigo: 2 frames de 8x8 que se alternan", "Enemy shot: 2 frames of 8x8 that alternate"),
    "sword":          ("Espada (shootingMode con sword): derecha, izquierda, arriba y abajo",
                       "Sword (shootingMode with sword): right, left, up and down"),
}

TEXTS = {
    "es": {
        "title": "Gráficos",
        "help": "Gráficos del proyecto (assets/map/*.zxp). Elige uno y ábrelo con un editor de gráficos; "
                "la vista se actualiza al guardarlo.",
        "edit_with": "Editar con {tool}", "close": "CERRAR", "other": "Otros gráficos",
        "no_tools": "No hay editores de gráficos: marca alguno en Configuración → Herramientas externas.",
        "none": "No hay ficheros .zxp en assets/map.", "size": "{w}×{h} píxeles",
        "run_error": "No se pudo ejecutar «{title}»:\n{error}", "launched": "Abierto {file} con {tool}",
        "bad": "No se puede mostrar el fichero.",
        "clone": "CLONAR...", "delete": "BORRAR",
        "clone_prompt": "Nombre de la copia de {name}.zxp (sin .zxp):",
        "bad_name": "Nombre no válido: usa letras, números y _ (sin espacios ni acentos).",
        "exists": "Ya existe {name}.zxp.",
        "delete_confirm": "¿Borrar {name}.zxp? No se puede deshacer.",
        "delete_used": "{name}.zxp lo usa el motor ({desc}): sin él el juego puede no compilar. ¿Borrarlo igualmente?",
        "cloned": "Clonado {old}.zxp → {new}.zxp", "deleted": "Borrado {name}.zxp",
        "error": "No se pudo completar la operación:\n{error}",
    },
    "en": {
        "title": "Graphics",
        "help": "Project graphics (assets/map/*.zxp). Pick one and open it with a graphics editor; the preview "
                "updates when it is saved.",
        "edit_with": "Edit with {tool}", "close": "CLOSE", "other": "Other graphics",
        "no_tools": "No graphics editors: mark one in Configuration → External tools.",
        "none": "No .zxp files in assets/map.", "size": "{w}×{h} pixels",
        "run_error": "Could not run “{title}”:\n{error}", "launched": "Opened {file} with {tool}",
        "bad": "The file can't be shown.",
        "clone": "CLONE...", "delete": "DELETE",
        "clone_prompt": "Name of the copy of {name}.zxp (without .zxp):",
        "bad_name": "Invalid name: use letters, numbers and _ (no spaces or accents).",
        "exists": "{name}.zxp already exists.",
        "delete_confirm": "Delete {name}.zxp? This cannot be undone.",
        "delete_used": "{name}.zxp is used by the engine ({desc}): the game may not build without it. Delete it anyway?",
        "cloned": "Cloned {old}.zxp → {new}.zxp", "deleted": "Deleted {name}.zxp",
        "error": "The operation could not be completed:\n{error}",
    },
}

BITS_LINE = re.compile(r"^[01]+$")
ATTR_LINE = re.compile(r"^[0-9A-Fa-f]{2}( [0-9A-Fa-f]{2})*\s*$")
PREVIEW_WIDTH = 512
NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,40}$")


def renderZxp(path):
    """QImage con los pixels de un .zxp de ZX-Paintbrush y sus atributos (por celdas de 8x8)."""
    with open(path, "r", encoding="latin-1") as f:
        lines = [line.rstrip("\r\n") for line in f]
    bits = [line for line in lines if BITS_LINE.match(line)]
    attrs = [[int(v, 16) for v in line.split()] for line in lines
             if ATTR_LINE.match(line) and not BITS_LINE.match(line)]
    if not bits:
        return QImage()
    width, height = len(bits[0]), len(bits)
    palette = [[bytes(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in row] for row in ZX_RGB]
    rgb = bytearray(width * height * 3)
    for y, line in enumerate(bits):
        row = attrs[y >> 3] if (y >> 3) < len(attrs) else []
        for x, bit in enumerate(line[:width]):
            attr = row[x >> 3] if (x >> 3) < len(row) else 0x07
            bright = (attr >> 6) & 1
            color = palette[bright][attr & 7] if bit == "1" else palette[bright][(attr >> 3) & 7]
            pos = (y * width + x) * 3
            rgb[pos:pos + 3] = color
    return QImage(bytes(rgb), width, height, width * 3, QImage.Format.Format_RGB888).copy()


class GraphicsManager(EditorPage):
    def __init__(self, app):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"])
        self.folder = os.path.abspath(MAP_FOLDER)
        self.body.addWidget(label(self.texts["help"], "muted", wrap=True))

        row = QHBoxLayout()
        row.setSpacing(12)
        self.body.addLayout(row, 1)

        self.list = QListWidget()
        self.list.setIconSize(QSize(96, 48))
        self.list.setSpacing(2)
        self.list.currentItemChanged.connect(lambda *_: self.showSelected())
        row.addWidget(self.list, 1)

        panel = floatingPanel(QFrame())
        side = QVBoxLayout(panel)
        side.setContentsMargins(14, 14, 14, 14)
        side.setSpacing(8)
        self.previewScroll = QScrollArea()
        self.previewScroll.setWidgetResizable(False)
        self.previewScroll.setFrameShape(QFrame.Shape.NoFrame)
        self.previewScroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.previewScroll.setFixedWidth(PREVIEW_WIDTH + 20)
        self.preview = QLabel()
        self.previewScroll.setWidget(self.preview)
        side.addWidget(self.previewScroll, 1)
        self.nameLabel = label("", "heading")
        self.infoLabel = label("", "muted", wrap=True)
        side.addWidget(self.nameLabel)
        side.addWidget(self.infoLabel)
        # clonar y borrar el fichero seleccionado
        fileActions = QHBoxLayout()
        fileActions.setSpacing(8)
        self.cloneButton = button(self.texts["clone"], None, self.cloneFile)
        self.deleteButton = button(self.texts["delete"], "danger", self.deleteFile)
        fileActions.addWidget(self.cloneButton)
        fileActions.addWidget(self.deleteButton)
        fileActions.addStretch(1)
        side.addLayout(fileActions)
        # un boton por cada editor de graficos
        self.editButtons = []
        actions = QHBoxLayout()
        actions.setSpacing(8)
        tools = graphicsTools(app.app_settings)
        for tool in tools:
            btn = button(self.texts["edit_with"].format(tool=tool["title"]), "primary",
                         lambda t=tool: self.editWith(t))
            actions.addWidget(btn)
            self.editButtons.append(btn)
        actions.addStretch(1)
        side.addLayout(actions)
        if not tools:
            side.addWidget(label(self.texts["no_tools"], "warn", wrap=True))
        row.addWidget(panel)

        self.addFooterButton(self.texts["close"], "danger", app.show_log)

        # refresco cuando el editor externo guarda (con un pequeno retraso: se puede guardar en varios pasos)
        self.watcher = QFileSystemWatcher(self)
        self.watcher.addPath(self.folder)
        self.watcher.directoryChanged.connect(lambda _p: self.refreshTimer.start())
        self.watcher.fileChanged.connect(lambda _p: self.refreshTimer.start())
        self.refreshTimer = QTimer(self)
        self.refreshTimer.setSingleShot(True)
        self.refreshTimer.setInterval(300)
        self.refreshTimer.timeout.connect(self.reload)
        self.reload()

    # ------------------------------------------------------------------ datos
    def files(self):
        try:
            names = [f[:-4] for f in os.listdir(self.folder) if f.lower().endswith(".zxp")]
        except OSError:
            return []
        order = list(KNOWN_GRAPHICS)
        return sorted(names, key=lambda n: (order.index(n) if n in order else len(order), n.lower()))

    def path(self, name):
        return os.path.join(self.folder, name + ".zxp")

    def describe(self, name):
        if name in KNOWN_GRAPHICS:
            return KNOWN_GRAPHICS[name][0 if self.lang == "es" else 1]
        return self.texts["other"]

    def reload(self, select=None):
        current = select or self.selected()
        self.images = {}
        self.list.blockSignals(True)
        self.list.clear()
        for name in self.files():
            try:
                image = renderZxp(self.path(name))
            except (OSError, ValueError):
                image = QImage()
            self.images[name] = image
            item = QListWidgetItem(name + ".zxp\n" + self.describe(name))
            if not image.isNull():
                # miniatura: la primera fila de la hoja
                item.setIcon(QIcon(QPixmap.fromImage(image.copy(0, 0, image.width(), min(image.height(), 32)))
                                   .scaled(96, 48, Qt.AspectRatioMode.KeepAspectRatio)))
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.list.addItem(item)
            if name == current:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        if not self.list.currentItem() and self.list.count():
            self.list.setCurrentRow(0)
        # vigilar tambien cada fichero (algunos editores reescriben el fichero sin tocar la carpeta)
        watched = set(self.watcher.files())
        for name in self.images:
            if self.path(name) not in watched:
                self.watcher.addPath(self.path(name))
        if not self.images:
            self.setStatus(self.texts["none"], "error")
        self.showSelected()

    def selected(self):
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def showSelected(self):
        name = self.selected()
        for btn in self.editButtons + [self.cloneButton, self.deleteButton]:
            btn.setEnabled(name is not None)
        if name is None:
            self.preview.clear()
            self.nameLabel.setText("")
            self.infoLabel.setText("")
            return
        image = self.images.get(name, QImage())
        self.nameLabel.setText(name + ".zxp")
        if image.isNull():
            self.preview.setText(self.texts["bad"])
            self.preview.adjustSize()
            self.infoLabel.setText(self.describe(name))
            return
        # escala entera (pixeles nitidos) que quepa a lo ancho
        scale = max(1, PREVIEW_WIDTH // image.width())
        pixmap = QPixmap.fromImage(image).scaled(image.width() * scale, image.height() * scale,
                                                 Qt.AspectRatioMode.IgnoreAspectRatio,
                                                 Qt.TransformationMode.FastTransformation)
        self.preview.setPixmap(pixmap)
        self.preview.resize(pixmap.size())
        self.infoLabel.setText(self.describe(name) + " · " +
                               self.texts["size"].format(w=image.width(), h=image.height()))

    # ------------------------------------------------------------------ acciones
    def cloneFile(self):
        name = self.selected()
        if not name:
            return
        new, ok = QInputDialog.getText(self, self.texts["title"], self.texts["clone_prompt"].format(name=name),
                                       text=name + "_copia")
        new = new.strip().removesuffix(".zxp")
        if not ok or not new:
            return
        if not NAME_RE.match(new):
            error(self, self.texts["title"], self.texts["bad_name"])
            return
        if os.path.exists(self.path(new)):
            error(self, self.texts["title"], self.texts["exists"].format(name=new))
            return
        try:
            shutil.copyfile(self.path(name), self.path(new))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        message = self.texts["cloned"].format(old=name, new=new)
        self.app.log_write(message + "\n")
        self.reload(select=new)
        self.setStatus(message, "ok")

    def deleteFile(self):
        name = self.selected()
        if not name:
            return
        text = (self.texts["delete_used"].format(name=name, desc=self.describe(name)) if name in KNOWN_GRAPHICS
                else self.texts["delete_confirm"].format(name=name))
        if not confirm(self, self.texts["title"], text, warn=True):
            return
        row = self.list.currentRow()
        try:
            os.remove(self.path(name))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        message = self.texts["deleted"].format(name=name)
        self.app.log_write(message + "\n")
        names = self.files()
        self.reload(select=names[min(row, len(names) - 1)] if names else None)
        self.setStatus(message, "ok")

    def editWith(self, tool):
        name = self.selected()
        if not name:
            return
        try:
            runTool(tool, self.path(name), log=appLogger(self.app))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["run_error"].format(title=tool["title"], error=exc))
            return
        self.setStatus(self.texts["launched"].format(file=name + ".zxp", tool=tool["title"]), "ok")
