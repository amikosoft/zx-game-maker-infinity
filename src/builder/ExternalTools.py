# -*- coding: utf-8 -*-
"""Herramientas externas del menu Herramientas: programas que se lanzan con un titulo y un comando.

Se guardan en los ajustes del launcher (config.json, clave "external_tools"), comunes a todos los
proyectos: [{"title": "Tiled", "command": "tiled \"{map}\"", "kind": "menu"}, ...]. Tiled es una
mas: viene por defecto y se puede cambiar o quitar. Segun su tipo ("kind"):
    menu      sale en el menu Herramientas del panel izquierdo
    graphics  editor de graficos: en las secciones Graficos (.zxp) y Pantallas (.scr)
    image     editor de imagenes: en la seccion Pantallas, para los PNG (pantallas de Next)
    fx        editor de efectos: en la seccion Sonidos, para los efectos (.spj, BeepFX)
    music     editor de musica: en la seccion Sonidos, para las musicas (.pt3, Vortex Tracker)
    emulator_next   emulador de Next: el boton Ejecutar en emulador de proyectos Next abre el .nex
    emulator_zx128  emulador de ZX 128K: el boton Ejecutar en emulador de proyectos 128K abre el .z80

En el comando se sustituyen estas variables por las rutas del proyecto activo:
    {map}      maps.tiled-project (el proyecto de Tiled)
    {tmx}      maps.tmx
    {project}  carpeta del proyecto
    {assets}   carpeta assets del proyecto
    {screens}  carpeta de pantallas (.scr)
    {file}     fichero a editar (desde las secciones Graficos, Pantallas y Sonidos); si un editor de
               graficos o de sonido no lo usa (ni {file_inverted}), la ruta se anade al final del comando
    {file_inverted}  el mismo fichero con las barras invertidas (\\), para programas de Windows
               lanzados con wine
Tambien se expanden las variables de entorno ($HOME, %ProgramFiles%...).
"""
import os
import platform
import shlex
import shutil
import subprocess

from PySide6.QtWidgets import QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLineEdit, QScrollArea, QVBoxLayout, QWidget

from builder.helper import ASSETS_FOLDER, MAPS_FILE, MAPS_PROJECT, PROJECT_FOLDER, SCREENS_FOLDER
from builder.QtUi import EditorPage, askYesNoCancel, button, error, label, setFlag

SETTINGS_KEY = "external_tools"

TEXTS = {
    "es": {
        "title": "Herramientas externas",
        "help": "Programas que aparecen en el menú Herramientas del panel izquierdo. En el comando puedes usar {map} (proyecto de "
                "Tiled), {tmx} (maps.tmx), {project} (carpeta del proyecto), {assets} y {screens}, y variables "
                "de entorno ($HOME, %ProgramFiles%...). Se ejecutan desde la carpeta del proyecto. "
                "Según su tipo: las de menú salen en el menú Herramientas; los editores de gráficos se ofrecen en Gráficos y Pantallas "
                "para editar tiles, sprites y .scr, los de imágenes en Pantallas para editar los PNG (Next), y los de efectos y de música en Sonidos para editar los .spj y los .pt3: allí "
                "{file} es el fichero elegido y {file_inverted} el mismo con barras invertidas (\\), útil con "
                "wine (si no aparece ninguno en el comando, se añade {file} al final).",
        "name": "Título", "command": "Comando", "kind": "Tipo",
        "kinds": {"menu": "Menú Herramientas", "graphics": "Editor de gráficos", "image": "Editor de imágenes (PNG)",
                  "fx": "Editor de efectos",
                  "music": "Editor de música", "emulator_next": "Emulador Next", "emulator_zx128": "Emulador ZX 128K"},
        "add": "AÑADIR", "save": "GUARDAR", "close": "CERRAR",
        "test": "Probar", "up": "Subir", "down": "Bajar", "delete": "Quitar",
        "browse": "Elegir el ejecutable (sustituye el programa del comando)", "browse_title": "Ejecutable de {title}",
        "saved": "Herramientas guardadas", "incomplete": "Cada herramienta necesita título y comando.",
        "unsaved": "Hay cambios sin guardar. ¿Guardarlos antes de salir?",
        "run_error": "No se pudo ejecutar «{title}»:\n{error}", "empty": "No hay herramientas: pulsa AÑADIR.",
        "launched": "Ejecutado: {command}",
    },
    "en": {
        "title": "External tools",
        "help": "Programs shown in the Tools section of the left panel. In the command you can use {map} (Tiled project), {tmx} "
                "(maps.tmx), {project} (project folder), {assets} and {screens}, and environment variables "
                "($HOME, %ProgramFiles%...). They run from the project folder. Depending on their type: menu tools are shown "
                "in the Tools menu; graphics editors are offered in Graphics and Screens to edit tiles, sprites and .scr, image "
                "editors in Screens to edit the PNG files (Next), and effects "
                "and music editors in Sounds to edit the .spj and .pt3 files: there {file} is the chosen "
                "file and {file_inverted} the same with backslashes (\\), useful with wine (if the command uses "
                "neither, {file} is added at the end).",
        "name": "Title", "command": "Command", "kind": "Type",
        "kinds": {"menu": "Tools menu", "graphics": "Graphics editor", "image": "Image editor (PNG)",
                  "fx": "Effects editor",
                  "music": "Music editor", "emulator_next": "Next emulator", "emulator_zx128": "ZX 128K emulator"},
        "add": "ADD", "save": "SAVE", "close": "CLOSE",
        "test": "Test", "up": "Up", "down": "Down", "delete": "Remove",
        "browse": "Choose the executable (replaces the command's program)", "browse_title": "Executable for {title}",
        "saved": "Tools saved", "incomplete": "Every tool needs a title and a command.",
        "unsaved": "There are unsaved changes. Save them before leaving?",
        "run_error": "Could not run “{title}”:\n{error}", "empty": "No tools: press ADD.",
        "launched": "Executed: {command}",
    },
}


def tiledTool():
    if platform.system() == "Windows":
        command = '"%ProgramFiles%\\Tiled\\tiled.exe" "{map}"'
    elif platform.system() == "Darwin":
        command = 'open -a Tiled "{map}"'
    else:
        command = 'tiled "{map}"'
    return {"title": "Tiled", "command": command, "kind": "menu"}


def nextEmulatorTool():
    """Emulador de Next por defecto: CSpect (el que detecte NextEmulator) con la ventana x2."""
    from builder.NextEmulator import CSPECT_ARGS, detectEmulator
    detected = detectEmulator()
    base = detected[1] if detected else ["cspect"]
    command = shlex.join(base + CSPECT_ARGS) + ' "{file}"'
    return {"title": "CSpect (Next)", "command": command, "kind": "emulator_next"}


def zx128EmulatorTool():
    """Emulador de ZX 128K por defecto: Fuse. Se puede cambiar por cualquier otro que abra el .z80."""
    return {"title": "Fuse (ZX 128K)", "command": 'fuse "{file}"', "kind": "emulator_zx128"}


EMULATOR_DEFAULTS = {"emulator_next": nextEmulatorTool, "emulator_zx128": zx128EmulatorTool}
EMULATORS_ADDED_KEY = "external_tools_emulators"


def loadTools(settings):
    """Herramientas de los ajustes; la primera vez, Tiled y los emuladores por defecto.

    Los emuladores se anaden una vez a las listas ya guardadas (sin marca de ajustes anteriores); si se
    quitan, no vuelven a aparecer porque al guardar la lista se marca EMULATORS_ADDED_KEY."""
    tools = settings.get(SETTINGS_KEY)
    if not isinstance(tools, list):
        return [tiledTool()] + [make() for make in EMULATOR_DEFAULTS.values()]
    loaded = [{"title": str(t.get("title", "")), "command": str(t.get("command", "")), "kind": toolKind(t)}
              for t in tools if isinstance(t, dict)]
    if not settings.get(EMULATORS_ADDED_KEY):
        kinds = {tool["kind"] for tool in loaded}
        loaded += [make() for kind, make in EMULATOR_DEFAULTS.items() if kind not in kinds]
    return loaded


def emulatorTool(settings, platform):
    """La herramienta de emulador de la plataforma ("next" o "zx128"), o None si no hay."""
    kind = "emulator_next" if platform == "next" else "emulator_zx128"
    tools = toolsOfKind(settings, kind)
    return tools[0] if tools else None


KINDS = ("menu", "graphics", "image", "fx", "music", "emulator_next", "emulator_zx128")


def toolKind(tool):
    """Tipo de la herramienta (los ajustes antiguos solo tenian "graphics": true/false)."""
    kind = tool.get("kind")
    if kind in KINDS:
        return kind
    return "graphics" if tool.get("graphics") else "menu"


def toolsOfKind(settings, kind):
    return [tool for tool in loadTools(settings) if tool["kind"] == kind]


def graphicsTools(settings):
    return toolsOfKind(settings, "graphics")


def imageTools(settings):
    """Editores de imagenes: para los PNG de las pantallas de Next."""
    return toolsOfKind(settings, "image")


def menuTools(settings):
    """Las del menu Herramientas: los editores se usan desde sus secciones, con el fichero elegido."""
    return toolsOfKind(settings, "menu")


def variables(file=None):
    """Valores de las variables del comando (rutas absolutas: se ejecuta desde la carpeta del proyecto)."""
    values = {"map": MAPS_PROJECT, "tmx": MAPS_FILE, "project": PROJECT_FOLDER, "assets": ASSETS_FOLDER,
              "screens": SCREENS_FOLDER}
    values = {key: os.path.abspath(value) for key, value in values.items()}
    path = os.path.abspath(file) if file is not None else ""
    values["file_inverted"] = path.replace("/", "\\")
    values["file"] = path
    return values


def expandText(text, values):
    # file_inverted antes que file: si no, {file} se comeria el principio de {file_inverted}
    for key in sorted(values, key=len, reverse=True):
        text = text.replace("{" + key + "}", values[key])
    return os.path.expanduser(os.path.expandvars(text))


def usesFile(command):
    return "{file}" in command or "{file_inverted}" in command


def expandCommand(command, file=None):
    """Comando como texto, con las variables sustituidas (para Windows, donde se lanza tal cual)."""
    if file is not None and not usesFile(command):
        command += ' "{file}"'
    if file is None:
        for key in ("{file_inverted}", "{file}"):
            command = command.replace('"' + key + '"', "")
    return expandText(command, variables(file))


def commandArgs(command, file=None):
    """Argumentos del comando (Linux / macOS): se separa como lo haria la shell y despues se sustituyen
    las variables dentro de cada argumento, asi las rutas llegan intactas aunque no lleven comillas
    (las barras invertidas de {file_inverted} no las interpreta nadie)."""
    try:
        tokens = shlex.split(command)
    except ValueError as exc:
        raise OSError(str(exc))
    if file is not None and not usesFile(command):
        tokens.append("{file}")
    values = variables(file)
    args = []
    for token in tokens:
        if file is None and token in ("{file}", "{file_inverted}"):
            continue
        args.append(expandText(token, values))
    if not args:
        raise OSError("empty command")
    return args


def splitProgram(command):
    """(programa, resto) de un comando: el programa es el primer token, entre comillas o hasta el primer espacio."""
    text = command.lstrip()
    if text.startswith('"'):
        end = text.find('"', 1)
        if end > 0:
            return text[1:end], text[end + 1:]
        return text[1:], ""
    parts = text.split(" ", 1)
    return parts[0], (" " + parts[1]) if len(parts) > 1 else ""


def programPath(command):
    """Ruta del programa del comando si es un fichero que existe (para abrir alli el selector)."""
    program = splitProgram(command)[0] if command.strip() else ""
    program = os.path.expanduser(os.path.expandvars(program))
    return program if program and os.path.isfile(program) else ""


def replaceProgram(command, path):
    """El comando con su programa sustituido por path (entre comillas, admite espacios); el resto igual.
    Si el comando empieza por wine y no se ha elegido wine, se sustituye el programa que va detras."""
    program, rest = splitProgram(command) if command.strip() else ("", "")
    isWine = lambda p: os.path.splitext(os.path.basename(p))[0].lower() == "wine"
    if isWine(program) and not isWine(path):
        return program + " " + replaceProgram(rest, path)
    return '"' + path + '"' + rest


def resolveProgram(program):
    """Ruta completa del programa (buscado en el PATH o en la carpeta del proyecto), o None."""
    found = shutil.which(program) or shutil.which(os.path.join(os.path.abspath(PROJECT_FOLDER), program))
    return os.path.abspath(found) if found else None


def runTool(tool, file=None, log=None):
    """Lanza la herramienta sin esperar a que termine (con file, para editar ese fichero).
    log(texto, color o None): escribe en el log del launcher lo que se ejecuta, con la ruta completa
    del programa. Devuelve el comando ejecutado."""
    cwd = os.path.abspath(PROJECT_FOLDER)
    if platform.system() == "Windows":
        command = expandCommand(tool["command"], file)
        program = shlex.split(command, posix=False)[0].strip('"') if command.strip() else ""
        full = resolveProgram(program) if program else None
        shown = command.replace(program, full, 1) if full else command
        process = lambda: subprocess.Popen(command, shell=True, cwd=cwd)
    else:
        args = commandArgs(tool["command"], file)
        program = args[0]
        full = resolveProgram(program)
        shown = shlex.join([full or program] + args[1:])
        command = shlex.join(args)
        process = lambda: subprocess.Popen(args, cwd=cwd)
    if log:
        log("▶ " + tool["title"] + ": " + shown + "\n", None)
        if not full and program:
            log("  ⚠ " + program + ": not found in PATH\n", "warn")
    process()
    return command


def appLogger(app):
    """Funcion log para runTool que escribe en el log del launcher."""
    from builder.QtUi import colors

    def log(text, color):
        if color:
            app.log_write_color(text, colors()[color])
        else:
            app.log_write(text)
    return log


class ExternalToolsEditor(EditorPage):
    def __init__(self, app):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"])
        self.body.addWidget(label(self.texts["help"], "muted", wrap=True))
        self.saved = loadTools(app.app_settings)
        self.rows = []      # (titulo, comando)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.body.addWidget(self.scroll, 1)

        self.addFooterButton(self.texts["add"], None, lambda: self.addRow("", "", focus=True), left=True)
        self.addFooterButton(self.texts["close"], "danger", app.show_log)
        self.saveButton = self.addFooterButton(self.texts["save"], "primary", self.save)
        self.setTools(self.saved)

    # ------------------------------------------------------------------ filas
    def values(self):
        return [{"title": t.text().strip(), "command": c.text().strip(), "kind": k.currentData()}
                for t, c, k in self.rows]

    def setTools(self, tools, focus=None):
        content = QWidget()
        grid = QGridLayout(content)
        grid.setContentsMargins(0, 0, 8, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)
        grid.addWidget(label(self.texts["name"], "accent"), 0, 0)
        grid.addWidget(label(self.texts["command"], "accent"), 0, 1)
        grid.addWidget(label(self.texts["kind"], "accent"), 0, 2)
        self.rows = []
        self.testButtons = []
        for index, tool in enumerate(tools):
            row = index + 1
            title = QLineEdit(tool["title"])
            title.setFixedWidth(200)
            command = QLineEdit(tool["command"])
            kindCombo = QComboBox()
            for value in KINDS:
                kindCombo.addItem(self.texts["kinds"][value], value)
            kindCombo.setCurrentIndex(KINDS.index(tool.get("kind", "menu")))
            grid.addWidget(title, row, 0)
            # elegir el ejecutable: su ruta sustituye al programa del comando (el resto se mantiene)
            commandBox = QHBoxLayout()
            commandBox.setSpacing(4)
            commandBox.addWidget(command, 1)
            browse = button("📂", None, lambda _c=False, t=title, c=command: self.browse(t, c))
            browse.setFixedWidth(36)
            browse.setToolTip(self.texts["browse"])
            commandBox.addWidget(browse)
            grid.addLayout(commandBox, row, 1)
            grid.addWidget(kindCombo, row, 2)
            actions = QHBoxLayout()
            actions.setSpacing(4)
            for text, kind, callback in ((self.texts["test"], None, lambda _c=False, i=index: self.test(i)),
                                         ("▲", None, lambda _c=False, i=index: self.move(i, -1)),
                                         ("▼", None, lambda _c=False, i=index: self.move(i, 1)),
                                         ("✕", "danger", lambda _c=False, i=index: self.remove(i))):
                btn = button(text, kind, callback)
                if text in ("▲", "▼", "✕"):
                    btn.setFixedWidth(36)
                    btn.setToolTip({"▲": self.texts["up"], "▼": self.texts["down"], "✕": self.texts["delete"]}[text])
                actions.addWidget(btn)
                if text == self.texts["test"]:
                    self.testButtons.append(btn)
            grid.addLayout(actions, row, 3)
            title.textChanged.connect(lambda _t: self.validate())
            command.textChanged.connect(lambda _t: self.validate())
            self.rows.append((title, command, kindCombo))
        if not tools:
            grid.addWidget(label(self.texts["empty"], "muted"), 1, 0, 1, 4)
        grid.setColumnStretch(1, 1)
        grid.setRowStretch(len(tools) + 1, 1)
        self.scroll.setWidget(content)
        self.validate()
        if focus is not None and focus < len(self.rows):
            self.rows[focus][0].setFocus()

    def validate(self):
        """Titulo y comando obligatorios: los vacios se marcan en rojo y no se puede guardar."""
        incomplete = False
        for (title, command, _kind), test in zip(self.rows, self.testButtons):
            for field in (title, command):
                empty = not field.text().strip()
                setFlag(field, "invalid", empty)
                incomplete = incomplete or empty
            test.setEnabled(bool(command.text().strip()))
        self.saveButton.setEnabled(not incomplete)
        if incomplete:
            self.setStatus(self.texts["incomplete"], "error")
        elif self.statusLabel.text() == self.texts["incomplete"]:
            self.setStatus("")
        return not incomplete

    def browse(self, title, command):
        name = title.text().strip() or self.texts["command"]
        path, _filter = QFileDialog.getOpenFileName(self, self.texts["browse_title"].format(title=name),
                                                    os.path.dirname(programPath(command.text())) or os.path.expanduser("~"))
        if path:
            command.setText(replaceProgram(command.text(), path))
            command.setFocus()

    def addRow(self, title, command, focus=False):
        # si ya hay una fila sin rellenar, se va a ella en vez de anadir otra
        for index, (t, c, _k) in enumerate(self.rows):
            if not t.text().strip() or not c.text().strip():
                (t if not t.text().strip() else c).setFocus()
                return
        tools = self.values() + [{"title": title, "command": command, "kind": "menu"}]
        self.setTools(tools, focus=len(tools) - 1 if focus else None)

    def move(self, index, delta):
        tools = self.values()
        target = index + delta
        if 0 <= target < len(tools):
            tools[index], tools[target] = tools[target], tools[index]
            self.setTools(tools)

    def remove(self, index):
        tools = self.values()
        del tools[index]
        self.setTools(tools)

    def test(self, index):
        tool = self.values()[index]
        if not tool["command"]:
            return
        try:
            command = runTool(tool, log=appLogger(self.app))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["run_error"].format(title=tool["title"], error=exc))
            return
        self.setStatus(self.texts["launched"].format(command=command), "ok")

    # ------------------------------------------------------------------ guardar
    def save(self):
        tools = self.values()
        if not self.validate():
            error(self, self.texts["title"], self.texts["incomplete"])
            return False
        self.app.app_settings[SETTINGS_KEY] = tools
        self.app.app_settings[EMULATORS_ADDED_KEY] = True
        self.app.save_settings()
        self.saved = tools
        self.app.refresh_external_tools()
        self.setStatus(self.texts["saved"], "ok")
        return True

    def canLeave(self):
        if self.values() == self.saved:
            return True
        answer = askYesNoCancel(self, self.texts["title"], self.texts["unsaved"])
        if answer is None:
            return False
        return self.save() if answer else True
