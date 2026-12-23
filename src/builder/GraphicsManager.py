# -*- coding: utf-8 -*-
"""Graficos del proyecto (assets/map/*.zxp): tiles, sprites, balas... con su previsualizacion y botones
para abrirlos con las herramientas externas marcadas como editor de graficos (ver ExternalTools.py).

La vista se refresca sola cuando el editor externo guarda el fichero.

En los proyectos de Next se elige el formato que se ve: ZXP o PNG (Next usa los PNG de tiles y sprites).
Los PNG se editan con los editores de imagenes (Herramientas externas, tipo "image") y desde un .zxp se
puede volver a exportar su PNG (lo sustituye): los sprites en blanco sobre transparente (como los crea
SpriteSheet) y los tiles con los colores de sus atributos.
"""
import os
import re
import shutil

from PySide6.QtCore import QFileSystemWatcher, QSize, Qt, QTimer
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem, QScrollArea, QVBoxLayout,
                               QWidget)

from builder.ExternalTools import appLogger, graphicsTools, imageTools, runTool
from builder.helper import MAP_FOLDER
from builder import QtUi
from builder.QtUi import EditorPage, button, confirm, error, floatingPanel, label
from builder.ZXColorPicker import ZX_RGB
from configuration.project import getProjectPlatformName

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
    "crosshair":      ("Mirilla (shootingMode crosshair): apuntando y disparando",
                       "Crosshair (shootingMode crosshair): aiming and shooting"),
}

TEXTS = {
    "es": {
        "title": "Gráficos",
        "help": "Gráficos del proyecto (assets/map). Elige uno y ábrelo con su editor; "
                "la vista se actualiza al guardarlo.",
        "format": "Formato:", "export": "EXPORTAR A PNG",
        "export_confirm": "¿Sustituir {png} por el PNG exportado desde {name}.zxp? No se puede deshacer.",
        "exported": "Exportado {name}.zxp → {png}",
        "edit_with": "Editar con {tool}", "close": "CERRAR", "other": "Otros gráficos", "edit_png": "EDITAR",
        "no_tools": "No hay editores de gráficos: marca alguno en Configuración → Herramientas externas.",
        "none": "No hay ficheros {ext} en assets/map.", "size": "{w}×{h} píxeles",
        "run_error": "No se pudo ejecutar «{title}»:\n{error}", "launched": "Abierto {file} con {tool}",
        "bad": "No se puede mostrar el fichero.",
        "clone": "CLONAR...", "delete": "BORRAR",
        "clone_prompt": "Nombre de la copia de {name}{ext} (sin {ext}):",
        "bad_name": "Nombre no válido: usa letras, números y _ (sin espacios ni acentos).",
        "exists": "Ya existe {name}{ext}.",
        "delete_confirm": "¿Borrar {name}{ext}? No se puede deshacer.",
        "delete_used": "{name}{ext} lo usa el motor ({desc}): sin él el juego puede no compilar. ¿Borrarlo igualmente?",
        "cloned": "Clonado {old}{ext} → {new}{ext}", "deleted": "Borrado {name}{ext}",
        "error": "No se pudo completar la operación:\n{error}",
    },
    "en": {
        "title": "Graphics",
        "help": "Project graphics (assets/map). Pick one and open it with its editor; the preview "
                "updates when it is saved.",
        "format": "Format:", "export": "EXPORT TO PNG",
        "export_confirm": "Replace {png} with the PNG exported from {name}.zxp? This cannot be undone.",
        "exported": "Exported {name}.zxp → {png}",
        "edit_with": "Edit with {tool}", "close": "CLOSE", "other": "Other graphics", "edit_png": "EDIT",
        "no_tools": "No graphics editors: mark one in Configuration → External tools.",
        "none": "No {ext} files in assets/map.", "size": "{w}×{h} pixels",
        "run_error": "Could not run “{title}”:\n{error}", "launched": "Opened {file} with {tool}",
        "bad": "The file can't be shown.",
        "clone": "CLONE...", "delete": "DELETE",
        "clone_prompt": "Name of the copy of {name}{ext} (without {ext}):",
        "bad_name": "Invalid name: use letters, numbers and _ (no spaces or accents).",
        "exists": "{name}{ext} already exists.",
        "delete_confirm": "Delete {name}{ext}? This cannot be undone.",
        "delete_used": "{name}{ext} is used by the engine ({desc}): the game may not build without it. Delete it anyway?",
        "cloned": "Cloned {old}{ext} → {new}{ext}", "deleted": "Deleted {name}{ext}",
        "error": "The operation could not be completed:\n{error}",
    },
}

BITS_LINE = re.compile(r"^[01]+$")
ATTR_LINE = re.compile(r"^[0-9A-Fa-f]{2}( [0-9A-Fa-f]{2})*\s*$")
PREVIEW_WIDTH = 512
NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,40}$")


def renderZxp(path, palette=None):
    """QImage con los pixels de un .zxp de ZX-Paintbrush y sus atributos (por celdas de 8x8).
    palette: [brillo][color] -> 3 bytes RGB (por defecto, la del selector de colores)."""
    with open(path, "r", encoding="latin-1") as f:
        lines = [line.rstrip("\r\n") for line in f]
    bits = [line for line in lines if BITS_LINE.match(line)]
    attrs = [[int(v, 16) for v in line.split()] for line in lines
             if ATTR_LINE.match(line) and not BITS_LINE.match(line)]
    if not bits:
        return QImage()
    width, height = len(bits[0]), len(bits)
    if palette is None:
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


# PNG asociado a cada .zxp cuando no se llama igual
PNG_NAMES = {"tiles_dark": "darktiles"}
# .zxp de sprites: su PNG es blanco sobre transparente; el resto (tiles) lleva los colores de los atributos
SPRITE_GRAPHICS = {"sprites", "sprites_alt", "bullet", "bulletOverhead", "enemyBullet", "sword", "crosshair"}


def pngName(zxpName):
    return PNG_NAMES.get(zxpName, zxpName)


def zxpName(pngName):
    return next((zxp for zxp, png in PNG_NAMES.items() if png == pngName), pngName)


def zxpToPng(zxpPath, pngPath, sprite):
    """Exporta un .zxp a PNG: sprites en blanco sobre transparente, tiles con sus colores (los mismos
    que zxp2png, con los que se crearon los PNG de los proyectos)."""
    from builder.zxp2png import binaryToZxSpectrumColor
    image = renderZxp(zxpPath, [[bytes(binaryToZxSpectrumColor(c, b)) for c in range(8)] for b in (0, 1)])
    if image.isNull():
        raise ValueError(os.path.basename(zxpPath))
    if sprite:
        with open(zxpPath, "r", encoding="latin-1") as f:
            bits = [line.rstrip("\r\n") for line in f if BITS_LINE.match(line.rstrip("\r\n"))]
        image = QImage(image.width(), image.height(), QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        for y, line in enumerate(bits):
            for x, bit in enumerate(line[:image.width()]):
                if bit == "1":
                    image.setPixel(x, y, 0xFFFFFFFF)
    if not image.save(pngPath, "PNG"):
        raise OSError(pngPath)


class GraphicsManager(EditorPage):
    def __init__(self, app):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"])
        self.folder = os.path.abspath(MAP_FOLDER)
        # Next usa los PNG: se elige que formato se ve (en 128K solo hay .zxp)
        self.isNext = getProjectPlatformName() == "next"
        self.ext = ".zxp"
        self.body.addWidget(label(self.texts["help"], "muted", wrap=True))
        if self.isNext:
            self.headerLayout.addWidget(label(self.texts["format"], "muted"))
            self.formatCombo = QComboBox()
            self.formatCombo.addItem("ZXP", ".zxp")
            self.formatCombo.addItem("PNG", ".png")
            self.formatCombo.currentIndexChanged.connect(lambda _i: self.setFormat(self.formatCombo.currentData()))
            self.headerLayout.addWidget(self.formatCombo)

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
        self.preview.setObjectName("viewer")       # fondo gris en el tema claro: se ven los blancos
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
        # Next: crear (o rehacer) el PNG del .zxp
        self.exportButton = button(self.texts["export"], None, self.exportPng)
        self.exportButton.setVisible(self.isNext)
        side.addWidget(self.exportButton)
        # un boton por cada editor: de graficos para los .zxp y de imagenes para los PNG
        self.editButtons = {".zxp": [], ".png": []}
        actions = QHBoxLayout()
        actions.setSpacing(8)
        # el editor propio (PngEditor, que tambien edita .zxp) ademas de los externos
        actions.addWidget(button(self.texts["edit_png"], "primary", self.editPng))
        for ext, tools in ((".zxp", graphicsTools(app.app_settings)), (".png", imageTools(app.app_settings))):
            for tool in tools:
                btn = button(self.texts["edit_with"].format(tool=tool["title"]), "primary",
                             lambda t=tool: self.editWith(t))
                btn.setVisible(ext == self.ext)
                actions.addWidget(btn)
                self.editButtons[ext].append(btn)
        actions.addStretch(1)
        side.addLayout(actions)
        if not graphicsTools(app.app_settings):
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

    def txt(self, key, **values):
        """Texto con sus valores; {ext} es la extension del formato que se ve (.zxp o .png)."""
        return self.texts[key].format(ext=self.ext, **values)

    def setFormat(self, ext):
        self.ext = ext
        for kind, buttons in self.editButtons.items():
            for btn in buttons:
                btn.setVisible(kind == ext)
        self.exportButton.setVisible(self.isNext and ext == ".zxp")
        self.reload()

    # ------------------------------------------------------------------ datos
    def files(self):
        try:
            names = [f[:-4] for f in os.listdir(self.folder) if f.lower().endswith(self.ext)]
        except OSError:
            return []
        order = list(KNOWN_GRAPHICS)
        return sorted(names, key=lambda n: (order.index(self.zxp(n)) if self.zxp(n) in order else len(order), n.lower()))

    def zxp(self, name):
        """Nombre del .zxp del grafico (en PNG, el del .zxp asociado)."""
        return zxpName(name) if self.ext == ".png" else name

    def path(self, name):
        return os.path.join(self.folder, name + self.ext)

    def describe(self, name):
        name = self.zxp(name)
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
                image = QImage(self.path(name)) if self.ext == ".png" else renderZxp(self.path(name))
            except (OSError, ValueError):
                image = QImage()
            self.images[name] = image
            item = QListWidgetItem(name + self.ext + "\n" + self.describe(name))
            if not image.isNull():
                # miniatura: la primera fila de la hoja
                thumb = QtUi.onViewer(image.copy(0, 0, image.width(), min(image.height(), 32)))
                item.setIcon(QIcon(QPixmap.fromImage(thumb)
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
            self.setStatus(self.txt("none"), "error")
        self.showSelected()

    def selected(self):
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def showSelected(self):
        name = self.selected()
        for btn in self.editButtons[".zxp"] + self.editButtons[".png"] + [self.cloneButton, self.deleteButton, self.exportButton]:
            btn.setEnabled(name is not None)
        if name is None:
            self.preview.clear()
            self.nameLabel.setText("")
            self.infoLabel.setText("")
            return
        image = self.images.get(name, QImage())
        self.nameLabel.setText(name + self.ext)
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
        new, ok = QInputDialog.getText(self, self.texts["title"], self.txt("clone_prompt", name=name),
                                       text=name + "_copia")
        new = new.strip().removesuffix(self.ext)
        if not ok or not new:
            return
        if not NAME_RE.match(new):
            error(self, self.texts["title"], self.texts["bad_name"])
            return
        if os.path.exists(self.path(new)):
            error(self, self.texts["title"], self.txt("exists", name=new))
            return
        try:
            shutil.copyfile(self.path(name), self.path(new))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        message = self.txt("cloned", old=name, new=new)
        self.app.log_write(message + "\n")
        self.reload(select=new)
        self.setStatus(message, "ok")

    def deleteFile(self):
        name = self.selected()
        if not name:
            return
        text = (self.txt("delete_used", name=name, desc=self.describe(name)) if self.zxp(name) in KNOWN_GRAPHICS
                else self.txt("delete_confirm", name=name))
        if not confirm(self, self.texts["title"], text, warn=True):
            return
        row = self.list.currentRow()
        try:
            os.remove(self.path(name))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        message = self.txt("deleted", name=name)
        self.app.log_write(message + "\n")
        names = self.files()
        self.reload(select=names[min(row, len(names) - 1)] if names else None)
        self.setStatus(message, "ok")

    def editPng(self):
        name = self.selected()
        if not name:
            return
        from builder.PngEditor import PngEditorPage
        zxp = self.zxp(name)
        kind = ("sprites" if zxp.startswith("sprites") else "tiles" if zxp in ("tiles", "tiles_dark")
                else "extra" if zxp in ("bullet", "bulletOverhead", "enemyBullet", "sword", "crosshair") else "other")
        app, ext = self.app, self.ext

        def back():
            page = GraphicsManager(app)
            if hasattr(page, "formatCombo"):        # solo en Next se elige entre ZXP y PNG
                page.formatCombo.setCurrentIndex(page.formatCombo.findData(ext))
            page.reload(select=name)
            app.show_page(page, "graphics_manager")
        app.show_page(PngEditorPage(app, self.path(name), kind, back), "graphics_manager")

    def editWith(self, tool):
        name = self.selected()
        if not name:
            return
        try:
            runTool(tool, self.path(name), log=appLogger(self.app))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["run_error"].format(title=tool["title"], error=exc))
            return
        self.setStatus(self.texts["launched"].format(file=name + self.ext, tool=tool["title"]), "ok")

    def exportPng(self):
        """Next: crea el PNG asociado al .zxp seleccionado (sustituye al PNG si ya existe)."""
        name = self.selected()
        if not name or self.ext != ".zxp":
            return
        png = pngName(name) + ".png"
        target = os.path.join(self.folder, png)
        if os.path.isfile(target) and not confirm(self, self.texts["title"],
                                                  self.txt("export_confirm", name=name, png=png), warn=True):
            return
        try:
            zxpToPng(self.path(name), target, name in SPRITE_GRAPHICS or name.startswith("sprites"))
        except (OSError, ValueError) as exc:
            error(self, self.texts["title"], self.txt("error", error=exc))
            return
        message = self.txt("exported", name=name, png=png)
        self.app.log_write(message + "\n")
        self.setStatus(message, "ok")
