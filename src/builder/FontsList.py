import json
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QListWidget, QListWidgetItem, QVBoxLayout

from ZXFontRenderer import ZXFontRenderer
from builder import FontEditor, QtUi
from builder.GameAttributes import gameAttributesFile, getGameAttribute, setGameAttribute
from builder.helper import MAPS_FILE, MAPS_PROJECT

TEXTS = {
    "Spanish": {
        "title": "FUENTES DISPONIBLES",
        "select": "ELIGE UNA FUENTE",
        "select_help": "Elige una fuente para ver su previsualizacion",
        "default": "Fuente por defecto (ROM)\nSin previsualizacion",
        "render_error": "Error al dibujar la fuente:\n{error}",
        "edit": "EDITAR CARACTERES", "rename": "RENOMBRAR",
        "duplicate": "DUPLICAR", "close": "CERRAR", "save": "GUARDAR", "save_build": "GUARDAR Y COMPILAR",
        "project_font": "Fuente del proyecto: {font} ({where})",
        "found": "Encontradas {count} fuentes en bin/fnts.",
        "updated": "Actualizado {file}",
        "no_type": "Error: no se encuentra el tipo 'fontCustomTypes' en {file}",
        "no_project": "Error: no se encuentra {file}",
        "duplicated": "Fuente duplicada: {old} -> {new}",
        "renamed": "Fuente renombrada: {old} -> {new}",
    },
    "English": {
        "title": "AVAILABLE FONTS PREVIEW",
        "select": "SELECT A FONT",
        "select_help": "Select a font to preview",
        "default": "Default font (ROM)\nNo preview available",
        "render_error": "Error rendering font:\n{error}",
        "edit": "EDIT CHARACTERS", "rename": "RENAME",
        "duplicate": "DUPLICATE", "close": "CLOSE", "save": "SAVE", "save_build": "SAVE AND BUILD",
        "project_font": "Project font: {font} ({where})",
        "found": "Found {count} fonts in bin/fnts.",
        "updated": "Updated {file}",
        "no_type": "Error: 'fontCustomTypes' property type not found in {file}",
        "no_project": "Error: {file} not found",
        "duplicated": "Font duplicated: {old} -> {new}",
        "renamed": "Font renamed: {old} -> {new}",
    },
}


def findFonts():
    """'default' (la de la ROM) y las fuentes de bin/fnts, sin extension."""
    names = []
    if os.path.isdir(FontEditor.FONTS_DIR):
        names = sorted(os.path.splitext(f)[0] for f in os.listdir(FontEditor.FONTS_DIR) if f.endswith(".fnt"))
    return ["default"] + names


def updateFontsProject(fonts):
    """Pone la lista de fuentes en el tipo fontCustomTypes de maps.tiled-project.
    Devuelve True si se ha actualizado, False si no esta el tipo y None si no existe el fichero."""
    if not os.path.exists(MAPS_PROJECT):
        return None
    with open(MAPS_PROJECT, "r", encoding="utf-8") as f:
        projectData = json.load(f)
    for ptype in projectData.get("propertyTypes", []):
        if ptype.get("name") == "fontCustomTypes":
            ptype["values"] = fonts
            with open(MAPS_PROJECT, "w", encoding="utf-8") as f:
                json.dump(projectData, f, indent=4)
            return True
    return False


class FontsListPage(QtUi.EditorPage):
    """Listado de fuentes con previsualizacion a la derecha y acciones sobre la elegida."""

    def __init__(self, app, select=None):
        self.t = TEXTS.get(app.current_lang, TEXTS["English"])
        super().__init__(app, self.t["title"])
        t = self.t
        self.fonts = findFonts()
        self.updateProject(log=select is None)
        self.projectFont = str(getGameAttribute("fontCustom", "default", MAPS_FILE))
        self.previewedFont = None

        columns = QHBoxLayout()
        columns.setSpacing(16)
        self.body.addLayout(columns, 1)

        # Columna izquierda: listado
        self.list = QListWidget()
        for font in self.fonts:
            item = QListWidgetItem(self.fontItemText(font))
            item.setData(Qt.ItemDataRole.UserRole, font)
            self.list.addItem(item)
        self.list.currentItemChanged.connect(
            lambda item, _prev: item is not None and self.previewFont(item.data(Qt.ItemDataRole.UserRole)))
        columns.addWidget(self.list, 1)

        # Columna derecha: previsualizacion
        card = QtUi.floatingPanel(QFrame())
        cardLayout = QVBoxLayout(card)
        cardLayout.setContentsMargins(16, 14, 16, 16)
        self.previewTitle = QtUi.label(t["select"], "heading")
        self.previewTitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cardLayout.addWidget(self.previewTitle)
        self.previewMessage = QtUi.label(t["select_help"], "muted", wrap=True)
        self.previewMessage.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cardLayout.addWidget(self.previewMessage, 1)
        self.previewView = FontEditor.PixelImageView()
        self.previewView.hide()
        cardLayout.addWidget(self.previewView, 1)

        # bajo la previsualizacion: acciones que no valen para la de la ROM. La fuente elegida se asigna
        # al proyecto con GUARDAR (tambien la de la ROM)
        actions = QHBoxLayout()
        actions.setSpacing(8)
        actions.addStretch(1)
        self.actionButtons = [QtUi.button(t["edit"], None, self.editSelectedFont),
                              QtUi.button(t["rename"], None, self.renameSelectedFont),
                              QtUi.button(t["duplicate"], None, self.duplicateSelectedFont)]
        for btn in self.actionButtons:
            actions.addWidget(btn)
        actions.addStretch(1)
        cardLayout.addLayout(actions)
        columns.addWidget(card, 2)

        self.addFooterButton(t["save_build"], "primary", lambda: app.save_and_build(self.save))
        self.addFooterButton(t["save"], "primary", self.save)
        self.addFooterButton(t["close"], "danger", app.show_log)
        for btn in self.actionButtons:
            btn.setEnabled(False)

        if select in self.fonts:
            self.list.setCurrentRow(self.fonts.index(select))

    # ------------------------------------------------------------------ datos
    def updateProject(self, log):
        """Actualiza fontCustomTypes; el resumen va al log (sin cambiar de pagina) solo al abrir el listado."""
        t = self.t
        try:
            result = updateFontsProject(self.fonts)
        except (OSError, ValueError) as e:
            result, message = False, f"Error: {e}"
        else:
            message = {True: t["updated"], False: t["no_type"], None: t["no_project"]}[result].format(file=MAPS_PROJECT)
        if log:
            self.app.log_write(t["found"].format(count=len(self.fonts) - 1) + "\n")
            if result:
                self.app.log_write(message + "\n")
            else:
                self.app.log_write_color(message + "\n", QtUi.colors()["error"])
        elif not result:
            self.app.log_write_color(message + "\n", QtUi.colors()["error"])

    def fontItemText(self, font):
        """Nombre de la fuente en el listado, marcando la que usa el proyecto."""
        return ("✔ " if font == self.projectFont else "    ") + font

    def selectedFont(self):
        """Fuente elegida para editar / renombrar / duplicar (no la de la ROM)."""
        return self.previewedFont if self.previewedFont not in (None, "default") else None

    # ------------------------------------------------------------------ previsualizacion
    def previewFont(self, font):
        self.previewedFont = font
        self.previewTitle.setText(font.upper())
        for btn in self.actionButtons:
            btn.setEnabled(font != "default")

        if font == "default":
            self.showMessage(self.t["default"])
            return
        path = FontEditor.fontPath(font)
        if not os.path.exists(path):
            self.showMessage("")
            return
        try:
            renderer = ZXFontRenderer()
            renderer.load(path)
            self.previewView.setImage(FontEditor.toQImage(renderer.render(margin=1)))
        except Exception as e:
            self.showMessage(self.t["render_error"].format(error=e))
            return
        self.previewMessage.hide()
        self.previewView.show()

    def showMessage(self, text):
        self.previewView.hide()
        self.previewMessage.setText(text)
        self.previewMessage.show()

    # ------------------------------------------------------------------ acciones
    def save(self):
        """GUARDAR: pone la fuente seleccionada como fontCustom del proyecto. Devuelve True (lo usa
        app.save_and_build): sin cambios tambien se puede compilar."""
        font = self.previewedFont
        if not font or font == self.projectFont:
            return True
        target = setGameAttribute("fontCustom", font, MAPS_FILE)
        self.projectFont = font
        for row in range(self.list.count()):
            item = self.list.item(row)
            item.setText(self.fontItemText(item.data(Qt.ItemDataRole.UserRole)))
        where = os.path.basename(str(gameAttributesFile()) if target == "project" else MAPS_FILE)
        self.setStatus(self.t["project_font"].format(font=font, where=where), "ok")
        return True

    def editSelectedFont(self):
        font = self.selectedFont()
        if font:
            app = self.app
            app.show_page(FontEditor.FontCharEditor(app, font, lambda name: app.show_page(FontsListPage(app, select=name))))

    def renameSelectedFont(self):
        old = self.selectedFont()
        new = old and FontEditor.renameFont(self.app, old, MAPS_FILE)
        if new:
            self.app.log_write(self.t["renamed"].format(old=old, new=new) + "\n")
            self.app.show_page(FontsListPage(self.app, select=new))

    def duplicateSelectedFont(self):
        old = self.selectedFont()
        new = old and FontEditor.duplicateFont(self.app, old)
        if new:
            self.app.log_write(self.t["duplicated"].format(old=old, new=new) + "\n")
            self.app.show_page(FontsListPage(self.app, select=new))
