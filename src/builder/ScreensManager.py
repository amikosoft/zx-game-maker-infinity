# -*- coding: utf-8 -*-
"""Gestor de pantallas .scr del proyecto (assets/screens): verlas, anadir, sobrescribir y borrar.

El motor usa las pantallas por nombre (title, hud, ending...). Cada una puede tener variantes:
    <nombre>_<idioma>.scr           p. ej. title_es.scr (se usa si gameLanguage es "es")
    <nombre>_console.scr            en modo consola
    <nombre>_<idioma>_console.scr
Con ulaPlusValidation, cada una puede tener ademas su version _ulaplus (p. ej. title_es_ulaplus.scr),
que tiene prioridad; la paleta es la de los tiles. Ver ScreensCompressor.resolveScreen. Los huecos de consola se muestran siempre, aunque el modo
consola este desactivado, para poder prepararlas antes.

En los proyectos de Next se elige el formato que se ve: SCR o PNG. Next usa los PNG (a todo color,
256x192); el que falta lo crea la build una vez desde su .scr (NextScreens). En SCR se puede reimportar
la pantalla a PNG (sustituye al PNG), y los PNG se editan con los editores de imagenes (Herramientas
externas, tipo "image").
"""
import os
import re
import shutil

from PySide6.QtCore import QEvent, QFileSystemWatcher, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QScrollArea,
                               QToolButton, QVBoxLayout, QWidget)

from builder.ExternalTools import appLogger, graphicsTools, imageTools, runTool
from builder.GameAttributes import getGameAttribute
from builder.GameLanguages import listLanguages
from builder.helper import LANGS_FOLDER, MAPS_FILE
from builder.HudEditor import renderScr
from builder.HudLayout import SCREENS_FOLDER
from builder.NextScreens import SCREEN_HEIGHT, SCREEN_WIDTH, scrToPng, sourceVariant
from builder.QtUi import EditorPage, button, colors, confirm, error, floatingPanel, label
from builder.ScreensCompressor import NO_ULAPLUS_SCREENS, resolveScreen
from configuration.project import getProjectPlatformName

SCR_SIZE = 6912

# nombre -> (obligatoria, descripcion es, descripcion en)
KNOWN_SCREENS = {
    "loading":        (True,  "Pantalla de carga", "Loading screen"),
    "title":          (True,  "Pantalla de inicio (menú)", "Title screen (menu)"),
    "hud":            (True,  "Marcador del juego (HUD)", "Game HUD"),
    "ending":         (True,  "Final del juego", "Game ending"),
    "intro":          (False, "Introducción", "Intro"),
    "instructions":   (False, "Instrucciones", "Instructions"),
    "redefine":       (False, "Redefinir teclas", "Redefine keys"),
    "gameover":       (False, "Fin de partida (game over)", "Game over"),
    "gamemap":        (False, "Mapa del juego", "Game map"),
    "credits":        (False, "Créditos", "Credits"),
    "hud2":           (False, "Segundo HUD", "Second HUD"),
    "adventuretexts": (False, "Fondo de los textos de aventura", "Adventure texts background"),
    "levelcomplete":  (False, "Nivel completado (modos arcade y levels): sustituye al mensaje",
                       "Level complete (arcade and levels modes): replaces the message"),
}

TEXTS = {
    "es": {
        "title": "Pantallas",
        "help": "Pantallas .scr del proyecto (assets/screens). Las variantes _<idioma> y _console sustituyen a la "
                "pantalla base según el idioma del juego y el modo consola.",
        "add": "AÑADIR...", "overwrite": "SOBRESCRIBIR...", "delete": "BORRAR", "close": "CERRAR",
        "clone": "CLONAR...", "clone_prompt": "Nombre de la copia de {name}{ext} (sin {ext}):",
        "clone_exists": "Ya existe {name}{ext}.", "cloned": "Clonada {old}{ext} → {new}{ext}",
        "required": "obligatoria", "optional": "opcional", "unknown": "no la usa el motor",
        "console": "modo consola", "language": "idioma {lang}", "ulaplus": "ULAplus (ulaPlusValidation)",
        "pick_file": "Elige un fichero {ext}", "filter": "Pantallas ZX Spectrum (*.scr)",
        "bad_size": "{file} no es una pantalla .scr válida: debe ocupar {size} bytes (ocupa {actual}).",
        "name_title": "Añadir pantalla", "name_prompt": "Nombre de la pantalla (sin {ext}):",
        "bad_name": "Nombre no válido: usa minúsculas, números y _ (por ejemplo title_es).",
        "exists": "Ya existe {name}{ext}. ¿Sobrescribirla?",
        "overwrite_confirm": "¿Sobrescribir {name}{ext} con {file}?",
        "delete_confirm": "¿Borrar {name}{ext}? No se puede deshacer.",
        "delete_required": "{name}{ext} es obligatoria: el juego no compila sin ella. ¿Borrarla igualmente?",
        "added": "Añadida {name}{ext}", "overwritten": "Sobrescrita {name}{ext}", "deleted": "Borrada {name}{ext}",
        "error": "No se pudo completar la operación:\n{error}",
        "missing": "Faltan pantallas obligatorias: {names}",
        "none": "Selecciona una pantalla",
        "edit_with": "Editar con {tool}", "launched": "Abierta {file} con {tool}", "edit_png": "EDITAR",
        "run_error": "No se pudo ejecutar «{title}»:\n{error}",
        "others": "Otras pantallas", "variants": "{count} variantes", "type": "Tipo:", "empty": "sin pantallas",
        "active": "Es la que se usa al compilar con la configuración actual (idioma {lang}{console}).",
        "active_console": ", modo consola", "add_here": "+ añadir",
        "format": "Formato:", "png_filter": "Imágenes PNG (*.png)",
        "bad_png": "{file} no es una pantalla PNG válida: debe medir {w}x{h} píxeles (mide {aw}x{ah}).",
        "reimport": "REIMPORTAR A PNG",
        "reimport_tip": "Crea {name}.png desde {name}.scr con los colores de la ULA: es la que usa Next.",
        "reimport_confirm": "¿Sustituir {name}.png por la conversión de {name}.scr? Se pierden los cambios hechos en el PNG.",
        "reimported": "Reimportada {name}.scr → {name}.png",
        "png_help": "Next usa los PNG (a todo color, 256x192). Si una pantalla solo tiene .scr, la build crea su PNG "
                    "una vez y a partir de ahí se usa el PNG.",
        "placeholder": "{name}{ext} no existe: pulsa para añadirla.\n{desc}",
    },
    "en": {
        "title": "Screens",
        "help": "Project .scr screens (assets/screens). The _<language> and _console variants replace the base "
                "screen depending on the game language and console mode.",
        "add": "ADD...", "overwrite": "OVERWRITE...", "delete": "DELETE", "close": "CLOSE",
        "clone": "CLONE...", "clone_prompt": "Name of the copy of {name}{ext} (without {ext}):",
        "clone_exists": "{name}{ext} already exists.", "cloned": "Cloned {old}{ext} → {new}{ext}",
        "required": "required", "optional": "optional", "unknown": "not used by the engine",
        "console": "console mode", "language": "language {lang}", "ulaplus": "ULAplus (ulaPlusValidation)",
        "pick_file": "Choose a {ext} file", "filter": "ZX Spectrum screens (*.scr)",
        "bad_size": "{file} is not a valid .scr screen: it must be {size} bytes (it is {actual}).",
        "name_title": "Add screen", "name_prompt": "Screen name (without {ext}):",
        "bad_name": "Invalid name: use lowercase letters, numbers and _ (e.g. title_es).",
        "exists": "{name}{ext} already exists. Overwrite it?",
        "overwrite_confirm": "Overwrite {name}{ext} with {file}?",
        "delete_confirm": "Delete {name}{ext}? This cannot be undone.",
        "delete_required": "{name}{ext} is required: the game won't build without it. Delete it anyway?",
        "added": "Added {name}{ext}", "overwritten": "Overwritten {name}{ext}", "deleted": "Deleted {name}{ext}",
        "error": "The operation could not be completed:\n{error}",
        "missing": "Missing required screens: {names}",
        "none": "Select a screen",
        "edit_with": "Edit with {tool}", "launched": "Opened {file} with {tool}", "edit_png": "EDIT",
        "run_error": "Could not run “{title}”:\n{error}",
        "others": "Other screens", "variants": "{count} variants", "type": "Type:", "empty": "no screens",
        "active": "This is the one used when building with the current settings (language {lang}{console}).",
        "active_console": ", console mode", "add_here": "+ add",
        "format": "Format:", "png_filter": "PNG images (*.png)",
        "bad_png": "{file} is not a valid PNG screen: it must be {w}x{h} pixels (it is {aw}x{ah}).",
        "reimport": "REIMPORT TO PNG",
        "reimport_tip": "Creates {name}.png from {name}.scr with the ULA colours: it is the one Next uses.",
        "reimport_confirm": "Replace {name}.png with the conversion of {name}.scr? Changes made to the PNG will be lost.",
        "reimported": "Reimported {name}.scr → {name}.png",
        "png_help": "Next uses the PNG files (full colour, 256x192). If a screen only has a .scr, the build creates its PNG "
                    "once and from then on the PNG is used.",
        "placeholder": "{name}{ext} does not exist: click to add it.\n{desc}",
    },
}

NAME_RE = re.compile(r"^[a-z0-9_]{1,40}$")


def isUlaPlus(name):
    return name.endswith("_ulaplus")


def splitName(name):
    """(pantalla base, idioma o None, consola) a partir del nombre sin .scr (sin contar _ulaplus)."""
    if isUlaPlus(name):
        name = name[:-len("_ulaplus")]
    console = name.endswith("_console")
    if console:
        name = name[:-len("_console")]
    base, _, lang = name.rpartition("_")
    if base in KNOWN_SCREENS and re.fullmatch(r"[a-z][a-z0-9]{1,7}", lang):
        return base, lang, console
    return name, None, console


def validScr(path):
    """None si es una pantalla valida; si no, el tamano que tiene."""
    size = os.path.getsize(path)
    return None if size == SCR_SIZE else size


class ScreensManager(EditorPage):
    def __init__(self, app):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"])
        self.folder = str(SCREENS_FOLDER)
        # Next usa los PNG: se elige que formato se ve (en 128K solo hay .scr)
        self.isNext = getProjectPlatformName() == "next"
        self.ext = ".scr"
        # configuracion que decide que variantes son posibles y cual se usa al compilar
        self.langs = listLanguages(LANGS_FOLDER)
        self.gameLanguage = str(getGameAttribute("gameLanguage", "en", MAPS_FILE))
        self.consoleMode = getGameAttribute("consoleMode", "No", MAPS_FILE) != "No"
        self.ulaplus = bool(getGameAttribute("ulaPlusValidation", False, MAPS_FILE))
        self.body.addWidget(label(self.texts["help"], "muted", wrap=True))
        if self.isNext:
            self.body.addWidget(label(self.texts["png_help"], "muted", wrap=True))
            self.headerLayout.addWidget(label(self.texts["format"], "muted"))
            self.formatCombo = QComboBox()
            self.formatCombo.addItem("SCR", ".scr")
            self.formatCombo.addItem("PNG", ".png")
            self.formatCombo.currentIndexChanged.connect(lambda _i: self.setFormat(self.formatCombo.currentData()))
            self.headerLayout.addWidget(self.formatCombo)

        # tipo de pantalla (title, hud...): solo se muestran la base y las variantes del elegido
        self.headerLayout.addWidget(label(self.texts["type"], "muted"))
        self.typeCombo = QComboBox()
        self.typeCombo.setMinimumWidth(320)
        self.typeCombo.currentIndexChanged.connect(lambda _i: self.showCategory(self.typeCombo.currentData()))
        self.headerLayout.addWidget(self.typeCombo)
        self.category = None

        row = QHBoxLayout()
        row.setSpacing(12)
        self.body.addLayout(row, 1)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        row.addWidget(self.scroll, 1)
        # las columnas de miniaturas se ajustan al ancho disponible
        self.scroll.viewport().installEventFilter(self)
        self.tiles = []
        self.grid = None
        self.columns = 0
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.group.buttonClicked.connect(lambda btn: self.select(btn.property("screen")))
        self.buttons = {}
        self.current = None

        # panel flotante de la pantalla seleccionada: marco, fondo propio y sombra
        panel = floatingPanel(QFrame())
        side = QVBoxLayout(panel)
        side.setContentsMargins(14, 14, 14, 14)
        side.setSpacing(8)
        self.preview = QLabel()
        self.preview.setFixedSize(352, 264)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setObjectName("viewer")       # fondo gris en el tema claro: se ven los blancos
        side.addWidget(self.preview)
        # acciones sobre la pantalla seleccionada, bajo su imagen
        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.overwriteButton = button(self.texts["overwrite"], None, self.overwriteScreen)
        self.cloneButton = button(self.texts["clone"], None, self.cloneScreen)
        self.deleteButton = button(self.texts["delete"], "danger", self.deleteScreen)
        actions.addWidget(self.overwriteButton)
        actions.addWidget(self.cloneButton)
        actions.addWidget(self.deleteButton)
        actions.addStretch(1)
        side.addLayout(actions)
        # Next: crear (o rehacer) el PNG de la pantalla desde su .scr
        self.reimportButton = button(self.texts["reimport"], None, self.reimportPng)
        self.reimportButton.setVisible(self.isNext)
        side.addWidget(self.reimportButton)
        # abrir la pantalla con su editor (Configuracion > Herramientas externas): de graficos para los
        # .scr y de imagenes para los PNG
        self.editButtons = {".scr": [], ".png": []}
        # PNG: el editor propio (PngEditor) ademas de los externos
        editPng = button(self.texts["edit_png"], "primary", self.editPng)
        editPng.setVisible(self.ext == ".png")
        side.addWidget(editPng)
        self.editButtons[".png"].append(editPng)
        for ext, tools in ((".scr", graphicsTools(app.app_settings)), (".png", imageTools(app.app_settings))):
            for tool in tools:
                btn = button(self.txt("edit_with", tool=tool["title"]), "primary", lambda t=tool: self.editWith(t))
                btn.setVisible(ext == self.ext)
                side.addWidget(btn)
                self.editButtons[ext].append(btn)
        self.nameLabel = label("", "heading")
        self.infoLabel = label("", "muted", wrap=True)
        side.addWidget(self.nameLabel)
        side.addWidget(self.infoLabel)
        side.addStretch(1)
        panel.setFixedWidth(352 + 28 + 2)
        row.addWidget(panel)

        self.addFooterButton(self.texts["add"], "primary", self.addScreen, left=True)
        self.addFooterButton(self.texts["close"], "danger", app.show_log)

        # refresco cuando un editor externo guarda la pantalla (con retraso: se puede guardar en varios pasos)
        self.refreshTimer = QTimer(self)
        self.refreshTimer.setSingleShot(True)
        self.refreshTimer.setInterval(300)
        self.refreshTimer.timeout.connect(self.reload)
        self.watcher = QFileSystemWatcher(self)
        if os.path.isdir(self.folder):
            self.watcher.addPath(self.folder)
        self.watcher.directoryChanged.connect(lambda _p: self.refreshTimer.start())
        self.watcher.fileChanged.connect(lambda _p: self.refreshTimer.start())
        self.reload()

    def txt(self, key, **values):
        """Texto con sus valores; {ext} es la extension del formato que se ve (.scr o .png)."""
        return self.texts[key].format(ext=self.ext, **values)

    def setFormat(self, ext):
        self.ext = ext
        for kind, buttons in self.editButtons.items():
            for btn in buttons:
                btn.setVisible(kind == ext)
        self.reimportButton.setVisible(self.isNext and ext == ".scr")
        self.reload()

    def image(self, name):
        """Imagen de la pantalla en el formato que se ve."""
        if self.ext == ".png":
            return QImage(self.path(name))
        return renderScr(self.path(name))

    # ------------------------------------------------------------------ datos
    def screenNames(self):
        try:
            files = os.listdir(self.folder)
        except OSError:
            return []
        names = [f[:-4] for f in files if f.lower().endswith(self.ext)]
        order = list(KNOWN_SCREENS)

        def key(name):
            base, lang, console = splitName(name)
            return (order.index(base) if base in order else len(order), base, lang or "", console)
        return sorted(names, key=key)

    def path(self, name):
        return os.path.join(self.folder, name + self.ext)

    def describe(self, name):
        base, lang, console = splitName(name)
        if base in KNOWN_SCREENS:
            required, es, en = KNOWN_SCREENS[base]
            parts = [es if self.lang == "es" else en]
            if lang:
                parts.append(self.txt("language", lang=lang))
            if console:
                parts.append(self.texts["console"])
            if isUlaPlus(name):
                parts.append(self.texts["ulaplus"])
            if not lang and not console and not isUlaPlus(name):
                parts.append(self.texts["required"] if required else self.texts["optional"])
            return " · ".join(parts)
        return self.texts["unknown"]

    def groupTitle(self, base, count):
        if base is None:
            return self.texts["others"]
        required, es, en = KNOWN_SCREENS[base]
        parts = [es if self.lang == "es" else en, base,
                 self.texts["required"] if required else self.texts["optional"]]
        if count > 1:
            parts.append(self.txt("variants", count=count))
        elif count == 0:
            parts.append(self.texts["empty"])
        return " · ".join(parts)

    def possibleNames(self, base):
        """Variantes que puede tener un tipo de pantalla: base, consola y, por cada idioma del proyecto,
        la de idioma y la de idioma + consola."""
        names = [base, base + "_console"]
        for lang in self.langs:
            names += [base + "_" + lang, base + "_" + lang + "_console"]
        # con ulaPlusValidation, cada una puede tener su version ULAplus (no la de carga); en Next no
        if self.ulaplus and base not in NO_ULAPLUS_SCREENS and not self.isNext:
            names += [name + "_ulaplus" for name in names]
        return names

    def activeName(self, base):
        """La variante que usa el build con la configuracion actual (como ScreensCompressor, o como
        NextScreens en Next), o None."""
        if self.isNext:
            return sourceVariant(self.folder, base, self.gameLanguage, self.consoleMode)
        return resolveScreen(base, self.gameLanguage, self.consoleMode, self.ulaplus)

    def placeholderIcon(self):
        """Recuadro punteado con un + (hueco para una variante que falta)."""
        c = colors()
        pixmap = QPixmap(160, 120)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        pen = QPen(QColor(c["muted"]), 2, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.drawRoundedRect(2, 2, 156, 116, 6, 6)
        font = painter.font()
        font.setPixelSize(40)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "+")
        painter.end()
        return QIcon(pixmap)

    def reload(self, select=None):
        current = select or self.current
        self.names = self.screenNames()
        # vigilar tambien cada fichero (algunos editores lo reescriben sin tocar la carpeta)
        watched = set(self.watcher.files())
        missingWatch = [self.path(n) for n in self.names if self.path(n) not in watched]
        if missingWatch:
            self.watcher.addPaths(missingWatch)
        self.groups = {base: [] for base in KNOWN_SCREENS}
        for name in self.names:
            base = splitName(name)[0]
            self.groups.setdefault(base if base in KNOWN_SCREENS else "", []).append(name)

        # categoria: la de la pantalla a seleccionar, la que estaba o la primera
        if current in self.names:
            base = splitName(current)[0]
            category = base if base in KNOWN_SCREENS else ""
        else:
            category = self.category if self.category in self.groups else next(iter(self.groups), None)
        self.typeCombo.blockSignals(True)
        self.typeCombo.clear()
        if not self.groups.get(""):
            self.groups.pop("", None)
        for base, names in self.groups.items():
            self.typeCombo.addItem(self.groupTitle(base or None, len(names)), base)
        self.typeCombo.setCurrentIndex(max(0, self.typeCombo.findData(category)))
        self.typeCombo.blockSignals(False)
        self.showCategory(category, current)

        # las obligatorias se comprueban en .scr: en Next el PNG que falta lo crea la build
        missing = [n for n, (required, _es, _en) in KNOWN_SCREENS.items()
                   if required and self.ext == ".scr" and not os.path.isfile(self.path(n))]
        if missing:
            self.setStatus(self.txt("missing", names=", ".join(n + ".scr" for n in missing)), "error")

    def showCategory(self, category, select=None):
        """Miniaturas de la base y las variantes de un tipo de pantalla, en filas de 3."""
        self.category = category
        names = self.groups.get(category, []) if category is not None else []
        active = self.activeName(category) if category else None
        missing = [n for n in self.possibleNames(category) if n not in names] if category else []
        for btn in self.group.buttons():
            self.group.removeButton(btn)
        self.buttons = {}
        content = QWidget()
        c = colors()
        content.setStyleSheet(f"QToolButton {{ border: 2px solid transparent; border-radius: 6px; padding: 4px; }}"
                              f"QToolButton:hover {{ background: {c['hover']}; }}"
                              f"QToolButton:checked {{ background: {c['selected']}; border-color: {c['accent']}; }}"
                              f"QToolButton[placeholder=\"true\"] {{ color: {c['muted']}; }}")
        self.grid = QGridLayout(content)
        self.grid.setContentsMargins(0, 0, 8, 0)
        self.grid.setSpacing(8)
        self.tiles = []
        for name in names:
            btn = QToolButton()
            btn.setCheckable(True)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setIconSize(QSize(160, 120))
            btn.setIcon(QIcon(QPixmap.fromImage(self.image(name)).scaled(
                160, 120, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)))
            btn.setText(("✔ " if name == active else "") + name)
            btn.setToolTip(name + self.ext + "\n" + self.describe(name))
            btn.setProperty("screen", name)
            btn.setAutoRaise(True)
            self.group.addButton(btn)
            self.buttons[name] = btn
            self.tiles.append(btn)
        # huecos punteados: variantes posibles que no existen; al pulsar se anade el fichero con ese nombre
        icon = self.placeholderIcon()
        for name in missing:
            btn = QToolButton()
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setIconSize(QSize(160, 120))
            btn.setIcon(icon)
            btn.setText(name)
            btn.setProperty("placeholder", True)
            btn.setToolTip(self.txt("placeholder", name=name, desc=self.describe(name)))
            btn.setAutoRaise(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, n=name: self.addAs(n))
            self.tiles.append(btn)
        self.scroll.setWidget(content)
        self.columns = 0
        self.layoutTiles()
        self.select(select if select in self.buttons else (names[0] if names else None))

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Resize and watched is self.scroll.viewport():
            self.layoutTiles()
        return super().eventFilter(watched, event)

    def layoutTiles(self):
        """Coloca las miniaturas en tantas columnas como quepan en el ancho visible."""
        if not self.tiles or self.grid is None:
            return
        tile = self.tiles[0].sizeHint().width() + self.grid.horizontalSpacing()
        columns = max(1, (self.scroll.viewport().width() - 8) // tile)
        if columns == self.columns:
            return
        for btn in self.tiles:
            self.grid.removeWidget(btn)
        for i in range(max(columns, self.columns) + 1):
            self.grid.setColumnStretch(i, 0)
        for i in range(len(self.tiles) + 1):
            self.grid.setRowStretch(i, 0)
        self.columns = columns
        for index, btn in enumerate(self.tiles):
            self.grid.addWidget(btn, index // columns, index % columns,
                                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.grid.setColumnStretch(columns, 1)
        self.grid.setRowStretch((len(self.tiles) - 1) // columns + 1, 1)

    def selected(self):
        return self.current

    def select(self, name):
        self.current = name
        if name in self.buttons:
            self.buttons[name].setChecked(True)
            self.scroll.ensureWidgetVisible(self.buttons[name])
        self.showSelected()

    def showSelected(self):
        name = self.selected()
        self.overwriteButton.setEnabled(name is not None)
        self.deleteButton.setEnabled(name is not None)
        for btn in self.editButtons[".scr"] + self.editButtons[".png"] + [self.cloneButton, self.reimportButton]:
            btn.setEnabled(name is not None)
        if name is not None:
            self.reimportButton.setToolTip(self.txt("reimport_tip", name=name))
        if name is None:
            self.preview.clear()
            self.nameLabel.setText(self.texts["none"])
            self.infoLabel.setText("")
            return
        self.preview.setPixmap(QPixmap.fromImage(self.image(name)).scaled(
            352, 264, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation))
        self.nameLabel.setText(name + self.ext)
        info = self.describe(name)
        if name == self.activeName(splitName(name)[0]):
            info += "\n✔ " + self.txt("active", 
                lang=self.gameLanguage, console=self.texts["active_console"] if self.consoleMode else "")
        self.infoLabel.setText(info)

    # ------------------------------------------------------------------ acciones
    def pickScr(self):
        """Fichero del formato que se ve (.scr o PNG de 256x192) elegido por el usuario (comprobado), o None."""
        png = self.ext == ".png"
        path, _ = QFileDialog.getOpenFileName(self, self.txt("pick_file"), os.path.expanduser("~"),
                                              self.texts["png_filter" if png else "filter"])
        if not path:
            return None
        if png:
            size = QImage(path).size()
            if (size.width(), size.height()) != (SCREEN_WIDTH, SCREEN_HEIGHT):
                error(self, self.texts["title"], self.txt("bad_png", file=os.path.basename(path), w=SCREEN_WIDTH,
                                                         h=SCREEN_HEIGHT, aw=size.width(), ah=size.height()))
                return None
            return path
        bad = validScr(path)
        if bad is not None:
            error(self, self.texts["title"], self.txt("bad_size", 
                file=os.path.basename(path), size=SCR_SIZE, actual=bad))
            return None
        return path

    def copy(self, source, name, message):
        try:
            os.makedirs(self.folder, exist_ok=True)
            shutil.copyfile(source, self.path(name))
        except OSError as exc:
            error(self, self.texts["title"], self.txt("error", error=exc))
            return
        self.app.log_write(self.txt(message, name=name) + "\n")
        self.reload(select=name)
        self.setStatus(self.txt(message, name=name), "ok")

    def addScreen(self):
        source = self.pickScr()
        if not source:
            return
        # nombre: las pantallas que usa el motor y faltan, o el del fichero elegido
        existing = set(self.screenNames())
        suggestions = [n for n in KNOWN_SCREENS if n not in existing]
        own = os.path.splitext(os.path.basename(source))[0].lower()
        if own not in suggestions:
            suggestions.insert(0, own)
        name, ok = QInputDialog.getItem(self, self.texts["name_title"], self.txt("name_prompt"),
                                        suggestions, 0, True)
        name = name.strip().lower().removesuffix(self.ext)
        if not ok or not name:
            return
        if not NAME_RE.match(name):
            error(self, self.texts["title"], self.texts["bad_name"])
            return
        if name in existing and not confirm(self, self.texts["title"], self.txt("exists", name=name), warn=True):
            return
        self.copy(source, name, "overwritten" if name in existing else "added")

    def editPng(self):
        name = self.selected()
        if not name or self.ext != ".png":
            return
        from builder.PngEditor import PngEditorPage
        app = self.app

        def back():
            page = ScreensManager(app)
            page.formatCombo.setCurrentIndex(page.formatCombo.findData(".png"))
            page.reload(select=name)
            app.show_page(page, "screens_manager")
        app.show_page(PngEditorPage(app, self.path(name), "screen", back), "screens_manager")

    def editWith(self, tool):
        name = self.selected()
        if not name:
            return
        try:
            runTool(tool, self.path(name), log=appLogger(self.app))
        except OSError as exc:
            error(self, self.texts["title"], self.txt("run_error", title=tool["title"], error=exc))
            return
        self.setStatus(self.txt("launched", file=name + self.ext, tool=tool["title"]), "ok")

    def addAs(self, name):
        """Anade una variante que falta (hueco punteado) con su nombre."""
        source = self.pickScr()
        if source:
            self.copy(source, name, "added")

    def cloneScreen(self):
        """Copia la pantalla seleccionada; sugiere las variantes que faltan de su tipo (title_es...)."""
        name = self.selected()
        if not name:
            return
        base = splitName(name)[0]
        existing = set(self.screenNames())
        suggestions = [n for n in self.possibleNames(base) if n not in existing] if base in KNOWN_SCREENS else []
        suggestions.append(name + "_copia")
        new, ok = QInputDialog.getItem(self, self.texts["title"], self.txt("clone_prompt", name=name),
                                       suggestions, 0, True)
        new = new.strip().lower().removesuffix(self.ext)
        if not ok or not new:
            return
        if not NAME_RE.match(new):
            error(self, self.texts["title"], self.texts["bad_name"])
            return
        if new in existing:
            error(self, self.texts["title"], self.txt("clone_exists", name=new))
            return
        try:
            shutil.copyfile(self.path(name), self.path(new))
        except OSError as exc:
            error(self, self.texts["title"], self.txt("error", error=exc))
            return
        message = self.txt("cloned", old=name, new=new)
        self.app.log_write(message + "\n")
        self.reload(select=new)
        self.setStatus(message, "ok")

    def overwriteScreen(self):
        name = self.selected()
        if not name:
            return
        source = self.pickScr()
        if not source:
            return
        if not confirm(self, self.texts["title"], self.txt("overwrite_confirm", 
                name=name, file=os.path.basename(source)), warn=True):
            return
        self.copy(source, name, "overwritten")

    def reimportPng(self):
        """Next: crea el PNG de la pantalla seleccionada desde su .scr (sustituye al PNG si ya existe)."""
        name = self.selected()
        if not name:
            return
        png = os.path.join(self.folder, name + ".png")
        if os.path.isfile(png) and not confirm(self, self.texts["title"], self.txt("reimport_confirm", name=name), warn=True):
            return
        try:
            scrToPng(self.path(name), png)
        except (OSError, ValueError) as exc:
            error(self, self.texts["title"], self.txt("error", error=exc))
            return
        message = self.txt("reimported", name=name)
        self.app.log_write(message + "\n")
        self.setStatus(message, "ok")

    def deleteScreen(self):
        name = self.selected()
        if not name:
            return
        required = name in KNOWN_SCREENS and KNOWN_SCREENS[name][0]
        text = self.txt("delete_required" if required else "delete_confirm", name=name)
        if not confirm(self, self.texts["title"], text, warn=True):
            return
        try:
            os.remove(self.path(name))
        except OSError as exc:
            error(self, self.texts["title"], self.txt("error", error=exc))
            return
        self.app.log_write(self.txt("deleted", name=name) + "\n")
        # se selecciona la siguiente del mismo tipo (o la anterior si era la ultima)
        names = self.groups.get(self.category, [])
        index = names.index(name) if name in names else 0
        rest = [n for n in names if n != name]
        self.current = None
        self.reload(select=rest[min(index, len(rest) - 1)] if rest else None)
        self.setStatus(self.txt("deleted", name=name), "ok")
