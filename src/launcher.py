# -*- coding: utf-8 -*-
"""Launcher de ZX Infini7y (PySide6 / Qt).

Ventana: cabecera (proyecto + logo), barra de menus (Proyecto, Jugar, Soporte, Ajustes, Docs, Donar, Salir),
panel izquierdo siempre visible (Consola, Juego, Herramientas, Memoria) y area central que muestra
el log o el editor abierto. Los editores son paginas QWidget (builder/QtUi.EditorPage) y usan esta
ventana como 'app': current_lang, script_running, show_log, show_page, log_write, set_status,
run_script, save_and_build, show_image.
"""
import json
import os
import platform
import re
import subprocess
import sys
import time
import webbrowser

# las rutas del builder son relativas a src/ (en la version compilada, la de junto al ejecutable)
FROZEN = getattr(sys, "frozen", False)
os.chdir(os.path.join(os.path.dirname(sys.executable), "src") if FROZEN else os.path.dirname(os.path.abspath(__file__)))
# version compilada: la compilacion y las herramientas las hace zxinfinity (ver zxinfinity.py)
FROZEN_SCRIPTS = {"make-game": "build", "make-graphics": "graphics", "make-music": "music", "sprites-preview": "sprites-preview"}

import pyfiglet
from PySide6.QtCore import QEvent, QObject, QProcess, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QDesktopServices, QIcon, QMovie, QPixmap, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QDialog, QDialogButtonBox, QFrame, QMessageBox,
                               QProgressDialog, QHBoxLayout, QInputDialog, QLabel, QMainWindow, QMenu,
                               QPlainTextEdit, QProgressBar, QPushButton, QSizePolicy, QStackedWidget, QVBoxLayout,
                               QWidget, QGraphicsDropShadowEffect)

from builder import QtUi
from builder.GameAttributes import gameAttributesFile, getProjectPlatform, loadGameAttributes, platformName, saveGameAttributes
from builder.ProjectWizard import ProjectWizard
from builder.helper import ASSETS_FOLDER, DIST_FOLDER, PROJECT_NAME, getMapGameFileName, getProjectFileName
from builder.ExternalTools import appLogger, emulatorTool, runTool
from configuration.project import (DEFAULT_PROJECT, DEFAULT_PLATFORM, SUPPORTED_PLATFORMS, getProjectPlatformName, TEMPLATE_PROJECTS, PROJECT_ENV, ProjectError, closeProjectVersion, cloneProject,
                                   createProject, deleteProject, formatSemver, isValidProjectName, projectExists, getProjectBuild, getProjectVersion,
                                   listBackups, listBuildParameters, deleteBuildParameters, listProjects, parseSemver, restoreBackup, restoreBuildParameters,
                                   setProjectVersion, snapshotName)
from translations import TRANSLATIONS

version = "7.4.0"
RESTART_EXIT_CODE = 3

# Secciones: clave -> (icono, clave de traduccion)
MENU_LABELS = {
    "play": ("▶️", "menu_play_build"),
    "project": ("📁", "menu_project"),
    "console": ("🖥️", "menu_console"),
    "game_config": ("🎮", "menu_game"),
    "tools": ("🛠️", "menu_tools"),
    "layout": ("📐", "menu_layout"),
    "memory": ("💾", "menu_memory"),
    "support": ("💬", "menu_support"),
}

# Paleta BRIGHT del ZX Spectrum para el banner y la barra de progreso
ZX_COLORS = ["#0000FF", "#FF0000", "#FF00FF", "#00FF00", "#00FFFF", "#FFFF00", "#FFFFFF"]
SPECTRUM_PROGRESS = ["#0000D7", "#D70000", "#D700D7", "#00D700", "#00D7D7", "#D7D700"]

KONAMI = ["Up", "Up", "Down", "Down", "Left", "Right", "Left", "Right", "b", "a", "Return"]
KONAMI_KEYS = {Qt.Key.Key_Up: "Up", Qt.Key.Key_Down: "Down", Qt.Key.Key_Left: "Left", Qt.Key.Key_Right: "Right",
               Qt.Key.Key_B: "b", Qt.Key.Key_A: "a", Qt.Key.Key_Return: "Return", Qt.Key.Key_Enter: "Return"}

SUPPORT_LINKS = [
    ("Web", "website", "https://zxinfinitydocs.great-site.net/"),
    ("GitHub", "github", "https://github.com/amikosoft/zx-game-maker-infinity"),
    ("Telegram", "telegram", "https://t.me/+R5PUBeHV0WhlMjQ0"),
    ("Discord", "discord", "https://discord.com/channels/942735294359277578/1390332022630907945"),
]
# Spectral (Jugar Normal / RF / Experimental) solo tiene binarios para Linux y Windows
SPECTRAL_HOST = platform.system() in ("Linux", "Windows")
DONATE_URL = "https://www.paypal.com/donate/?hosted_button_id=TF4WN7542U5KE"


def isNextProject():
    return getProjectPlatform(gameAttributesFile()) == "next"


def emulatorPlatform():
    """Plataforma del proyecto activo si tiene emulador ("next" o "zx128"), o None."""
    platform = getProjectPlatform(gameAttributesFile())
    return platform if platform in ("next", "zx128") else None


class BorielInstaller(QThread):
    """Descarga e instala Boriel (BorielTools.installBoriel) sin bloquear la ventana."""
    progress = Signal(int, int)
    done = Signal(object, str)  # problema que queda (None: listo) y error ("" si no hubo)

    def run(self):
        from builder.BorielTools import installBoriel
        try:
            problem = installBoriel(lambda done, total: self.progress.emit(done, total))
            self.done.emit(problem, "")
        except Exception as e:
            self.done.emit(None, str(e) or e.__class__.__name__)


class SidePanelFilter(QObject):
    """Oculta el panel izquierdo flotante al pulsar fuera de el (o Escape)."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window

    def eventFilter(self, obj, event):
        try:
            panel = self.window.side_panel
            if not panel.isVisible():
                return False
        except RuntimeError:
            return False   # al cerrar la aplicacion el panel ya no existe
        kind = event.type()
        if kind == QEvent.Type.MouseButtonPress and isinstance(obj, QWidget) and obj.window() is self.window:
            # el boton del menu ya lo cierra con su propio clic
            if not (panel.isAncestorOf(obj) or obj is panel or obj is self.window.nav_toggle_button):
                self.window.hide_side_panel()
        elif kind == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            self.window.hide_side_panel()
        return False


class KonamiFilter(QObject):
    """Escucha las teclas de toda la aplicacion para el easter egg."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.sequence = []

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress and not event.isAutoRepeat():
            key = KONAMI_KEYS.get(event.key())
            if key:
                self.sequence = (self.sequence + [key])[-len(KONAMI):]
                if self.sequence == KONAMI:
                    self.sequence = []
                    self.window.play_easter_egg()
            else:
                self.sequence = []
        return False


class ImageDialog(QDialog):
    """Imagen grande en una ventana modal; se cierra con clic o Escape."""

    def __init__(self, parent, path, title=None):
        super().__init__(parent)
        self.setWindowTitle(title or os.path.basename(path))
        self.pixmap = QPixmap(path)
        layout = QVBoxLayout(self)
        self.imageLabel = QLabel()
        self.imageLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.imageLabel.setMinimumSize(200, 150)
        layout.addWidget(self.imageLabel, 1)
        layout.addWidget(QtUi.button("OK", "primary", self.accept), 0, Qt.AlignmentFlag.AlignRight)
        size = parent.size()
        self.resize(int(size.width() * 0.85), int(size.height() * 0.85))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self.pixmap.isNull():
            self.imageLabel.setPixmap(self.pixmap.scaled(self.imageLabel.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                                         Qt.TransformationMode.SmoothTransformation))

    def mousePressEvent(self, event):
        self.accept()


class LogView(QPlainTextEdit):
    """Log de solo lectura en el que las URLs se abren con un clic."""

    def __init__(self):
        super().__init__()
        self.viewport().setMouseTracking(True)

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        link = self.anchorAt(event.position().toPoint())
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor if link else Qt.CursorShape.IBeamCursor)

    def mouseReleaseEvent(self, event):
        link = self.anchorAt(event.position().toPoint())
        if link and event.button() == Qt.MouseButton.LeftButton and not self.textCursor().hasSelection():
            webbrowser.open(link)
        super().mouseReleaseEvent(event)


class ZXInfinityApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings_file = os.path.join(os.getcwd(), "config.json")
        self.app_settings = self.load_settings()
        self.current_lang = self.app_settings.get("language", "Spanish")
        if self.current_lang not in TRANSLATIONS:
            self.current_lang = "Spanish"
        self.log_font_size = self.app_settings.get("log_font_size", 12)
        QtUi.applyTheme(self.app_settings.get("theme", "light"), self.log_font_size / 12.0)

        self.script_running = False      # bloquea jugar/compilar/proyectos mientras corre un script
        self.restarting = False          # cierre por reinicio (cambio de proyecto): sin confirmacion
        self.restart_requested = False   # al cerrar, pedir a zxsgm-infinity.py que relance (cambio de proyecto)
        self.process = None
        self.editor = None               # pagina de editor abierta (None = log)
        self.docs_window = None          # ventana de la documentacion (Soporte > Docs)
        self.color_index = 0

        self.setWindowTitle(f"ZX Infini7y v{version}")
        icon = os.path.join(os.getcwd(), "ui/icon.ico")
        if os.path.exists(icon):
            self.setWindowIcon(QIcon(icon))
        self.resize(1150, 780)

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self.create_menu_bar())
        root.addWidget(self.create_top_header())

        main = QHBoxLayout()
        main.setContentsMargins(10, 10, 10, 10)
        main.setSpacing(10)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.create_log_page())
        main.addWidget(self.stack, 1)
        root.addLayout(main, 1)
        # panel izquierdo: flota sobre el contenido (que ocupa todo el ancho); se abre con el boton
        # del menu superior y se oculta al elegir una opcion o pulsar fuera
        self.side_panel = self.create_side_panel()
        self.side_panel.setParent(central)
        self.side_panel.setProperty("floating", True)   # pegado al borde izquierdo: sin redondear a la izquierda
        shadow = QGraphicsDropShadowEffect(self.side_panel)
        shadow.setBlurRadius(24)
        shadow.setOffset(4, 0)
        shadow.setColor(QColor(0, 0, 0, 140))
        self.side_panel.setGraphicsEffect(shadow)
        self.side_panel.hide()
        self.side_panel_filter = SidePanelFilter(self)
        QApplication.instance().installEventFilter(self.side_panel_filter)

        self.konami = KonamiFilter(self)
        QApplication.instance().installEventFilter(self.konami)

        self.update_ui_texts()
        self.show_help_info()
        QTimer.singleShot(0, self.startup_dialogs)  # con la ventana ya visible

        # avisa de cambios sin compilar: revisa las fechas de los ficheros cada pocos segundos
        self.build_check_timer = QTimer(self)
        self.build_check_timer.timeout.connect(self.on_build_check)
        self.build_check_timer.start(self.check_interval_ms())

    # ------------------------------------------------------------------ construccion
    def texts(self):
        return TRANSLATIONS[self.current_lang]

    def create_top_header(self):
        header = QFrame()
        header.setObjectName("topHeader")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(16, 6, 16, 6)
        # proyecto y, debajo, la ultima compilacion correcta (fecha, memoria y si hay cambios sin compilar)
        info = QVBoxLayout()
        info.setSpacing(0)
        name_row = QHBoxLayout()
        name_row.setSpacing(6)
        self.project_caption_label = QtUi.label("", "muted")
        self.project_name_label = QtUi.label("", "project")
        self.refresh_project_version()
        name_row.addWidget(self.project_caption_label)
        name_row.addWidget(self.project_name_label)
        name_row.addStretch(1)
        info.addLayout(name_row)
        self.build_info_label = QtUi.label("", "muted")
        self.build_info_label.setTextFormat(Qt.TextFormat.RichText)
        self.build_info_label.setMinimumWidth(1)    # en ventanas estrechas se recorta: no obliga a ensanchar la ventana
        info.addWidget(self.build_info_label)
        layout.addLayout(info)
        layout.addStretch(1)
        # accesos directos junto al logo (las mismas paginas que en el panel izquierdo)
        self.header_buttons = []        # (boton, clave de traduccion)
        shortcuts = QVBoxLayout()       # uno encima del otro
        shortcuts.setSpacing(4)
        for key, command in (("game_attributes", self.open_game_attributes_editor), ("map_editor", self.open_map_editor)):
            btn = QtUi.button("", "toggle", lambda k=key, c=command: self.nav_action(k, c, False))   # toggle: mas bajo
            shortcuts.addWidget(btn)
            self.header_buttons.append((btn, key))
        layout.addLayout(shortcuts)
        layout.addSpacing(10)
        logo = QLabel()
        logo_path = os.path.join(os.getcwd(), "ui/infinity_logo.png")
        pixmap = QPixmap(logo_path)
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToWidth(150, Qt.TransformationMode.SmoothTransformation))
        else:
            logo.setText("ZX INFINI7Y")
            logo.setProperty("role", "project")
        layout.addWidget(logo)
        return header

    def create_menu_bar(self):
        bar = QFrame()
        bar.setObjectName("menuBar")
        self.menu_bar = bar
        layout = QHBoxLayout(bar)
        # margen izquierdo como el del panel (6): el icono de ☰ queda alineado con las entradas del panel
        layout.setContentsMargins(6, 2, 8, 2)
        layout.setSpacing(2)

        self.play_menu = QMenu(self)
        self.play_menu.aboutToShow.connect(self.fill_play_menu)
        self.project_menu = QMenu(self)
        self.project_menu.aboutToShow.connect(self.fill_project_menu)
        self.support_menu = QMenu(self)
        self.support_menu.aboutToShow.connect(self.fill_support_menu)
        self.settings_menu = QMenu(self)
        self.settings_menu.aboutToShow.connect(self.fill_settings_menu)

        # ≡ y no ☰: ☰ sale de otra fuente mas alta y el boton quedaba mayor que los demas
        self.nav_toggle_button = QtUi.button("≡", "menu", self.toggle_side_panel)
        self.nav_toggle_button.setCheckable(True)   # marcado mientras el panel esta abierto
        layout.addWidget(self.nav_toggle_button)

        self.play_button = self.menu_button(self.play_menu)
        self.project_button = self.menu_button(self.project_menu)
        self.support_button = self.menu_button(self.support_menu)
        self.settings_button = self.menu_button(self.settings_menu)
        self.docs_button = self.menu_button(None)
        self.docs_button.clicked.connect(self.open_docs)
        for btn in (self.project_button, self.play_button, self.support_button, self.settings_button):
            layout.addWidget(btn)
        layout.addStretch(1)
        self.donate_button = QtUi.button("", "donate", lambda: webbrowser.open(DONATE_URL))
        self.exit_button = QtUi.button("", "menu", self.close)
        layout.addWidget(self.docs_button)
        layout.addWidget(self.donate_button)
        layout.addWidget(self.exit_button)
        return bar

    def menu_button(self, menu):
        btn = QPushButton()
        btn.setProperty("kind", "menu")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        if menu is not None:
            btn.setMenu(menu)
        return btn

    def toggle_side_panel(self):
        if self.side_panel.isVisible():
            self.hide_side_panel()
        else:
            self.place_side_panel()
            self.side_panel.show()
            self.side_panel.raise_()
            self.nav_toggle_button.setChecked(True)

    def hide_side_panel(self):
        self.side_panel.hide()
        self.nav_toggle_button.setChecked(False)

    def place_side_panel(self):
        """El panel ocupa todo el alto bajo el menu superior (tapa tambien la cabecera del proyecto)."""
        top = self.menu_bar.geometry().bottom() + 1
        self.side_panel.setGeometry(0, top, self.side_panel.width(), self.centralWidget().height() - top)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "side_panel") and self.side_panel.isVisible():
            self.place_side_panel()

    def create_side_panel(self):
        """Panel izquierdo flotante: Consola, opciones de juego, herramientas y Memoria (abajo)."""
        panel = QFrame()
        panel.setObjectName("sidePanel")
        panel.setFixedWidth(250)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(6, 8, 6, 8)
        layout.setSpacing(1)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = {}      # clave -> boton (para marcar la pagina abierta)
        self.nav_labels = []       # (widget, clave de seccion) con icono
        self.nav_texts = []        # (boton, clave de traduccion)

        def navButton(key, kind, command, locked=False):
            btn = QtUi.button("", kind)
            btn.setCheckable(kind != "navHeader" or key == "memory")
            btn.clicked.connect(lambda _c=False: self.nav_action(key, command, locked))
            self.nav_group.addButton(btn)
            self.nav_buttons[key] = btn
            layout.addWidget(btn)
            return btn

        sections = [
            ("console", [
                ("console_main", self.show_log, False),
                ("console_map", self.open_map_txt, False),
            ]),
            ("game_config", [
                ("game_attributes", self.open_game_attributes_editor, False),
                ("edit_texts", self.open_text_editor, False),
                ("console_mode", self.open_keys_editor, False),
                ("cover_editor", self.open_cover_editor, False),
            ]),
            ("tools", [
                ("__external__", None, False),          # herramientas externas (Tiled...), configurables
                ("graphics_manager", self.open_graphics_manager, False),
                ("sounds_manager", self.open_sounds_manager, False),
                ("screens_manager", self.open_screens_manager, True),
                ("reload_fonts", self.open_fonts, True),
                ("jump_editor", self.open_jump_editor, False),
                ("map_editor", self.open_map_editor, False),
            ]),
            ("layout", [
                ("hud_editor", self.open_hud_editor, False),
                ("title_editor", self.open_title_editor, False),
                ("redefine_editor", self.open_redefine_editor, False),
                ("gamemap_editor", self.open_gamemap_editor, False),
            ]),
        ]
        for index, (section, items) in enumerate(sections):
            if index:
                layout.addSpacing(10)
            header = QtUi.label("", "heading")
            header.setContentsMargins(12, 0, 0, 2)   # alineado con el texto de las entradas (padding 12)
            layout.addWidget(header)
            self.nav_labels.append((header, section))
            for key, command, locked in items:
                if key == "__external__":
                    container = QWidget()
                    self.external_tools_layout = QVBoxLayout(container)
                    self.external_tools_layout.setContentsMargins(0, 0, 0, 0)
                    self.external_tools_layout.setSpacing(1)
                    layout.addWidget(container)
                    continue
                self.nav_texts.append((navButton(key, "nav", command, locked), key))
        self.refresh_external_tools()
        layout.addStretch(1)
        self.nav_labels.append((navButton("memory", "navHeader", self.open_memory_charts), "memory"))
        return panel

    def refresh_external_tools(self):
        """Botones de las herramientas externas (no son paginas: lanzan el programa y no se quedan marcados)."""
        from builder.ExternalTools import menuTools
        while self.external_tools_layout.count():
            widget = self.external_tools_layout.takeAt(0).widget()
            if widget:
                widget.deleteLater()
        # los editores de graficos y de sonido no salen aqui: se usan desde Graficos, Pantallas y Sonidos
        for tool in menuTools(self.app_settings):
            btn = QtUi.button(tool["title"], "nav", lambda t=tool: self.run_external_tool(t))
            btn.setToolTip(tool["command"])
            self.external_tools_layout.addWidget(btn)

    def run_external_tool(self, tool):
        from builder.ExternalTools import appLogger, runTool
        self.hide_side_panel()
        try:
            runTool(tool, log=appLogger(self))
        except OSError as e:
            QtUi.error(self, "Error", f"{tool['title']}:\n{e}")
            return
        self.set_status(f"Executed {tool['title']}")

    def nav_action(self, key, command, locked):
        if locked and self.script_running:
            self.mark_nav(self.current_nav)
            return
        self.hide_side_panel()
        command()

    def mark_nav(self, key):
        self.current_nav = key
        btn = self.nav_buttons.get(key)
        if btn and btn.isCheckable():
            btn.setChecked(True)
        else:
            # pagina abierta desde un menu (no esta en el panel): no se marca ninguna entrada
            self.nav_group.setExclusive(False)
            checked = self.nav_group.checkedButton()
            if checked:
                checked.setChecked(False)
            self.nav_group.setExclusive(True)

    def create_log_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        header = QFrame()
        header.setObjectName("card")
        row = QHBoxLayout(header)
        row.setContentsMargins(12, 8, 12, 8)
        self.status_label = QtUi.label("")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.progress_bar.hide()
        # acciones rapidas: ocupan el sitio de la barra de progreso mientras no corre ningun script
        self.quick_actions = QWidget()
        actions = QHBoxLayout(self.quick_actions)
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(6)
        actions.addStretch(1)
        self.quick_buttons = []
        for key, kind, command in (("build_game", "primary", lambda: self.run_script("make-game")),
                                   ("play_normal", None, lambda: self.open_game_variant("normal"))):
            btn = QtUi.button(self.texts().get(key, key), kind, command)
            actions.addWidget(btn)
            self.quick_buttons.append((btn, key))
        self.quick_emulator_button = QtUi.button(self.texts().get("run_emulator", "Run in emulator"), None, self.run_emulator)
        self.quick_emulator_button.setVisible(False)
        actions.addWidget(self.quick_emulator_button)
        self.quick_buttons.append((self.quick_emulator_button, "run_emulator"))
        row.addWidget(self.status_label)
        row.addSpacing(20)
        row.addWidget(self.progress_bar, 1)
        row.addWidget(self.quick_actions, 1)
        layout.addWidget(header)
        self.output_text = LogView()
        self.output_text.setObjectName("log")
        self.output_text.setReadOnly(True)
        self.output_text.setFont(QtUi.monoFont(self.log_font_size * 0.85))
        layout.addWidget(self.output_text, 1)
        self.current_nav = "console_main"
        return page

    # ------------------------------------------------------------------ ajustes
    def load_settings(self):
        try:
            with open(self.settings_file, "r") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {"theme": "light"}

    def save_settings(self):
        try:
            with open(self.settings_file, "w") as f:
                json.dump(self.app_settings, f)
        except OSError as e:
            print(f"Error al guardar ajustes: {e}")

    def change_appearance_mode(self, theme):
        self.app_settings["theme"] = theme
        QtUi.applyTheme(theme, self.log_font_size / 12.0)
        self.save_settings()
        self.update_build_info()

    # ------------------------------------------------------------------ ultima compilacion
    def last_build(self):
        """Datos de la ultima compilacion correcta del proyecto activo (guardados en config.json).
        Si no hay pero existe el .tap (compilado fuera del launcher), se toma su fecha y, si map.txt
        es de esa misma compilacion, la huella de memoria."""
        build = self.app_settings.get("builds", {}).get(PROJECT_NAME)
        if build:
            return build
        tap = os.path.join(DIST_FOLDER, getMapGameFileName() + ".tap")
        if not os.path.exists(tap):
            return None
        build = {"time": os.path.getmtime(tap)}
        map_file = os.path.join("output", "map.txt")
        try:
            if abs(os.path.getmtime(map_file) - build["time"]) < 300:
                with open(map_file, "r", encoding="utf-8", errors="replace") as f:
                    lines = [line for line in f.read().splitlines() if ":" in line]
                build["end"] = lines[-1].split(":")[0].strip().upper()
                build["free"] = 0xC000 - int(build["end"], 16)
        except (OSError, IndexError, ValueError):
            pass
        return build

    def save_last_build(self):
        """Tras compilar bien: fecha y huella de memoria (fin del programa en map.txt). Guarda tambien la
        huella anterior (la ultima distinta: si se compila igual, se sigue viendo el ultimo cambio)."""
        data = {"time": time.time()}
        previous = self.app_settings.get("builds", {}).get(PROJECT_NAME) or {}
        try:
            with open(os.path.join("output", "map.txt"), "r", encoding="utf-8", errors="replace") as f:
                lines = [line for line in f.read().splitlines() if ":" in line]
            address = lines[-1].split(":")[0].strip().upper()
            data["end"] = address
            data["free"] = 0xC000 - int(address, 16)
        except (OSError, IndexError, ValueError):
            pass
        if "end" in data and previous.get("end") and previous["end"] != data["end"]:
            data["prev_end"] = previous["end"]
        elif "end" in data and previous.get("prev_end"):
            data["prev_end"] = previous["prev_end"]
        self.app_settings.setdefault("builds", {})[PROJECT_NAME] = data
        self.save_settings()
        self.update_build_info()

    @staticmethod
    def newest_source_time():
        """Fecha del fichero mas reciente que influye en el juego: el proyecto (menos dist) y el motor."""
        newest = 0.0
        roots = [(os.path.join("..", "projects", PROJECT_NAME), {"dist"}), ("targets/zx128/boriel", set()), ("bin", set())]
        for root, skip in roots:
            for folder, dirs, files in os.walk(root):
                dirs[:] = [d for d in dirs if d not in skip and not d.startswith(".")]
                for name in files:
                    try:
                        newest = max(newest, os.path.getmtime(os.path.join(folder, name)))
                    except OSError:
                        pass
        return newest

    @staticmethod
    def newest_asset_time(extension):
        """Fecha del fichero mas reciente del proyecto con esa extension (.zxp de graficos, .pt3 de musicas)."""
        newest = 0.0
        root = os.path.join("..", "projects", PROJECT_NAME)
        for folder, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d != "dist" and not d.startswith(".")]
            for name in files:
                if name.lower().endswith(extension):
                    try:
                        newest = max(newest, os.path.getmtime(os.path.join(folder, name)))
                    except OSError:
                        pass
        return newest

    def on_build_check(self):
        self.check_asset_changes("graphics", ".zxp", "make-graphics")
        self.check_asset_changes("music", ".pt3", "make-music")
        self.update_build_info()

    def check_asset_changes(self, key, extension, script):
        """Si cambia un grafico (.zxp) o una musica (.pt3) del proyecto, los compila (make-graphics /
        make-music) sin esperar a pulsar nada y sin salir de la pagina abierta (p. ej. el editor de graficos
        tras guardar un .zxp). La primera vez de cada proyecto solo guarda la fecha actual.
        Se marca antes de lanzarlo: si falla, no se reintenta hasta que vuelva a cambiar."""
        if self.script_running:
            return
        newest = self.newest_asset_time(extension)
        seen = self.app_settings.setdefault(key, {})
        if PROJECT_NAME not in seen:
            seen[PROJECT_NAME] = newest
            self.save_settings()
            return
        if newest > seen[PROJECT_NAME]:
            seen[PROJECT_NAME] = newest
            self.save_settings()
            self.run_script(script, stay=True)

    def refresh_project_version(self):
        """Nombre del proyecto, su plataforma, version semver y numero de compilacion."""
        texts = self.texts()
        version = formatSemver(getProjectVersion(PROJECT_NAME))
        build = getProjectBuild(PROJECT_NAME)
        platform = platformName(getProjectPlatform(gameAttributesFile()))
        self.project_name_label.setText(
            f"{PROJECT_NAME}  [{platform}]  v{version} · {texts.get('project_build_label', 'build')} {build}")
        if hasattr(self, "quick_emulator_button"):
            self.update_emulator_buttons()

    def update_emulator_buttons(self):
        # boton de emulador: en proyectos Next y 128K, activo si su herramienta (Herramientas externas) tiene comando
        platform = emulatorPlatform()
        tool = emulatorTool(self.app_settings, platform) if platform else None
        ready = tool is not None and bool(tool["command"].strip())
        self.quick_emulator_button.setVisible(platform is not None)
        self.quick_emulator_button.setEnabled(ready)
        # las variantes de juego de 128K no existen en Next ni en macOS (sin Spectral): se ocultan
        for btn, key in getattr(self, "quick_buttons", []):
            if key == "play_normal":
                btn.setVisible(not isNextProject() and SPECTRAL_HOST)

    def run_emulator(self, suffix=None):
        """Abre el juego en el emulador de la plataforma. suffix: otro fichero de dist (".tzx", "-turbo.tzx")."""
        platform = emulatorPlatform()
        tool = emulatorTool(self.app_settings, platform) if platform else None
        if tool is None:
            QtUi.error(self, "Error", self.texts().get("run_emulator_none", "Configura el emulador en Herramientas externas."))
            return
        # Next abre el .nex y 128K el .z80 que genera el build
        name = getProjectFileName() + (suffix or (".nex" if platform == "next" else ".z80"))
        gameFile = os.path.join(os.getcwd(), DIST_FOLDER, name)
        if not os.path.exists(gameFile):
            QtUi.error(self, "Error", self.texts().get("run_emulator_missing", "No game file built yet."))
            return
        try:
            runTool(tool, file=gameFile, log=appLogger(self))
        except OSError as e:
            QtUi.error(self, "Error", f"{tool['title']}:\n{e}")
            return
        self.set_status(f"Executed {name}")

    def update_build_info(self):
        # la compilacion sube al terminar el build, asi que el banner se actualiza aqui
        self.refresh_project_version()
        if self.script_running:
            return
        texts = self.texts()
        colors = QtUi.colors()
        build = self.last_build()
        if not build:
            self.build_info_label.setText(f"<span style='color:{colors['warn']}'>⚠ {texts.get('never_built', 'Not built yet')}</span>")
            return
        parts = [texts.get("last_build", "Last build") + ": " +
                 time.strftime("%d/%m/%Y %H:%M", time.localtime(build["time"]))]
        if "end" in build:
            free = build["free"]
            color = colors["ok"] if free >= 0 else colors["error"]
            memoryText = (f"{texts.get('memory_label', 'Memory')}: ${build['end']} "
                          f"(<span style='color:{color}'>{texts.get('memory_free', '{free} bytes free').format(free=free)}</span>")
            if build.get("prev_end"):
                # la compilacion actual respecto a la anterior: menos memoria usada en verde, mas en rojo
                try:
                    diff = int(build["end"], 16) - int(build["prev_end"], 16)
                except ValueError:
                    diff = 0
                diffColor = colors["ok"] if diff < 0 else colors["error"]
                diffText = (texts.get("memory_less", "{bytes} bytes less than before (${prev})") if diff < 0
                            else texts.get("memory_more", "{bytes} bytes more than before (${prev})")).format(bytes=abs(diff), prev=build["prev_end"])
                memoryText += f", <span style='color:{diffColor}'>{diffText}</span>"
            parts.append(memoryText + ")")
        if self.newest_source_time() > build["time"]:
            parts.append(f"<span style='color:{colors['warn']}'>⚠ {texts.get('build_needed', 'Changes not built')}</span>")
        else:
            parts.append(f"<span style='color:{colors['ok']}'>✔ {texts.get('build_up_to_date', 'Up to date')}</span>")
        self.build_info_label.setText(" · ".join(parts))

    def change_language(self, lang):
        self.current_lang = lang
        self.app_settings["language"] = lang
        self.update_ui_texts()
        self.save_settings()

    def change_log_font_size(self, size):
        self.log_font_size = size
        self.app_settings["log_font_size"] = size
        QtUi.applyTheme(self.app_settings.get("theme", "light"), size / 12.0)
        self.output_text.setFont(QtUi.monoFont(size * 0.85))
        self.save_settings()

    def update_ui_texts(self):
        texts = self.texts()
        self.nav_toggle_button.setToolTip(texts.get("nav_toggle", "Show or hide the options panel"))
        for btn, key in ((self.play_button, "play"), (self.project_button, "project"), (self.support_button, "support")):
            icon, label_key = MENU_LABELS[key]
            btn.setText(f"{icon} {texts.get(label_key, key)}")
        self.settings_button.setText(f"⚙️ {texts.get('settings', 'Settings')}")
        self.docs_button.setText(f"📖 {texts.get('docs', 'Docs')}")
        self.donate_button.setText(texts.get("donate", "Donate"))
        self.update_emulator_buttons()  # al arrancar: el boton depende de la plataforma del proyecto
        self.exit_button.setText(texts.get("exit", "EXIT"))
        for widget, section in self.nav_labels:
            icon, label_key = MENU_LABELS[section]
            widget.setText(f"{icon} {texts.get(label_key, section)}")
        for btn, key in self.nav_texts:
            btn.setText(texts.get(key, key))
        for btn, key in self.quick_buttons + self.header_buttons:
            btn.setText(texts.get(key, key))
        self.project_caption_label.setText(texts.get("current_project", "Project") + ":")
        self.update_build_info()
        if not self.script_running:
            self.restore_status_label()

    # ------------------------------------------------------------------ menus
    def add_action(self, menu, text, callback, enabled=True, checked=None):
        action = QAction(text, menu)
        action.setEnabled(enabled)
        if checked is not None:
            action.setCheckable(True)
            action.setChecked(checked)
        action.triggered.connect(lambda _c=False: callback())
        menu.addAction(action)
        return action

    def fill_play_menu(self):
        """Jugar y compilar (se rehace al abrirlo)."""
        menu = self.play_menu
        menu.clear()
        texts = self.texts()
        free = not self.script_running
        # las variantes de juego son solo de ZX 128K con Spectral: en Next y en macOS no se muestran
        if not isNextProject() and SPECTRAL_HOST:
            self.add_action(menu, texts.get("play_normal", "Play Normal"), lambda: self.open_game_variant("normal"), free)
            self.add_action(menu, texts.get("play_rf", "Play RF"), lambda: self.open_game_variant("rf"), free)
            if platform.system() == "Linux":  # SpectralExp solo existe para Linux
                self.add_action(menu, texts.get("play_experimental", "Play Experimental"),
                                lambda: self.open_game_variant("experimental"), free)
        menu.addSeparator()
        self.add_action(menu, texts.get("build_game", "Build Game"), lambda: self.run_script("make-game"), free)
        self.add_action(menu, texts.get("build_verbose", "Build Verbose"),
                        lambda: self.run_script("make-game", ["--verbose"]), free)
        self.add_action(menu, texts.get("build_graphics", "Build Graphics"), lambda: self.run_script("make-graphics"), free)
        self.add_action(menu, texts.get("build_music", "Build Music"), lambda: self.run_script("make-music"), free)
        if not isNextProject():
            self.add_action(menu, texts.get("build_tzx", "Build TZX"), self.build_tzx, free)
        if emulatorPlatform():
            menu.addSeparator()
            tool = emulatorTool(self.app_settings, emulatorPlatform())
            ready = tool is not None and bool(tool["command"].strip())
            self.add_action(menu, texts.get("run_emulator", "Run in emulator"), self.run_emulator, ready)
            if emulatorPlatform() == "zx128":
                # los TZX solo si se han generado (Compilar TZX)
                for suffix, key, label in ((".tzx", "run_emulator_tzx", "Run TZX in emulator"),
                                           ("-turbo.tzx", "run_emulator_tzx_turbo", "Run turbo TZX in emulator"),
                                           ("-turbo-experimental.tzx", "run_emulator_tzx_experimental",
                                            "Run experimental turbo TZX in emulator")):
                    built = os.path.exists(os.path.join(DIST_FOLDER, getProjectFileName() + suffix))
                    self.add_action(menu, texts.get(key, label), lambda s=suffix: self.run_emulator(s), ready and built)

    def build_tzx(self):
        """Compilar TZX: avisa (compilacion completa mas los TZX) y pregunta si llevan pantalla de carga y si
        se hacen tambien los turbo. La eleccion se recuerda para la proxima vez."""
        texts = self.texts()
        dialog = QDialog(self)
        dialog.setWindowTitle(texts.get("build_tzx", "Build TZX"))
        layout = QVBoxLayout(dialog)
        info = QLabel(texts.get("build_tzx_confirm", ""))
        info.setWordWrap(True)
        layout.addWidget(info)
        screen = QCheckBox(texts.get("build_tzx_screen", "Loading screen"))
        screen.setChecked(self.app_settings.get("tzx_screen", True))
        turbo = QCheckBox(texts.get("build_tzx_turbo", "Turbo TZX files"))
        turbo.setChecked(self.app_settings.get("tzx_turbo", True))
        layout.addWidget(screen)
        layout.addWidget(turbo)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.setMinimumWidth(460)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.app_settings["tzx_screen"] = screen.isChecked()
        self.app_settings["tzx_turbo"] = turbo.isChecked()
        self.save_settings()
        args = ["--tzx"] + ([] if screen.isChecked() else ["--tzx-no-screen"]) + \
               ([] if turbo.isChecked() else ["--tzx-no-turbo"])
        self.run_script("make-game", args)

    def fill_project_menu(self):
        """Proyectos, versiones y versiones cerradas, separados por divisores (se rehace al abrirlo)."""
        menu = self.project_menu
        menu.clear()
        texts = self.texts()
        free = not self.script_running
        projects = menu.addMenu(texts.get("menu_projects", "Projects"))
        for name in listProjects():
            label = f"{name}  [{platformName(getProjectPlatform(gameAttributesFile(name)))}]"
            self.add_action(projects, label, lambda n=name: self.switch_project(n, ask=True), free, checked=(name == PROJECT_NAME))
        self.add_action(menu, texts.get("project_new", "New project..."), self.new_project, free)
        self.add_action(menu, texts.get("project_clone", "Clone current project..."), self.clone_current_project, free)
        version = formatSemver(getProjectVersion(PROJECT_NAME))
        build = getProjectBuild(PROJECT_NAME)
        self.add_action(menu, texts.get("project_version_info", "Version {version} (build {build})").format(
            version=version, build=build), lambda: None, False)
        self.add_action(menu, texts.get("project_set_version", "Set version ({version})...").format(version=version),
                        self.set_current_version, free)
        self.add_action(menu, texts.get("project_close_version", "Close version (v{version})...").format(
            version=version), self.close_current_version, free)
        backups = menu.addMenu(texts.get("project_backups", "Closed versions"))
        backupNames = listBackups(PROJECT_NAME)
        if not backupNames:
            self.add_action(backups, texts.get("project_backups_none", "(none)"), lambda: None, False)
        for snapshot in backupNames:
            self.add_action(backups, snapshot, lambda s=snapshot: self.clone_backup(s), free)
        builds = menu.addMenu(texts.get("project_builds", "Saved builds"))
        buildNumbers = listBuildParameters(PROJECT_NAME)
        if not buildNumbers:
            self.add_action(builds, texts.get("project_backups_none", "(none)"), lambda: None, False)
        for number in buildNumbers:
            entry = builds.addMenu(f"build {number}")
            self.add_action(entry, texts.get("project_build_restore", "Restore"), lambda n=number: self.restore_build(n), free)
            self.add_action(entry, texts.get("project_build_delete", "Delete"), lambda n=number: self.delete_build(n), free)
        if buildNumbers:
            builds.addSeparator()
            self.add_action(builds, texts.get("project_builds_delete_all", "Delete all"), self.delete_all_builds, free)
        if PROJECT_NAME not in TEMPLATE_PROJECTS:
            self.add_action(menu, texts.get("project_delete", "Delete current project..."),
                            self.delete_current_project, free)
        menu.addSeparator()
        self.add_action(menu, texts.get("project_open_assets", "Open assets folder"), lambda: self.open_folder(ASSETS_FOLDER))
        self.add_action(menu, texts.get("project_open_dist", "Open dist folder"), lambda: self.open_folder(DIST_FOLDER))

    def open_folder(self, folder):
        """Abre una carpeta en el explorador de archivos del sistema."""
        path = os.path.abspath(folder)
        if not os.path.isdir(path) or not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
            QtUi.error(self, "Error", self.texts().get("open_folder_error", "Could not open the folder: {path}").format(path=path))

    def fill_support_menu(self):
        menu = self.support_menu
        menu.clear()
        texts = self.texts()
        self.add_action(menu, texts.get("quick_info", "Quick Info"), self.show_help_info)
        self.add_action(menu, texts.get("tips_menu", "Amikonsejos"), self.show_tips)
        for label, key, url in SUPPORT_LINKS:
            self.add_action(menu, texts.get(key, label), lambda u=url: webbrowser.open(u))

    def check_interval_ms(self):
        """Intervalo de validacion (cambios sin compilar y graficos) en milisegundos; por defecto 3 s."""
        seconds = self.app_settings.get("check_interval", 3)
        if not isinstance(seconds, int) or not 1 <= seconds <= 60:
            seconds = 3
        return seconds * 1000

    def change_check_interval(self, seconds):
        self.app_settings["check_interval"] = seconds
        self.build_check_timer.setInterval(self.check_interval_ms())
        self.save_settings()

    def ask_check_interval(self):
        texts = self.texts()
        seconds, ok = QInputDialog.getInt(self, texts.get("check_interval_title", "Validation interval"),
                                          texts.get("check_interval_label", "Seconds (1-60):"),
                                          self.check_interval_ms() // 1000, 1, 60)
        if ok:
            self.change_check_interval(seconds)

    def fill_settings_menu(self):
        menu = self.settings_menu
        menu.clear()
        languages = menu.addMenu("Language")
        group = QActionGroup(languages)
        for lang, label in (("Spanish", "🇪🇸 Spanish"), ("English", "🇬🇧 English")):
            group.addAction(self.add_action(languages, label, lambda l=lang: self.change_language(l),
                                            checked=(self.current_lang == lang)))
        menu.addSeparator()
        themes = menu.addMenu("Theme")
        group = QActionGroup(themes)
        theme = self.app_settings.get("theme", "light")
        for key, label in (("light", "☀️ Light"), ("dark", "🌙 Dark")):
            group.addAction(self.add_action(themes, label, lambda k=key: self.change_appearance_mode(k),
                                            checked=(theme == key)))
        menu.addSeparator()
        sizes = menu.addMenu("Font Size")
        group = QActionGroup(sizes)
        for size, label in ((12, "1x (Normal)"), (18, "1.5x (Large)")):
            group.addAction(self.add_action(sizes, label, lambda s=size: self.change_log_font_size(s),
                                            checked=(self.log_font_size == size)))
        menu.addSeparator()
        intervals = menu.addMenu(self.texts().get("check_interval", "Validation interval"))
        group = QActionGroup(intervals)
        current = self.check_interval_ms() // 1000
        for seconds in (1, 3, 5, 10):
            group.addAction(self.add_action(intervals, f"{seconds} s", lambda s=seconds: self.change_check_interval(s),
                                            checked=(current == seconds)))
        self.add_action(intervals, self.texts().get("check_interval_other", "Other…"), self.ask_check_interval)
        menu.addSeparator()
        self.add_action(menu, "🧰 " + self.texts().get("external_tools", "External tools…"), self.open_external_tools)
        from builder.BorielTools import BORIEL_PACKAGE_VERSION, borielPackage
        self.add_action(menu, "⬇️ " + self.texts().get("boriel_update", "Update Boriel ({version})…").format(
            version=BORIEL_PACKAGE_VERSION), self.update_boriel, bool(borielPackage()) and not self.script_running)

    # ------------------------------------------------------------------ paginas
    def show_page(self, widget, nav=None):
        """Muestra una pagina de editor en el area central (cierra la anterior si se puede)."""
        if self.editor is not None and self.editor is not widget:
            if hasattr(self.editor, "canLeave") and not self.editor.canLeave():
                self.mark_nav(self.current_nav)
                widget.deleteLater()
                return False
            self.stack.removeWidget(self.editor)
            self.editor.deleteLater()
        self.editor = widget
        self.stack.addWidget(widget)
        self.stack.setCurrentWidget(widget)
        if nav:
            self.mark_nav(nav)
        return True

    def show_log(self):
        """Vuelve al log (cerrando el editor abierto si no tiene cambios pendientes o se descartan)."""
        if self.editor is not None:
            if hasattr(self.editor, "canLeave") and not self.editor.canLeave():
                self.mark_nav(self.current_nav)
                return False
            self.stack.removeWidget(self.editor)
            self.editor.deleteLater()
            self.editor = None
        self.stack.setCurrentIndex(0)
        self.mark_nav("console_main")
        return True

    def open_map_txt(self):
        from builder.MapTxtView import MapTxtView
        self.show_page(MapTxtView(self), "console_map")

    def open_game_attributes_editor(self):
        from builder.GameAttributesEditor import GameAttributesEditor
        self.show_page(GameAttributesEditor(self), "game_attributes")

    def open_text_editor(self):
        from builder.TextsEditor import TextsEditor
        self.show_page(TextsEditor(self), "edit_texts")

    def open_keys_editor(self):
        from builder.KeysEditor import KeysEditor
        self.show_page(KeysEditor(self), "console_mode")

    def open_hud_editor(self):
        from builder.HudEditor import HudEditor
        self.show_page(HudEditor(self, kind="hud"), "hud_editor")

    def open_title_editor(self):
        from builder.HudEditor import HudEditor
        self.show_page(HudEditor(self, kind="title"), "title_editor")

    def open_redefine_editor(self):
        from builder.HudEditor import HudEditor
        self.show_page(HudEditor(self, kind="redefine"), "redefine_editor")

    def open_gamemap_editor(self):
        from builder.HudEditor import HudEditor
        self.show_page(HudEditor(self, kind="gamemap"), "gamemap_editor")

    def open_jump_editor(self):
        from builder.JumpEditor import JumpEditor
        self.show_page(JumpEditor(self), "jump_editor")

    def open_map_editor(self):
        from builder.MapEditor import MapEditor
        self.show_page(MapEditor(self), "map_editor")

    def open_external_tools(self):
        from builder.ExternalTools import ExternalToolsEditor
        self.show_page(ExternalToolsEditor(self), "external_tools")

    def open_graphics_manager(self):
        from builder.GraphicsManager import GraphicsManager
        self.show_page(GraphicsManager(self), "graphics_manager")

    def open_sounds_manager(self):
        from builder.SoundsManager import SoundsManager
        self.show_page(SoundsManager(self), "sounds_manager")

    def open_cover_editor(self):
        from builder.CoverEditor import CoverEditor
        self.show_page(CoverEditor(self), "cover_editor")

    def open_screens_manager(self):
        from builder.ScreensManager import ScreensManager
        self.show_page(ScreensManager(self), "screens_manager")

    def open_fonts(self):
        from builder.FontsList import FontsListPage
        self.show_page(FontsListPage(self), "reload_fonts")

    def open_docs(self):
        """La documentacion, en una ventana aparte (una sola: si ya esta abierta, se trae al frente)."""
        from builder.DocsView import DocsWindow
        if self.docs_window is None:
            self.docs_window = DocsWindow(self)
            self.docs_window.destroyed.connect(lambda: setattr(self, "docs_window", None))
            self.docs_window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.docs_window.show()
        self.docs_window.raise_()
        self.docs_window.activateWindow()

    def open_memory_charts(self):
        from builder.MemoryChartsView import MemoryChartsView
        self.show_page(MemoryChartsView(self), "memory")

    def show_image(self, path, title=None):
        if not os.path.exists(path):
            QtUi.error(self, "Error", f"Image not found: {path}")
            return
        ImageDialog(self, path, title).exec()

    # ------------------------------------------------------------------ log
    def append_log(self, text, color=None):
        cursor = self.output_text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        if color:
            fmt.setForeground(QColor(color))
        # las URLs se escriben como enlaces (LogView las abre con un clic)
        for i, part in enumerate(re.split(r"(https?://\S+)", text)):
            if i % 2:
                link = QTextCharFormat(fmt)
                link.setAnchor(True)
                link.setAnchorHref(part)
                link.setFontUnderline(True)
                cursor.insertText(part, link)
            elif part:
                cursor.insertText(part, fmt)
        self.output_text.setTextCursor(cursor)
        self.output_text.ensureCursorVisible()

    def log_write(self, text):
        """Escribe en el log sin cambiar de pagina (un editor puede seguir abierto)."""
        self.append_log(text)

    def log_write_color(self, text, color):
        self.append_log(text, color)

    def log_clear(self):
        self.output_text.clear()

    def printBanner(self):
        self.log_write("\n")
        try:
            banner = pyfiglet.figlet_format("ZX Infini7y", font="ansi_shadow").rstrip("\n")
            light = self.app_settings.get("theme", "light") == "light"
            for i, line in enumerate(banner.split("\n")):
                color = ZX_COLORS[i % len(ZX_COLORS)]
                if light and color in ("#FFFFFF", "#FFFF00", "#00FFFF"):
                    color = {"#FFFFFF": "#555555", "#FFFF00": "#b08800", "#00FFFF": "#008888"}[color]
                self.log_write_color(line + "\n", color)
        except Exception:
            self.log_write("····::::: ZX Infini7y :::::····\n")

    def project_info_rows(self):
        """Datos del proyecto activo: nombre y version, maquina, nombre e idioma del juego, modo de juego y vista."""
        from builder.GameAttributes import getGameAttribute
        from builder.helper import MAPS_FILE
        from builder.MapProperties import gameModeFrom
        texts = self.texts()
        attribute = lambda name, default: getGameAttribute(name, default, MAPS_FILE)
        mode = gameModeFrom({key: attribute(key, None) for key in ("gameMode", "arcadeMode", "levelsMode")
                             if attribute(key, None) is not None})
        view = str(attribute("gameView", "side"))
        return [
            (texts.get("info_project", "Project"), f"{PROJECT_NAME}  v{formatSemver(getProjectVersion(PROJECT_NAME))} "
                                                   f"({texts.get('project_build_label', 'build')} {getProjectBuild(PROJECT_NAME)})"),
            (texts.get("info_machine", "Machine"), platformName(getProjectPlatform(gameAttributesFile()))),
            (texts.get("info_game_name", "Game name"), str(attribute("gameName", ""))),
            (texts.get("info_language", "Language"), str(attribute("gameLanguage", "en"))),
            (texts.get("info_mode", "Game mode"), texts.get("info_mode_" + mode, mode)),
            (texts.get("info_view", "View"), texts.get("info_view_" + view, view)),
        ]

    def log_rows(self, rows):
        width = max(len(name) for name, _ in rows)
        for name, value in rows:
            self.log_write(f"{name.ljust(width)} : {value}\n")

    def log_heading(self, text, gap=True):
        light = self.app_settings.get("theme", "light") == "light"
        self.log_write_color(("\n" if gap else "") + f"{text}\n", "#0000D7" if light else "#00D7D7")

    def show_help_info(self):
        """Info rapida: logo, motor y version, lo que hay en los menus y el panel izquierdo
        (de ui/quick_info_<idioma>.txt) y, al final, los datos del juego."""
        from builder.BorielTools import borielVersion
        texts = self.texts()
        self.show_log()
        self.log_clear()
        self.printBanner()
        self.log_heading(texts.get("quick_engine", "Engine and version"), gap=False)
        self.log_rows([(texts.get("quick_engine_name", "Engine"), f"ZX Infini7y {version}"),
                       (texts.get("quick_author", "Author"), "Amikosoft"),
                       (texts.get("quick_compiler", "Compiler"), borielVersion() or texts.get("quick_compiler_missing", "not found"))])
        suffix = "_es" if self.current_lang == "Spanish" else "_en"
        info_path = os.path.join(os.getcwd(), f"ui/quick_info{suffix}.txt")
        if not os.path.exists(info_path):
            info_path = os.path.join(os.getcwd(), "ui/quick_info.txt")
        try:
            with open(info_path, "r", encoding="utf-8") as f:
                for line in f.read().splitlines():
                    # las lineas "# titulo" son encabezados de seccion
                    if line.startswith("# "):
                        self.log_heading(line[2:])
                    else:
                        self.log_write(line + "\n")
        except OSError:
            pass
        self.log_heading(texts.get("quick_game", "Game data"))
        self.log_rows(self.project_info_rows())

    def startup_dialogs(self):
        """Al arrancar: aviso de Boriel si falta y, despues (o al terminar de instalarlo), el consejo del dia."""
        tips = self.show_tips if self.app_settings.get("show_tips", True) else None
        if self.check_boriel(tips) or getattr(self, "boriel_installer", None) is None:
            if tips:
                tips()

    def show_tips(self):
        from builder.TipsDialog import TipsDialog
        TipsDialog(self).show()

    def check_boriel(self, on_ready=None):
        """Boriel no va con el motor: si no esta en boriel_dist/<sistema>/ (o es anterior a la minima), avisa y
        ofrece descargarlo e instalarlo o abrir la pagina de descargas. Devuelve si se puede compilar ya;
        on_ready: lo que se hace al terminar de instalarlo (p. ej. la compilacion que lo pidio)."""
        from builder.BorielTools import (BORIEL_DOWNLOADS, BORIEL_PACKAGE_VERSION, borielFolder, borielMinVersion,
                                         borielPackage, borielProblem, borielVersionNumber)
        problem = borielProblem()
        if not problem:
            return True
        texts = self.texts()
        text = texts.get("boriel_" + problem, "Boriel: {folder}").format(
            folder=borielFolder(), version=borielVersionNumber(), min=borielMinVersion())
        if platform.system() == "Darwin":
            text += "\n\n" + texts.get("boriel_macos_python", "")
        box = QMessageBox(QMessageBox.Icon.Warning, texts.get("boriel_title", "Boriel ZX Basic"), text,
                          QMessageBox.StandardButton.NoButton, self)
        install = box.addButton(texts.get("boriel_install", "Download and install {version}").format(
                                    version=BORIEL_PACKAGE_VERSION),
                                QMessageBox.ButtonRole.AcceptRole) if borielPackage() else None
        page = box.addButton(texts.get("boriel_page", "Open downloads page"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(texts.get("boriel_cancel", "Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(install or page)
        box.exec()
        if install is not None and box.clickedButton() is install:
            self.install_boriel(on_ready)
        elif box.clickedButton() is page:
            webbrowser.open(BORIEL_DOWNLOADS)
        return False

    def update_boriel(self):
        """Configuracion > Actualizar Boriel: reinstala la version BORIEL_PACKAGE_VERSION aunque ya haya una."""
        from builder.BorielTools import BORIEL_PACKAGE_VERSION, borielFolder, borielVersion
        texts = self.texts()
        text = texts.get("boriel_update_confirm", "{current} → {version}").format(
            current=borielVersion() or texts.get("boriel_none", "-"), version=BORIEL_PACKAGE_VERSION,
            folder=borielFolder())
        if platform.system() == "Darwin":
            text += "\n\n" + texts.get("boriel_macos_python", "")
        if QtUi.confirm(self, texts.get("boriel_title", "Boriel ZX Basic"), text):
            self.install_boriel()

    def install_boriel(self, on_ready=None):
        """Descarga e instala Boriel con una ventana de progreso; al terminar bien, on_ready()."""
        from builder.BorielTools import (BORIEL_DOWNLOADS, BORIEL_PACKAGE_VERSION, borielFolder, borielPackage,
                                         borielVersion)
        texts = self.texts()
        dialog = QProgressDialog(texts.get("boriel_downloading", "Downloading {version}: {url}").format(
            version=BORIEL_PACKAGE_VERSION, url=borielPackage()),
                                 None, 0, 0, self)
        dialog.setWindowTitle(texts.get("boriel_title", "Boriel ZX Basic"))
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        dialog.setMinimumDuration(0)
        dialog.setMinimumWidth(480)
        dialog.setAutoClose(False)   # si no, se cierra al llegar la descarga al 100% y no se ve la descompresion
        dialog.setAutoReset(False)
        self.boriel_installer = BorielInstaller(self)

        def progress(done, total):
            if done < 0:
                dialog.setLabelText(texts.get("boriel_unpacking", "Unpacking {version}...").format(
                    version=BORIEL_PACKAGE_VERSION))
                dialog.setRange(0, 0)
                return
            dialog.setMaximum(total // 1024 if total else 0)
            dialog.setValue(done // 1024)

        def finished(problem, error):
            dialog.close()
            self.boriel_installer = None
            if error or problem:
                message = texts.get("boriel_install_error", "Could not install Boriel:\n{error}").format(
                    error=error or texts.get("boriel_" + problem, problem).split("\n\n")[0].format(
                        folder=borielFolder(), version="?", min=""))
                if QtUi.confirm(self, texts.get("boriel_title", "Boriel ZX Basic"), message, warn=True):
                    webbrowser.open(BORIEL_DOWNLOADS)
                return
            self.log_write(texts.get("boriel_installed", "Installed {version} in {folder}").format(
                version=borielVersion(), folder=borielFolder()) + "\n")
            self.set_status(texts.get("boriel_installed", "").format(version=borielVersion(), folder=borielFolder()),
                            temporary=True)
            if on_ready:
                on_ready()

        self.boriel_installer.progress.connect(progress)
        self.boriel_installer.done.connect(finished)
        self.boriel_installer.start()
        dialog.show()

    def set_status(self, text, role="muted", temporary=False):
        self.status_label.setText(text)
        QtUi.setRole(self.status_label, role)
        if temporary:
            QTimer.singleShot(3000, self.restore_status_label)

    def restore_status_label(self):
        self.set_status(self.texts().get("welcome", "Welcome"), None)

    # ------------------------------------------------------------------ scripts
    def run_script(self, script_name, extra_args=None, stay=False):
        """Lanza scripts/<nombre>.sh (.ps1 en Windows), o en la version compilada zxinfinity, y vuelca su
        salida en el log. stay (compilaciones automaticas): sin cambiar de pagina ni borrar el log, la
        salida se añade al final."""
        if self.script_running:
            return
        if script_name == "make-game" and not self.check_boriel(lambda: self.run_script(script_name, extra_args)):
            return
        if not stay and not self.show_log():
            return
        windows = platform.system() == "Windows"
        if FROZEN:
            from builder.PythonTools import CLI_EXE
            script_path = CLI_EXE
        else:
            script_path = os.path.join(os.getcwd(), "scripts", script_name + (".ps1" if windows else ".sh"))
        if stay:
            self.log_write("\n")
        else:
            self.log_clear()
            self.printBanner()
        if not os.path.exists(script_path):
            self.log_write(f"No se encontró el script: {script_path}\n")
            return
        self.script_running = True
        self.current_script = script_name
        self.set_status(f"Running {script_name}...", "error")
        self.progress_bar.setValue(0)
        self.show_progress(True)

        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.setWorkingDirectory(os.getcwd())
        self.process.readyReadStandardOutput.connect(self.on_process_output)
        self.process.finished.connect(self.on_process_finished)
        self.process.errorOccurred.connect(self.on_process_error)
        args = [script_path] + list(extra_args or [])
        if FROZEN:
            self.process.start(script_path, [FROZEN_SCRIPTS[script_name]] + list(extra_args or []))
        elif windows:
            self.process.start("powershell", ["-ExecutionPolicy", "Bypass", "-File"] + args)
        else:
            self.process.start("bash", args)

    def on_process_output(self):
        data = bytes(self.process.readAllStandardOutput())
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("cp1252", errors="replace")
        self.append_log(text)
        lines = max(1, text.count("\n"))
        self.progress_bar.setValue(min(950, self.progress_bar.value() + 5 * lines))
        self.color_index = (self.color_index + 1) % len(SPECTRUM_PROGRESS)
        self.progress_bar.setStyleSheet(f"QProgressBar::chunk {{ background: {SPECTRUM_PROGRESS[self.color_index]}; }}")

    def on_process_finished(self, code=0, _status=None):
        self.on_process_output()
        self.script_running = False
        self.progress_bar.setValue(1000)
        self.progress_bar.setStyleSheet("")
        self.show_progress(False)
        self.set_status(f"Last executed: {self.current_script}")
        # compilacion correcta del juego: se guarda la fecha y la huella de memoria
        if self.current_script == "make-game" and code == 0 and "successfully" in self.output_text.toPlainText():
            self.save_last_build()
        else:
            self.update_build_info()

    def on_process_error(self, _error):
        if self.process and self.process.state() == QProcess.ProcessState.NotRunning and self.script_running:
            self.log_write(f"Error al ejecutar {self.current_script}:\n{self.process.errorString()}\n")
            self.set_status(f"Error: {self.current_script}", "error")
            self.script_running = False
            self.show_progress(False)

    def show_progress(self, running):
        """La barra de progreso mientras corre un script; si no, los botones de compilar y jugar."""
        self.progress_bar.setVisible(running)
        self.quick_actions.setVisible(not running)

    def save_and_build(self, save):
        """Boton GUARDAR Y COMPILAR de los editores: guarda y, si no hay otro script en marcha, compila."""
        if save() and not self.script_running:
            self.run_script("make-game")

    # ------------------------------------------------------------------ acciones
    def open_game_variant(self, variant):
        name = getMapGameFileName()
        if variant == "rf":
            name += "-RF"
        elif variant == "experimental":
            name += "_infinity"
        ext = ".exe" if platform.system() == "Windows" else ".linux"
        game_path = os.path.join(os.getcwd(), DIST_FOLDER, name + ext)
        if not os.path.exists(game_path):
            QtUi.error(self, "Error", f"No se encontró el archivo del juego: {game_path}")
            return
        try:
            subprocess.Popen([game_path], shell=True)
            self.set_status(f"Executed {name}")
        except OSError as e:
            QtUi.error(self, "Error", f"No se pudo abrir el juego: {e}")

    # ------------------------------------------------------------------ proyectos
    def switch_project(self, name, ask=False):
        """Cambia el proyecto activo. Las rutas se calculan al importar los modulos,
        asi que se reinicia el launcher para que todo apunte al nuevo proyecto.
        ask: pide confirmacion (al elegirlo en el menu; al crear o borrar no hace falta)."""
        if name == PROJECT_NAME:
            return
        if self.script_running:
            QtUi.warning(self, "ZX Infini7y", self.texts()["project_switch_busy"])
            return
        texts = self.texts()
        if ask and not QtUi.confirm(self, texts.get("project_switch_title", "Switch project"),
                                    texts.get("project_switch_confirm", "Switch to {name}?").format(
                                        current=PROJECT_NAME, name=name)):
            return
        if not self.show_log():
            return
        self.app_settings["project"] = name
        self.save_settings()
        os.environ[PROJECT_ENV] = name
        self.restart_app()

    def restart_app(self):
        self.restarting = True   # al reiniciar no se pide confirmacion para salir
        if os.environ.get("ZXSGM_LAUNCHER_WRAPPED"):
            # zxsgm-infinity.py vuelve a lanzar el launcher al salir con este codigo
            self.restart_requested = True
            self.close()
        else:
            # compilado, sys.argv[0] es el propio ejecutable; si no, launcher.py
            args = [sys.executable] + (sys.argv[1:] if FROZEN else sys.argv)
            if platform.system() == "Windows":
                subprocess.Popen(args)
                self.close()
            else:
                os.execv(sys.executable, args)

    def new_project(self):
        texts = self.texts()
        self.project_wizard(texts["project_new"], texts["project_new_prompt"], DEFAULT_PLATFORM,
                            lambda p: texts["project_new_engine"].format(template=f"default_{p}"),
                            lambda p: loadGameAttributes(gameAttributesFile(f"default_{p}")),
                            lambda name, p: createProject(name, f"default_{p}"))

    def clone_current_project(self):
        texts = self.texts()
        current = getProjectPlatformName(PROJECT_NAME)
        attributes = loadGameAttributes(gameAttributesFile(PROJECT_NAME))
        self.project_wizard(texts["project_clone"], texts["project_clone_prompt"].format(name=PROJECT_NAME), current,
                            lambda p: "" if p == current else texts["project_clone_engine"].format(template=f"default_{p}"),
                            lambda p: attributes, lambda name, p: cloneProject(PROJECT_NAME, name, p))

    def project_wizard(self, title, prompt, platform, note, reference, create):
        """Nuevo / clonar proyecto: nombre y motor, tipo de juego y grupos de funcionalidades, partiendo de los
        atributos del original (reference(plataforma)). Solo se cambian los atributos que se toquen."""
        texts = self.texts()

        def validate(name):
            if not isValidProjectName(name):
                return texts["project_invalid_name"]
            return texts["project_exists"] if projectExists(name) else ""

        platforms = list(SUPPORTED_PLATFORMS)
        wizard = ProjectWizard(self, self.current_lang, title, prompt, platforms,
                               [texts["platform_" + p] for p in platforms], platform, note, reference, validate)
        accepted = wizard.exec() == QDialog.DialogCode.Accepted
        # si sigue vivo al reiniciar el launcher, Qt falla al cerrarse y no se vuelve a abrir
        wizard.deleteLater()
        if not accepted:
            return
        name, changes = wizard.name, wizard.changes
        try:
            create(name, wizard.platform)
            if changes:
                path = gameAttributesFile(name)
                saveGameAttributes({**(loadGameAttributes(path) or {}), **changes}, path)
        except ProjectError as e:
            QtUi.error(self, texts["project_error"], texts.get(e.key, str(e)))
            return
        except OSError as e:
            QtUi.error(self, texts["project_error"], str(e))
            return
        self.switch_project(name)

    def restore_build(self, build):
        """Vuelve a los parametros guardados de una compilacion (sobrescribe los actuales)."""
        texts = self.texts()
        if not QtUi.confirm(self, texts.get("project_build_restore_title", "Restore build"),
                            texts.get("project_build_restore_confirm",
                                      "Restore the parameters of build {build}? The current parameters will be "
                                      "overwritten. Compile again to get that build.").format(build=build), warn=True):
            return
        try:
            restoreBuildParameters(build, PROJECT_NAME)
        except ProjectError as e:
            QtUi.error(self, texts["project_error"], texts.get(e.key, str(e)))

    def delete_build(self, build):
        """Borra los parametros guardados de una compilacion."""
        texts = self.texts()
        if QtUi.confirm(self, texts.get("project_builds", "Saved builds"),
                        texts.get("project_build_delete_confirm", "Delete the saved parameters of build {build}?").format(
                            build=build), warn=True):
            deleteBuildParameters(build, PROJECT_NAME)

    def delete_all_builds(self):
        """Borra los parametros guardados de todas las compilaciones del proyecto."""
        texts = self.texts()
        if QtUi.confirm(self, texts.get("project_builds", "Saved builds"),
                        texts.get("project_builds_delete_all_confirm", "Delete the saved parameters of every build?"),
                        warn=True):
            for build in listBuildParameters(PROJECT_NAME):
                deleteBuildParameters(build, PROJECT_NAME)

    def clone_backup(self, snapshot):
        """Clona una version cerrada (backups/) a projects/ con el nombre que se indique."""
        texts = self.texts()
        self.ask_and_create_project(texts.get("project_backup_clone_prompt", "Name of the project to create from {snapshot}:").format(
            snapshot=snapshot), texts.get("project_backup_clone", "Clone closed version"),
            lambda name: restoreBackup(snapshot, name), initial=snapshot)

    def ask_and_create_project(self, prompt, title, create, initial=""):
        texts = self.texts()
        name = QtUi.askText(self, title, prompt, initial)
        if not name:
            return
        try:
            create(name)
        except ProjectError as e:
            QtUi.error(self, texts["project_error"], texts.get(e.key, str(e)))
            return
        except OSError as e:
            QtUi.error(self, texts["project_error"], str(e))
            return
        self.switch_project(name)

    def set_current_version(self):
        """Fija a mano la version semver (MAJOR.MINOR.PATCH) del proyecto; la compilacion no cambia."""
        texts = self.texts()
        current = formatSemver(getProjectVersion(PROJECT_NAME))
        text, ok = QInputDialog.getText(self, texts.get("project_set_version_title", "Project version"),
                                        texts.get("project_set_version_label", "Version (MAJOR.MINOR.PATCH):"),
                                        text=current)
        if not ok:
            return
        if parseSemver(text) is None:
            QtUi.error(self, texts["project_error"], texts.get("project_version_invalid",
                                                              "Invalid version format (e.g. 1.2.0)."))
            return
        try:
            setProjectVersion(PROJECT_NAME, text.strip())
        except (ProjectError, OSError) as e:
            QtUi.error(self, texts["project_error"], texts.get(getattr(e, "key", ""), str(e)))
            return
        self.update_ui_texts()

    def close_current_version(self):
        """Congela la version actual en una copia projects/nombre_vM_m_p. La version semver no cambia:
        se indica a mano con 'Establecer versión'."""
        texts = self.texts()
        version = getProjectVersion(PROJECT_NAME)
        snapshot = snapshotName(PROJECT_NAME, version)
        if not QtUi.confirm(self, texts.get("project_close_version_title", "Close version"),
                            texts.get("project_close_version_confirm",
                                      "Clone the project into {snapshot}?").format(snapshot=snapshot)):
            return
        try:
            snapshot = closeProjectVersion(PROJECT_NAME)
        except ProjectError as e:
            QtUi.error(self, texts["project_error"], texts.get(e.key, str(e)))
            return
        except OSError as e:
            QtUi.error(self, texts["project_error"], str(e))
            return
        self.log_write(texts.get("project_version_done", "Version closed in {snapshot}.").format(
            snapshot=snapshot) + "\n")
        self.update_ui_texts()

    def delete_current_project(self):
        texts = self.texts()
        if not QtUi.confirm(self, texts["project_delete"], texts["project_delete_confirm"].format(name=PROJECT_NAME),
                            warn=True):
            return
        try:
            deleteProject(PROJECT_NAME)
        except ProjectError as e:
            QtUi.error(self, texts["project_error"], texts.get(e.key, str(e)))
            return
        except OSError as e:
            QtUi.error(self, texts["project_error"], str(e))
            return
        self.switch_project(DEFAULT_PROJECT)

    # ------------------------------------------------------------------ easter egg
    def play_easter_egg(self):
        image_path = os.path.join(os.getcwd(), "builder/8999825375b0e6d5.gif")
        if not self.show_log():
            return
        self.log_clear()
        self.printBanner()
        self.log_write_color("El espíritu sagrado de Sluosnarf\nacaba de extender su dominio sobre ZX Infinity,\n"
                             "proclamando el inicio de una nueva era\n\n", "#FFD700")
        if os.path.exists(image_path):
            self.show_fullscreen_gif(image_path)

    def show_fullscreen_gif(self, path):
        overlay = QLabel(self.centralWidget())
        overlay.setStyleSheet("background: black;")
        overlay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        overlay.setGeometry(self.centralWidget().rect())
        movie = QMovie(path, parent=overlay)
        size = movie.scaledSize()
        movie.jumpToFrame(0)
        frame = movie.currentPixmap().size()
        if frame.width() > 0 and frame.height() > 0:
            ratio = min(overlay.width() / frame.width(), overlay.height() / frame.height())
            size = frame * ratio
            movie.setScaledSize(size)
        overlay.setMovie(movie)
        overlay.mousePressEvent = lambda _e: overlay.deleteLater()
        overlay.show()
        overlay.raise_()
        movie.start()
        QTimer.singleShot(15000, lambda: overlay.deleteLater() if overlay else None)

    # ------------------------------------------------------------------ salida
    def closeEvent(self, event):
        # mientras se compila no se puede salir
        if self.script_running:
            event.ignore()
            return
        if self.editor is not None and hasattr(self.editor, "canLeave") and not self.editor.canLeave():
            event.ignore()
            return
        if not self.restarting:
            texts = self.texts()
            if not QtUi.confirm(self, texts.get("exit_title", "Exit"), texts.get("exit_confirm", "Exit?")):
                event.ignore()
                return
        # la ventana de la documentacion se cierra con el launcher (y guarda su tamano)
        if self.docs_window is not None:
            self.docs_window.close()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ZX Infini7y")
    window = ZXInfinityApp()
    window.show()
    app.exec()
    if window.restart_requested:
        sys.exit(RESTART_EXIT_CODE)


if __name__ == "__main__":
    main()
