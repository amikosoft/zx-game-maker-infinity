from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFrame, QHBoxLayout, QLineEdit, QScrollArea, QStackedWidget,
                               QVBoxLayout, QWidget)

from configuration.project import getCurrentProjectName

from builder.GameAttributes import (attributesFromMap, exportToMap, gameAttributesFile, getProjectPlatform, importFromMap,
                                    loadGameAttributes, saveGameAttributes)
from builder.GameLanguages import listLanguages
from builder.helper import LANGS_FOLDER, MAPS_FILE, MAPS_PROJECT
from builder.MapProperties import (CHAR_PROPERTIES, COLOR_PROPERTIES, FLAG_PROPERTIES, MAP_PROPERTY_CATEGORIES, OTHER_CATEGORY, catalogProperties,
                                   categoryVisible,
                                   gameModeFrom, loadEnums, EDITOR_MANAGED_PROPERTIES, OBSOLETE_PROPERTIES,
                                   withRenamedProperties)
from builder.QtUi import EditorPage, askYesNoCancel, button, confirm, error, info, label, setFlag, setRole
from builder.ZXCharPicker import ZXCharButton
from builder.ZXColorPicker import ZXColorButton

TEXTS = {
    "Spanish": {
        "all": "Todas las propiedades",
        "title": "Atributos del juego",
        "help": "Atributos globales del juego del proyecto «{project}», agrupados por categoría.",
        "platform": "Plataforma: {platform}. La fija el proyecto y no se puede cambiar desde aquí.",
        "source_own": "Se guardan en projects/{project}/gameAttributes.json: las propiedades globales de maps.tmx ya no se usan.",
        "source_map": "Este proyecto aún no tiene atributos propios: se muestran y se usan los de maps.tmx. "
                      "Al guardar o importar se crea projects/{project}/gameAttributes.json.",
        "import": "IMPORTAR DE MAPS.TMX",
        "import_confirm": "Se sustituirán los atributos del proyecto por las propiedades globales de maps.tmx. ¿Continuar?",
        "imported": "Atributos importados de maps.tmx en projects/{project}/gameAttributes.json.\n",
        "imported_status": "Importados de maps.tmx",
        "export": "COPIAR A MAPS.TMX",
        "export_confirm": "Se copiarán los atributos del proyecto a las propiedades globales de maps.tmx "
                          "(se actualizan las que existen y se añaden las que faltan; el resto se conserva). ¿Continuar?",
        "export_unsaved": "Hay cambios sin guardar. ¿Guardarlos antes de copiar a maps.tmx?",
        "export_no_own": "El proyecto aún no tiene atributos propios: los valores ya son los de maps.tmx.",
        "reset": "VALORES POR DEFECTO",
        "reset_confirm": "Se pondrán todas las propiedades del editor en su valor por defecto, salvo el nombre del juego (el idioma también se restablece). "
                         "No se guarda nada hasta que pulses GUARDAR. ¿Continuar?",
        "reset_status": "Valores por defecto puestos: {count} cambios sin guardar",
        "exported": "Atributos del proyecto copiados a maps.tmx ({count} propiedades). Si tienes el mapa abierto en Tiled, recárgalo.\n",
        "exported_status": "Copiados a maps.tmx",
        "search": "Buscar propiedad...",
        "search_button": "BUSCAR",
        "results": "Resultados de la búsqueda",
        "no_results": "Ninguna propiedad coincide con la búsqueda.",
        "default": "por defecto",
        "modified": "modificada",
        "unknown": "Propiedad que no está en el catálogo del editor (puede que el motor ya no la use).",
        "save": "GUARDAR",
        "save_build": "GUARDAR Y COMPILAR",
        "build_busy": "Ya hay un script en marcha: guardado, pero sin compilar.",
        "close": "CERRAR",
        "saved": "Atributos guardados en projects/{project}/gameAttributes.json ({count} cambios). Recompila el juego para aplicarlos.\n",
        "saved_status": "Guardado: {count} cambios",
        "nothing": "No hay cambios que guardar",
        "pending": "{count} cambios sin guardar",
        "bad_int": "Hay valores numéricos no válidos (marcados en rojo):\n{names}",
        "unsaved": "Hay cambios sin guardar. ¿Quieres guardarlos antes de cerrar?",
        "error": "No se pudieron leer los atributos del juego:\n{error}",
    },
    "English": {
        "all": "All properties",
        "title": "Game attributes",
        "help": "Global game attributes of project \"{project}\", grouped by category.",
        "platform": "Platform: {platform}. Set by the project; it cannot be changed here.",
        "source_own": "Stored in projects/{project}/gameAttributes.json: the global maps.tmx properties are no longer used.",
        "source_map": "This project has no attributes of its own yet: the maps.tmx ones are shown and used. "
                      "Saving or importing creates projects/{project}/gameAttributes.json.",
        "import": "IMPORT FROM MAPS.TMX",
        "import_confirm": "The project attributes will be replaced by the global maps.tmx properties. Continue?",
        "imported": "Attributes imported from maps.tmx into projects/{project}/gameAttributes.json.\n",
        "imported_status": "Imported from maps.tmx",
        "export": "COPY TO MAPS.TMX",
        "export_confirm": "The project attributes will be copied to the global maps.tmx properties "
                          "(existing ones are updated and missing ones added; the rest are kept). Continue?",
        "export_unsaved": "There are unsaved changes. Save them before copying to maps.tmx?",
        "export_no_own": "The project has no attributes of its own yet: the values already are the maps.tmx ones.",
        "reset": "DEFAULT VALUES",
        "reset_confirm": "Every editor property will be set to its default value, except the game name (the language is reset too). "
                         "Nothing is saved until you press SAVE. Continue?",
        "reset_status": "Default values set: {count} unsaved changes",
        "exported": "Project attributes copied to maps.tmx ({count} properties). If the map is open in Tiled, reload it.\n",
        "exported_status": "Copied to maps.tmx",
        "search": "Search property...",
        "search_button": "SEARCH",
        "results": "Search results",
        "no_results": "No property matches the search.",
        "default": "default",
        "modified": "modified",
        "unknown": "Property not in the editor catalogue (the engine may no longer use it).",
        "save": "SAVE",
        "save_build": "SAVE AND BUILD",
        "build_busy": "A script is already running: saved, but not built.",
        "close": "CLOSE",
        "saved": "Attributes saved in projects/{project}/gameAttributes.json ({count} changes). Rebuild the game to apply them.\n",
        "saved_status": "Saved: {count} changes",
        "nothing": "No changes to save",
        "pending": "{count} unsaved changes",
        "bad_int": "Some numeric values are not valid (marked in red):\n{names}",
        "unsaved": "There are unsaved changes. Save them before closing?",
        "error": "Could not read the game attributes:\n{error}",
    },
}

# Colores por papel (los pone la hoja de estilos de QtUi segun el tema):
# nombre -> "accent", modificada -> "warn", por defecto / descripcion -> "muted"
NAME_ROLE = "accent"
MODIFIED_ROLE = "warn"
DEFAULT_ROLE = "muted"


# entrada "Todas las propiedades" de la lista de categorias
ALL_KEY = "__all__"
ALL_CATEGORY = (ALL_KEY, "", "", [])


class AttributeRow(QFrame):
    """Fila de una propiedad: nombre, estado (modificada / por defecto), control y descripcion."""

    def __init__(self, editor, name):
        super().__init__()
        self.editor = editor
        self.name = name
        self.kind = editor.kinds[name]
        self.setObjectName("card")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(10)
        layout.addLayout(top)

        value = editor.values[name]
        self.colorMode = COLOR_PROPERTIES.get(name) if self.kind in ("int", "str") else None
        self.isFlag = self.kind == "int" and name in FLAG_PROPERTIES
        self.isChar = self.kind == "int" and name in CHAR_PROPERTIES
        if self.isChar:
            # caracteres de la fuente elegida en el editor (aunque no se haya guardado)
            self.widget = ZXCharButton(value, lambda: editor.values.get("fontCustom", "default"), editor.lang)
            self.widget.valueChanged.connect(lambda code: editor.setValue(name, code, self))
        elif self.colorMode:
            self.widget = ZXColorButton(self.colorMode, value, editor.lang)
            # se guarda con el mismo tipo que tenia (borderDamageColor es texto)
            self.widget.valueChanged.connect(
                lambda color: editor.setValue(name, color if self.kind == "int" else str(color), self))
        elif self.isFlag:
            self.widget = QCheckBox()
            self.widget.setChecked(bool(value))
            self.widget.toggled.connect(lambda checked: editor.setValue(name, int(checked), self))
        elif self.kind == "bool":
            self.widget = QCheckBox()
            self.widget.setChecked(bool(value))
            self.widget.toggled.connect(lambda checked: editor.setValue(name, checked, self))
        elif self.kind.startswith("enum:"):
            self.widget = QComboBox()
            self.widget.setFixedWidth(220)
            self.widget.addItems(list(editor.enums.get(self.kind[5:], [])))
            self.setComboValue(str(value))
            self.widget.textActivated.connect(lambda text: editor.setValue(name, text, self))
        else:
            self.widget = QLineEdit(str(value))
            self.widget.setFixedWidth(90 if self.kind == "int" else 220)
            self.widget.textEdited.connect(lambda _text: editor.onEntry(name, self))
            setFlag(self.widget, "invalid", name in editor.invalid)

        self.nameLabel = label(name, NAME_ROLE)
        self.stateLabel = label("", DEFAULT_ROLE)
        top.addWidget(self.nameLabel)
        top.addWidget(self.stateLabel)
        top.addStretch(1)
        top.addWidget(self.widget)
        layout.addWidget(label(editor.description(name), "muted", wrap=True))
        self.nameRole = self.stateRole = None
        self.refresh()

    def setComboValue(self, text):
        # si el valor no esta entre las opciones se anade (como antes)
        if self.widget.findText(text) < 0:
            self.widget.addItem(text)
        self.widget.setCurrentText(text)

    def showValue(self):
        """Pone en el control el valor actual (sin disparar sus senales) si es distinto del que muestra."""
        value = self.editor.values[self.name]
        self.widget.blockSignals(True)
        if self.isChar or self.colorMode:
            self.widget.setValue(value)
        elif self.kind == "bool" or self.isFlag:
            self.widget.setChecked(bool(value))
        elif self.kind.startswith("enum:"):
            if self.widget.currentText() != str(value):
                self.setComboValue(str(value))
        elif self.name not in self.editor.invalid:
            text = self.widget.text()
            if self.kind == "int":
                try:
                    same = int(text.strip()) == value
                except ValueError:
                    same = False
            else:
                same = text == value
            if not same:
                self.widget.setText(str(value))
        self.widget.blockSignals(False)
        if (self.kind == "int" or self.kind == "str") and not self.colorMode and not self.isFlag and not self.isChar:
            setFlag(self.widget, "invalid", self.name in self.editor.invalid)

    def refresh(self):
        """Marcas de estado: modificada, por defecto (no esta en el fichero) o nada."""
        editor = self.editor
        if self.name in editor.invalid or editor.values[self.name] != editor.original[self.name]:
            nameRole, stateRole, text = MODIFIED_ROLE, MODIFIED_ROLE, editor.texts["modified"]
        else:
            nameRole, stateRole = NAME_ROLE, DEFAULT_ROLE
            text = "" if self.name in editor.saved else editor.texts["default"]
        # cambiar el papel repinta el widget: solo si cambia
        if nameRole != self.nameRole:
            setRole(self.nameLabel, nameRole)
            self.nameRole = nameRole
        if stateRole != self.stateRole:
            setRole(self.stateLabel, stateRole)
            self.stateRole = stateRole
        if self.stateLabel.text() != text:
            self.stateLabel.setText(text)


class GameAttributesEditor(EditorPage):
    def __init__(self, app, mapsFile=MAPS_FILE, projectFile=MAPS_PROJECT, attributesFile=None):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS["Spanish" if self.lang == "es" else "English"]
        super().__init__(app, self.texts["title"])
        self.mapsFile = mapsFile
        self.attributesFile = attributesFile or gameAttributesFile()
        self.project = getCurrentProjectName()
        self.enums = loadEnums(projectFile)
        self.enums["gameLanguages"] = listLanguages(LANGS_FOLDER)   # idiomas del proyecto (langs/)
        self.catalog = catalogProperties()
        self.selected = MAP_PROPERTY_CATEGORIES[0][0]
        self.query = ""          # ultima busqueda lanzada (no lo que hay escrito)
        self.categoryButtons = {}
        self.pages = {}          # categoria -> pagina ya construida (se reutiliza)
        self.searchPage = None
        self.rowWidgets = {}     # nombre -> filas que lo muestran (su categoria y, si acaso, la busqueda)
        self.invalid = set()

        try:
            self.loadValues()
        except (OSError, ValueError) as exc:
            self.body.addWidget(label(self.texts["error"].format(error=exc), "error", wrap=True))
            self.body.addStretch(1)
            self.addFooterButton(self.texts["close"], "danger", app.show_log)
            return
        self.build()

    # ------------------------------------------------------------------ datos
    def loadValues(self):
        """Atributos del proyecto (o, si aun no tiene, los de maps.tmx); lo que falta usa el
        valor por defecto del builder."""
        attributes = loadGameAttributes(self.attributesFile)
        self.hasOwn = attributes is not None
        self.saved = attributes if self.hasOwn else attributesFromMap(self.mapsFile)
        # propiedades renombradas: se muestran (y se guardan) con el nombre nuevo
        self.saved = {name: value for name, value in withRenamedProperties(self.saved).items()
                      if name not in OBSOLETE_PROPERTIES}
        legacy = [name for name in ("arcadeMode", "levelsMode") if name in self.saved]
        if legacy:
            # proyectos antiguos: arcadeMode / levelsMode se muestran (y se guardan) como gameMode
            self.saved = dict(self.saved, gameMode=gameModeFrom(self.saved))
            for name in legacy:
                del self.saved[name]
        # las categorias exclusivas de otras plataformas no se muestran
        platform = getProjectPlatform(self.attributesFile)
        self.categories = [(key, es, en, [p[0] for p in props]) for key, es, en, props in MAP_PROPERTY_CATEGORIES
                           if categoryVisible(key, platform)]
        self.kinds = {name: info[1] for name, info in self.catalog.items()}
        self.defaults = {name: info[2] for name, info in self.catalog.items()}

        others = sorted(name for name in self.saved
                        if name not in self.catalog and name not in EDITOR_MANAGED_PROPERTIES)
        for name in others:
            value = self.saved[name]
            self.kinds[name] = "bool" if isinstance(value, bool) else "int" if isinstance(value, int) else "str"
            self.defaults[name] = value
        if others:
            self.categories.append(OTHER_CATEGORY + (others,))

        self.original = {name: self.normalize(name, self.saved[name]) if name in self.saved
                         else self.defaults[name] for name in self.kinds}
        self.values = dict(self.original)

    def normalize(self, name, value):
        """Algunas propiedades numericas estan guardadas como texto (p. ej. ink="7")."""
        kind = self.kinds[name]
        if kind == "int" and isinstance(value, str):
            try:
                return int(value.strip())
            except ValueError:
                return value
        if kind == "bool" and isinstance(value, str):
            return value.lower() == "true"
        if kind == "str" or kind.startswith("enum:"):
            return str(value)
        return value

    def changes(self):
        return {name: (self.kinds[name], value) for name, value in self.values.items()
                if name not in self.invalid and value != self.original[name]}

    def description(self, name):
        if name in self.catalog:
            return self.catalog[name][3 if self.lang == "es" else 4]
        return self.texts["unknown"]

    def categoryName(self, category):
        return category[1] if self.lang == "es" else category[2]

    # ------------------------------------------------------------------ interfaz
    def build(self):
        # la busqueda se lanza con el boton o con Enter (buscar al teclear bloquea la interfaz)
        self.searchEntry = QLineEdit()
        self.searchEntry.setPlaceholderText(self.texts["search"])
        self.searchEntry.setFixedWidth(260)
        self.searchEntry.setClearButtonEnabled(True)
        self.searchEntry.returnPressed.connect(self.search)
        self.headerLayout.addWidget(self.searchEntry)
        self.headerLayout.addWidget(button(self.texts["search_button"], "primary", self.search))

        self.body.addWidget(label(self.texts["help"].format(project=self.project), "muted", wrap=True))
        self.body.addWidget(label(self.texts["platform"].format(platform=getProjectPlatform(self.attributesFile)),
                                  "muted", wrap=True))
        self.sourceLabel = label("", DEFAULT_ROLE, wrap=True)
        self.body.addWidget(self.sourceLabel)

        bodyRow = QHBoxLayout()
        bodyRow.setSpacing(12)
        self.body.addLayout(bodyRow, 1)

        # --- categorias
        side = QFrame()
        side.setObjectName("sidePanel")
        side.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        sideLayout = QVBoxLayout(side)
        sideLayout.setContentsMargins(6, 6, 6, 6)
        sideLayout.setSpacing(2)
        self.categoryLayout = sideLayout
        sideScroll = QScrollArea()
        sideScroll.setWidgetResizable(True)
        sideScroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sideScroll.setFixedWidth(240)
        sideScroll.setWidget(side)
        bodyRow.addWidget(sideScroll)

        # --- propiedades: una pagina (con su scroll) por categoria, construida al verla por primera vez
        self.stack = QStackedWidget()
        bodyRow.addWidget(self.stack, 1)

        # --- pie
        self.addFooterButton(self.texts["save_build"], "primary", self.saveAndBuild)
        self.addFooterButton(self.texts["save"], "primary", self.save)
        self.addFooterButton(self.texts["close"], "danger", self.closeEditor)
        self.addFooterButton(self.texts["import"], None, self.importMap, left=True)
        self.addFooterButton(self.texts["export"], None, self.exportMap, left=True)
        self.addFooterButton(self.texts["reset"], None, self.resetDefaults, left=True)

        self.buildCategoryButtons()
        # se abre en el ultimo grupo visto, si existe en este proyecto (algunos son de una sola plataforma)
        last = self.app.app_settings.get("attributes_group")
        if last in self.categoryButtons:
            self.selected = last
        self.render()
        QTimer.singleShot(0, self, lambda: sideScroll.ensureWidgetVisible(self.categoryButtons[self.selected]))

    def buildCategoryButtons(self):
        for btn in self.categoryButtons.values():
            btn.deleteLater()
        self.categoryButtons = {}
        while self.categoryLayout.count():
            self.categoryLayout.takeAt(0)
        # todas las propiedades en una sola pagina, agrupadas por categoria
        for category in [ALL_CATEGORY] + self.categories:
            key = category[0]
            btn = button("", "nav", lambda k=key: self.selectCategory(k))
            btn.setCheckable(True)
            self.categoryLayout.addWidget(btn)
            self.categoryButtons[key] = btn
        self.categoryLayout.addStretch(1)

    def updateSource(self):
        key = "source_own" if self.hasOwn else "source_map"
        self.sourceLabel.setText(self.texts[key].format(project=self.project))
        setRole(self.sourceLabel, DEFAULT_ROLE if self.hasOwn else MODIFIED_ROLE)

    def search(self):
        self.query = self.searchEntry.text().strip()
        self.render()

    def selectCategory(self, key):
        self.selected = key
        if self.app.app_settings.get("attributes_group") != key:
            self.app.app_settings["attributes_group"] = key
            self.app.save_settings()
        self.query = ""
        if self.searchEntry.text():
            self.searchEntry.clear()
        self.render()

    def updateCategoryButtons(self):
        changed = self.changes()
        allNames = [name for category in self.categories for name in category[3]]
        for category in [(ALL_KEY, self.texts["all"], self.texts["all"], allNames)] + self.categories:
            key, names = category[0], category[3]
            count = sum(1 for name in names if name in changed)
            text = self.categoryName(category) + "  (" + str(len(names)) + ")" + ("  ●" if count else "")
            btn = self.categoryButtons[key]
            if btn.text() != text:
                btn.setText(text)
                setFlag(btn, "modified", count > 0)
            btn.setChecked(key == self.selected and not self.query)
        pending = len(changed)
        self.setStatus(self.texts["pending"].format(count=pending) if pending else "", MODIFIED_ROLE)

    def newPage(self):
        """Pagina con scroll vertical; devuelve (scroll, layout donde van las filas)."""
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.setSpacing(6)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(content)
        return scroll, layout

    def addGroup(self, layout, title, names):
        layout.addWidget(label(title, "heading"))
        for name in names:
            row = AttributeRow(self, name)
            self.rowWidgets.setdefault(name, []).append(row)
            layout.addWidget(row)

    def forgetRows(self, page):
        for rows in self.rowWidgets.values():
            rows[:] = [row for row in rows if not page.isAncestorOf(row)]

    def dropSearchPage(self):
        if self.searchPage is not None:
            self.forgetRows(self.searchPage)
            self.stack.removeWidget(self.searchPage)
            self.searchPage.deleteLater()
            self.searchPage = None

    def categoryPage(self, key):
        page = self.pages.get(key)
        if page is None:
            page, layout = self.newPage()
            if key == ALL_KEY:
                for category in self.categories:
                    self.addGroup(layout, self.categoryName(category), category[3])
            else:
                category = next(c for c in self.categories if c[0] == key)
                self.addGroup(layout, self.categoryName(category), category[3])
            layout.addStretch(1)
            self.stack.addWidget(page)
            self.pages[key] = page
        return page

    def render(self):
        self.dropSearchPage()
        query = self.query.lower()
        if query:
            # los resultados se construyen cada vez (son pocos y cambian con cada busqueda)
            page, layout = self.newPage()
            found = False
            for category in self.categories:
                names = [n for n in category[3] if query in n.lower() or query in self.description(n).lower()]
                if names:
                    self.addGroup(layout, self.categoryName(category), names)
                    found = True
            if not found:
                layout.addWidget(label(self.texts["no_results"], "muted"))
            layout.addStretch(1)
            self.stack.addWidget(page)
            self.searchPage = page
        else:
            page = self.categoryPage(self.selected)
            page.verticalScrollBar().setValue(0)
        self.stack.setCurrentWidget(page)
        self.updateCategoryButtons()
        self.updateSource()

    def reload(self):
        """Carga de nuevo: si las categorias son las mismas solo se refrescan valores y marcas;
        si cambian (p. ej. al importar aparecen propiedades «Otras») se rehacen las paginas."""
        before = [(c[0], c[3]) for c in self.categories]
        self.loadValues()
        if [(c[0], c[3]) for c in self.categories] != before:
            self.dropSearchPage()
            for page in self.pages.values():
                self.stack.removeWidget(page)
                page.deleteLater()
            self.pages = {}
            self.rowWidgets = {}
            self.buildCategoryButtons()
            if self.selected not in self.categoryButtons:
                self.selected = self.categories[0][0]
        else:
            self.refreshRows()
        self.render()

    def refreshRows(self):
        for rows in self.rowWidgets.values():
            for row in rows:
                row.showValue()
                row.refresh()

    # ------------------------------------------------------------------ edicion
    def setValue(self, name, value, source=None):
        self.values[name] = value
        for row in self.rowWidgets.get(name, []):
            if row is not source:
                row.showValue()   # la misma propiedad puede estar en su categoria y en la busqueda
            row.refresh()
        if name == "fontCustom":
            for rows in self.rowWidgets.values():
                for row in rows:
                    if row.isChar:
                        row.widget.paintIcon()
        self.updateCategoryButtons()

    def onEntry(self, name, row):
        text = row.widget.text()
        if self.kinds[name] == "int":
            try:
                value = int(text.strip())
            except ValueError:
                self.invalid.add(name)
                for other in self.rowWidgets.get(name, []):
                    if other is not row:
                        other.widget.setText(text)
                    setFlag(other.widget, "invalid", True)
                    other.refresh()
                self.updateCategoryButtons()
                return
            self.invalid.discard(name)
            setFlag(row.widget, "invalid", False)
            self.setValue(name, value, row)
        else:
            self.setValue(name, text, row)

    def save(self):
        if self.invalid:
            error(self, self.texts["title"], self.texts["bad_int"].format(names=", ".join(sorted(self.invalid))))
            return False
        changed = self.changes()
        if not changed and self.hasOwn:
            self.setStatus(self.texts["nothing"], DEFAULT_ROLE)
            return True
        # los que no se han tocado se guardan tal cual estaban (mismo tipo)
        attributes = dict(self.saved)
        attributes.update({name: value for name, (_kind, value) in changed.items()})
        saveGameAttributes(attributes, self.attributesFile)
        self.app.log_write(self.texts["saved"].format(project=self.project, count=len(changed)))
        self.reload()
        self.setStatus(self.texts["saved_status"].format(count=len(changed)), "ok")
        return True

    def resetDefaults(self):
        """Pone todas las propiedades del catalogo en su valor por defecto (sin guardar: quedan
        como cambios pendientes). No se tocan el nombre del juego ni las que no estan en el catalogo («Otras»)."""
        if not confirm(self, self.texts["title"], self.texts["reset_confirm"]):
            return
        for name in self.catalog:
            if name == "gameName":
                continue
            self.invalid.discard(name)
            self.values[name] = self.defaults[name]
        self.refreshRows()
        for rows in self.rowWidgets.values():
            for row in rows:
                if row.isChar:
                    row.widget.paintIcon()   # la fuente (fontCustom) tambien vuelve a la de por defecto
        self.updateCategoryButtons()
        self.setStatus(self.texts["reset_status"].format(count=len(self.changes())), MODIFIED_ROLE)

    def importMap(self):
        if not confirm(self, self.texts["title"], self.texts["import_confirm"]):
            return
        try:
            importFromMap(self.mapsFile, self.attributesFile)
        except (OSError, ValueError) as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        self.invalid.clear()
        self.app.log_write(self.texts["imported"].format(project=self.project))
        self.reload()
        self.setStatus(self.texts["imported_status"], "ok")

    def exportMap(self):
        if self.changes() or self.invalid:
            answer = askYesNoCancel(self, self.texts["title"], self.texts["export_unsaved"])
            if answer is None or (answer and not self.save()):
                return
        if not self.hasOwn:
            info(self, self.texts["title"], self.texts["export_no_own"])
            return
        if not confirm(self, self.texts["title"], self.texts["export_confirm"]):
            return
        try:
            count = exportToMap(self.mapsFile, self.attributesFile)
        except (OSError, ValueError) as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        self.app.log_write(self.texts["exported"].format(count=count))
        self.setStatus(self.texts["exported_status"], "ok")

    def saveForBuild(self):
        ok = self.save()
        if ok and self.app.script_running:
            self.setStatus(self.texts["build_busy"], MODIFIED_ROLE)
        return ok

    def saveAndBuild(self):
        self.app.save_and_build(self.saveForBuild)   # guarda y, si no hay otro script, compila

    def canLeave(self):
        """Al salir con cambios: guardar (si falla, no se sale), descartar o cancelar."""
        if not hasattr(self, "values") or not (self.changes() or self.invalid):
            return True
        answer = askYesNoCancel(self, self.texts["title"], self.texts["unsaved"])
        if answer is None:
            return False
        if answer:
            return self.save()
        # descartados: si el launcher vuelve a preguntar ya no hay cambios
        self.values = dict(self.original)
        self.invalid.clear()
        self.refreshRows()
        self.updateCategoryButtons()
        return True

    def closeEditor(self):
        # no se llama close() para no tapar QWidget.close()
        if self.canLeave():
            self.app.show_log()
