# -*- coding: utf-8 -*-
"""Sonidos del proyecto: efectos (assets/fx) y musicas (assets/music).

Por cada sonido se muestran su fichero editable y el que usa el juego:
    efectos  .spj  proyecto de BeepFX (editable)      .asm  lo que se ensambla en el juego (fx.asm)
    musicas  .pt3  modulo de Vortex Tracker (editable) .tap  lo que se carga en el juego
Los editables se abren con las herramientas externas de tipo editor de efectos o editor de musica (ver
ExternalTools.py). Todos se pueden reemplazar por otro fichero, clonar o borrar.
"""
import os
import re
import shutil

from PySide6.QtCore import QFileSystemWatcher, Qt, QThread, QTimer, Signal
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QInputDialog, QListWidget, QListWidgetItem, QVBoxLayout

from builder.ExternalTools import appLogger, runTool, toolsOfKind
from builder.helper import ASSETS_FOLDER
from builder.MusicPlayer import SystemPlayer, renderSong
from builder.QtUi import EditorPage, button, confirm, error, floatingPanel, label

# carpeta -> (extension editable, extension que usa el juego), en el orden en que se muestran
KINDS = {"fx": (".spj", ".asm"), "music": (".pt3", ".tap")}

# nombre -> (descripcion es, descripcion en)
KNOWN_SOUNDS = {
    "fx":       ("Efectos de sonido del juego", "Game sound effects"),
    "title":    ("Música del menú", "Menu music"),
    "music":    ("Música del juego", "Game music"),
    "music2":   ("Segunda música del juego (atributos de pantalla)", "Second game music (screen attributes)"),
    "music3":   ("Tercera música del juego (atributos de pantalla)", "Third game music (screen attributes)"),
    "ending":   ("Música del final", "Ending music"),
    "gameover": ("Música de fin de partida", "Game over music"),
}

TEXTS = {
    "es": {
        "title": "Sonidos",
        "help": "Efectos (assets/fx) y músicas (assets/music) del proyecto. Los editables (.spj de BeepFX y .pt3 de "
                "Vortex Tracker) se abren con un editor; el juego usa lo exportado (fx.asm y los .tap de cada música), "
                "que no se edita aquí pero se puede reemplazar por otro fichero.",
        "edit_with": "Editar con {tool}", "close": "CERRAR",
        "fx": "Otros efectos", "music": "Otras músicas",
        "source": "editable", "game": "lo usa el juego",
        "source_fx": "Proyecto de BeepFX: al editarlo, expórtalo a {file}",
        "source_music": "Módulo de Vortex Tracker: al editarlo, expórtalo a {file}",
        "game_fx": "Efectos que se ensamblan en el juego (exportados desde BeepFX). No se edita aquí: reemplázalo.",
        "game_music": "Música que carga el juego (exportada desde Vortex Tracker). No se edita aquí: reemplázala.",
        "exported": "Exportado: {file}", "not_exported": "Sin exportar: falta {file}",
        "no_tools_fx": "No hay editores de efectos: añade uno (tipo «Editor de efectos») en Configuración → Herramientas externas.",
        "no_tools_music": "No hay editores de música: añade uno (tipo «Editor de música») en Configuración → Herramientas externas.",
        "none": "No hay efectos ni músicas en assets.",
        "run_error": "No se pudo ejecutar «{title}»:\n{error}", "launched": "Abierto {file} con {tool}",
        "replace": "REEMPLAZAR...", "clone": "CLONAR...", "delete": "BORRAR",
        "replace_title": "Reemplazar {file}",
        "replace_confirm": "¿Reemplazar {file} por {new}? El fichero actual se pierde.",
        "replaced": "Reemplazado {file} por {new}",
        "clone_prompt": "Nombre de la copia de {file} (sin extensión):",
        "bad_name": "Nombre no válido: usa letras, números y _ (sin espacios ni acentos).",
        "exists": "Ya existe {file}.",
        "delete_confirm": "¿Borrar {file}? No se puede deshacer.",
        "cloned": "Clonado {old} → {new}", "deleted": "Borrado {file}",
        "error": "No se pudo completar la operación:\n{error}",
        "play": "▶ ESCUCHAR", "stop": "■ PARAR", "rendering": "Preparando {file}...",
        "playing": "Sonando {file} ({time} hasta el loop)",
        "not_pt3": "{file} no es un PT3 compilado (es un módulo de texto de Vortex Tracker): guárdalo como PT3 para escucharlo.",
        "no_player": "No se puede reproducir: no hay pw-play, paplay ni aplay en el sistema.",
    },
    "en": {
        "title": "Sounds",
        "help": "Project effects (assets/fx) and music (assets/music). The editable files (BeepFX .spj and Vortex Tracker "
                ".pt3) open with an editor; the game uses the exported ones (fx.asm and each music's .tap), which are not "
                "edited here but can be replaced with another file.",
        "edit_with": "Edit with {tool}", "close": "CLOSE",
        "fx": "Other effects", "music": "Other music",
        "source": "editable", "game": "used by the game",
        "source_fx": "BeepFX project: after editing it, export it to {file}",
        "source_music": "Vortex Tracker module: after editing it, export it to {file}",
        "game_fx": "Effects assembled into the game (exported from BeepFX). Not edited here: replace it.",
        "game_music": "Music loaded by the game (exported from Vortex Tracker). Not edited here: replace it.",
        "exported": "Exported: {file}", "not_exported": "Not exported: {file} is missing",
        "no_tools_fx": "No effects editors: add one (type “Effects editor”) in Configuration → External tools.",
        "no_tools_music": "No music editors: add one (type “Music editor”) in Configuration → External tools.",
        "none": "No effects or music in assets.",
        "run_error": "Could not run “{title}”:\n{error}", "launched": "Opened {file} with {tool}",
        "replace": "REPLACE...", "clone": "CLONE...", "delete": "DELETE",
        "replace_title": "Replace {file}",
        "replace_confirm": "Replace {file} with {new}? The current file is lost.",
        "replaced": "Replaced {file} with {new}",
        "clone_prompt": "Name of the copy of {file} (without extension):",
        "bad_name": "Invalid name: use letters, numbers and _ (no spaces or accents).",
        "exists": "{file} already exists.",
        "delete_confirm": "Delete {file}? This cannot be undone.",
        "cloned": "Cloned {old} → {new}", "deleted": "Deleted {file}",
        "error": "The operation could not be completed:\n{error}",
        "play": "▶ LISTEN", "stop": "■ STOP", "rendering": "Preparing {file}...",
        "playing": "Playing {file} ({time} up to the loop)",
        "not_pt3": "{file} is not a compiled PT3 (it is a Vortex Tracker text module): save it as PT3 to listen to it.",
        "no_player": "Cannot play: there is no pw-play, paplay or aplay on the system.",
    },
}

NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,40}$")


class RenderThread(QThread):
    """Genera el .wav de una musica sin bloquear la ventana. Sin padre y guardado en RUNNING hasta que acaba:
    si se cierra el panel mientras se prepara, el hilo termina solo."""
    RUNNING = set()
    done = Signal(object, object)       # (hilo, resultado de renderSong o excepcion)

    def __init__(self, path):
        super().__init__()
        self.path = path
        RenderThread.RUNNING.add(self)
        self.finished.connect(lambda: RenderThread.RUNNING.discard(self))

    def run(self):
        try:
            self.done.emit(self, renderSong(self.path))
        except Exception as exc:
            self.done.emit(self, exc)


class SoundsManager(EditorPage):
    def __init__(self, app):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"])
        self.body.addWidget(label(self.texts["help"], "muted", wrap=True))

        row = QHBoxLayout()
        row.setSpacing(12)
        self.body.addLayout(row, 1)

        self.list = QListWidget()
        self.list.setSpacing(2)
        self.list.currentItemChanged.connect(lambda *_: self.showSelected())
        row.addWidget(self.list, 1)

        panel = floatingPanel(QFrame())
        panel.setFixedWidth(420)
        side = QVBoxLayout(panel)
        side.setContentsMargins(14, 14, 14, 14)
        side.setSpacing(8)
        self.nameLabel = label("", "heading")
        self.infoLabel = label("", "muted", wrap=True)
        self.exportLabel = label("", "muted", wrap=True)
        side.addWidget(self.nameLabel)
        side.addWidget(self.infoLabel)
        side.addWidget(self.exportLabel)
        # escuchar la musica seleccionada (.pt3 o .tap) como sonaria en el juego (builder/MusicPlayer.py)
        self.player = SystemPlayer()
        self.playing = None             # entrada que suena (o se esta preparando)
        self.renderThread = None
        self.playButton = button(self.texts["play"], "primary", self.togglePlay)
        playRow = QHBoxLayout()
        playRow.addWidget(self.playButton)
        playRow.addStretch(1)
        side.addLayout(playRow)
        self.playTimer = QTimer(self)
        self.playTimer.setSingleShot(True)
        self.playTimer.timeout.connect(self.stopPlay)
        side.addStretch(1)
        # reemplazar, clonar y borrar el fichero seleccionado
        fileActions = QHBoxLayout()
        fileActions.setSpacing(8)
        self.replaceButton = button(self.texts["replace"], None, self.replaceFile)
        self.cloneButton = button(self.texts["clone"], None, self.cloneFile)
        self.deleteButton = button(self.texts["delete"], "danger", self.deleteFile)
        for btn in (self.replaceButton, self.cloneButton, self.deleteButton):
            fileActions.addWidget(btn)
        fileActions.addStretch(1)
        side.addLayout(fileActions)
        # un boton por cada editor de efectos o de musica: solo se ven con un fichero editable de su tipo
        self.editButtons = {}       # tipo (fx / music) -> botones
        self.noTools = {}           # tipo -> aviso de que no hay editores
        actions = QVBoxLayout()
        actions.setSpacing(6)
        for kind in KINDS:
            self.editButtons[kind] = []
            for tool in toolsOfKind(app.app_settings, kind):
                btn = button(self.texts["edit_with"].format(tool=tool["title"]), "primary",
                             lambda _c=False, t=tool: self.editWith(t))
                actions.addWidget(btn)
                self.editButtons[kind].append(btn)
            self.noTools[kind] = label(self.texts["no_tools_" + kind], "warn", wrap=True)
            actions.addWidget(self.noTools[kind])
        side.addLayout(actions)
        row.addWidget(panel)

        self.addFooterButton(self.texts["close"], "danger", app.show_log)

        # refresco cuando el editor externo guarda o exporta, o se reemplaza un fichero
        self.watcher = QFileSystemWatcher(self)
        for kind in KINDS:
            if os.path.isdir(self.folder(kind)):
                self.watcher.addPath(self.folder(kind))
        self.watcher.directoryChanged.connect(lambda _p: self.refreshTimer.start())
        self.refreshTimer = QTimer(self)
        self.refreshTimer.setSingleShot(True)
        self.refreshTimer.setInterval(300)
        self.refreshTimer.timeout.connect(self.reload)
        self.reload()

    # ------------------------------------------------------------------ datos
    # una entrada es (carpeta, nombre, extension)
    @staticmethod
    def folder(kind):
        return os.path.abspath(os.path.join(ASSETS_FOLDER, kind))

    def files(self):
        """Entradas ordenadas: efectos y luego musicas, cada sonido con su editable y su exportado juntos."""
        order = list(KNOWN_SOUNDS)
        result = []
        for kind, exts in KINDS.items():
            try:
                found = [os.path.splitext(f) for f in os.listdir(self.folder(kind))]
            except OSError:
                continue
            entries = [(kind, name, ext.lower()) for name, ext in found if ext.lower() in exts]
            entries.sort(key=lambda e: (order.index(e[1]) if e[1] in order else len(order), e[1].lower(),
                                        exts.index(e[2])))
            result += entries
        return result

    def path(self, entry, ext=None):
        kind, name, fileExt = entry
        return os.path.join(self.folder(kind), name + (ext or fileExt))

    @staticmethod
    def editable(entry):
        return entry[2] == KINDS[entry[0]][0]

    def describe(self, entry):
        kind, name, _ext = entry
        text = KNOWN_SOUNDS[name][0 if self.lang == "es" else 1] if name in KNOWN_SOUNDS else self.texts[kind]
        return text + " · " + self.texts["source" if self.editable(entry) else "game"]

    def reload(self, select=None):
        current = select or self.selected()
        self.entries = self.files()
        self.list.blockSignals(True)
        self.list.clear()
        for entry in self.entries:
            kind, name, ext = entry
            icon = "♪ " if kind == "music" else "♫ "
            item = QListWidgetItem(icon + name + ext + "\n" + self.describe(entry))
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.list.addItem(item)
            if current and entry == current:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        if not self.list.currentItem() and self.list.count():
            self.list.setCurrentRow(0)
        if not self.entries:
            self.setStatus(self.texts["none"], "error")
        self.showSelected()

    def selected(self):
        item = self.list.currentItem()
        return tuple(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def showSelected(self):
        entry = self.selected()
        if entry != getattr(self, "playing", None):
            self.stopPlay()
        self.playButton.setVisible(entry is not None and entry[0] == "music")
        for btn in (self.replaceButton, self.cloneButton, self.deleteButton):
            btn.setEnabled(entry is not None)
        for kind in self.editButtons:
            shown = entry is not None and entry[0] == kind and self.editable(entry)
            for btn in self.editButtons[kind]:
                btn.setVisible(shown)
            self.noTools[kind].setVisible(shown and not self.editButtons[kind])
        if entry is None:
            for widget in (self.nameLabel, self.infoLabel, self.exportLabel):
                widget.setText("")
            return
        kind, name, ext = entry
        self.nameLabel.setText(kind + "/" + name + ext)
        if self.editable(entry):
            exported = kind + "/" + name + KINDS[kind][1]
            self.infoLabel.setText(self.texts["source_" + kind].format(file=exported))
            done = os.path.isfile(self.path(entry, KINDS[kind][1]))
            self.exportLabel.setText(self.texts["exported" if done else "not_exported"].format(file=exported))
        else:
            self.infoLabel.setText(self.texts["game_" + kind])
            self.exportLabel.setText("")

    # ------------------------------------------------------------------ escuchar
    def togglePlay(self):
        if self.playing or self.renderThread:
            self.stopPlay()
            return
        entry = self.selected()
        if not entry or entry[0] != "music":
            return
        if not SystemPlayer.available():
            self.setStatus(self.texts["no_player"], "error")
            return
        self.playing = entry
        self.playButton.setText(self.texts["stop"])
        self.setStatus(self.texts["rendering"].format(file=entry[1] + entry[2]))
        self.renderThread = RenderThread(self.path(entry))
        self.renderThread.done.connect(self.rendered)
        self.renderThread.start()

    def rendered(self, thread, result):
        if thread is not self.renderThread:
            return                      # se paro o se cambio de musica mientras se preparaba
        self.renderThread = None
        entry = self.playing
        name = entry[1] + entry[2]
        if isinstance(result, Exception):
            self.stopPlay()
            self.setStatus(self.texts["error"].format(error=result), "error")
            return
        if result is None:
            self.stopPlay()
            self.setStatus(self.texts["not_pt3"].format(file=name), "error")
            return
        wavPath, seconds = result
        try:
            self.player.play(wavPath)
        except OSError as exc:
            self.stopPlay()
            self.setStatus(self.texts["error"].format(error=exc), "error")
            return
        self.playTimer.start(int(seconds * 1000) + 500)
        self.setStatus(self.texts["playing"].format(file=name, time=f"{int(seconds) // 60}:{int(seconds) % 60:02d}"),
                       "ok")

    def stopPlay(self):
        self.playing = None
        self.renderThread = None
        self.playTimer.stop()
        self.player.stop()
        self.playButton.setText(self.texts["play"])

    def hideEvent(self, event):
        self.stopPlay()
        super().hideEvent(event)

    # ------------------------------------------------------------------ acciones
    def replaceFile(self):
        entry = self.selected()
        if not entry:
            return
        kind, name, ext = entry
        shown = kind + "/" + name + ext
        source, _filter = QFileDialog.getOpenFileName(self, self.texts["replace_title"].format(file=shown),
                                                      os.path.expanduser("~"), "*" + ext + ";;*")
        if not source:
            return
        if os.path.abspath(source) == self.path(entry):
            return
        if not confirm(self, self.texts["title"],
                       self.texts["replace_confirm"].format(file=shown, new=os.path.basename(source)), warn=True):
            return
        try:
            shutil.copyfile(source, self.path(entry))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        message = self.texts["replaced"].format(file=shown, new=source)
        self.app.log_write(message + "\n")
        self.reload(select=entry)
        self.setStatus(message, "ok")

    def cloneFile(self):
        entry = self.selected()
        if not entry:
            return
        kind, name, ext = entry
        new, ok = QInputDialog.getText(self, self.texts["title"], self.texts["clone_prompt"].format(file=name + ext),
                                       text=name + "_copia")
        new = new.strip().removesuffix(ext)
        if not ok or not new:
            return
        if not NAME_RE.match(new):
            error(self, self.texts["title"], self.texts["bad_name"])
            return
        target = (kind, new, ext)
        if os.path.exists(self.path(target)):
            error(self, self.texts["title"], self.texts["exists"].format(file=new + ext))
            return
        try:
            shutil.copyfile(self.path(entry), self.path(target))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        message = self.texts["cloned"].format(old=name + ext, new=new + ext)
        self.app.log_write(message + "\n")
        self.reload(select=target)
        self.setStatus(message, "ok")

    def deleteFile(self):
        entry = self.selected()
        if not entry:
            return
        kind, name, ext = entry
        if not confirm(self, self.texts["title"], self.texts["delete_confirm"].format(file=kind + "/" + name + ext),
                       warn=True):
            return
        row = self.list.currentRow()
        try:
            os.remove(self.path(entry))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        message = self.texts["deleted"].format(file=kind + "/" + name + ext)
        self.app.log_write(message + "\n")
        entries = self.files()
        self.reload(select=entries[min(row, len(entries) - 1)] if entries else None)
        self.setStatus(message, "ok")

    def editWith(self, tool):
        entry = self.selected()
        if not entry or not self.editable(entry):
            return
        try:
            runTool(tool, self.path(entry), log=appLogger(self.app))
        except OSError as exc:
            error(self, self.texts["title"], self.texts["run_error"].format(title=tool["title"], error=exc))
            return
        self.setStatus(self.texts["launched"].format(file=entry[1] + entry[2], tool=tool["title"]), "ok")
