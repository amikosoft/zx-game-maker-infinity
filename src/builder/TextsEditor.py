# -*- coding: utf-8 -*-
"""Editor de los textos del juego (langs/texts_<codigo>.bas del proyecto), en una tabla:
clave | texto (editable) | longitud. Un selector arriba elige el idioma y permite crear otro."""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QAbstractItemView, QButtonGroup, QCheckBox, QHeaderView, QTableWidget, QTableWidgetItem

from builder import QtUi
from builder.GameAttributes import getGameAttribute
from builder.GameLanguages import createLanguage, isValidLanguageCode, languageFile, listLanguages
from builder.helper import LANGS_FOLDER, MAPS_FILE, PROJECT_NAME
from builder.HudMessages import HUD_MESSAGES, MESSAGE_LENGTH, MESSAGE_PROPERTIES
from builder.LanguageManager import LanguageManager

# textos de los mensajes del HUD (constantes TEXT_*): tienen un hueco fijo de MESSAGE_LENGTH letras
HUD_TEXT_KEYS = {const for _index, const, _default in HUD_MESSAGES}
HUD_TEXT_INDEX = {const: index for index, const, _default in HUD_MESSAGES}

TEXTS = {
    "Spanish": {
        "add": "+ Nuevo idioma",
        "prompt": "Código del idioma nuevo (p. ej. fr, pt, it).\nSe creará copiando los textos de «{base}» para que los traduzcas.",
        "invalid": "Código no válido: usa de 2 a 8 letras minúsculas, números o _, empezando por una letra.",
        "exists": "El idioma «{code}» ya existe en este proyecto.",
        "created": "Idioma «{code}» creado en projects/{project}/langs/texts_{code}.bas a partir de «{base}».\n"
                   "Tradúcelo y elige gameLanguage = {code} en los atributos del juego para compilarlo.\n"
                   "Las pantallas en ese idioma se llaman <pantalla>_{code}.scr y los textos de aventura usan la propiedad «{code}».",
        "none": "Este proyecto no tiene ficheros de idioma (langs/texts_<código>.bas).",
        "title": "EDITOR DE TEXTOS DEL JUEGO",
        "save": "GUARDAR",
        "save_build": "GUARDAR Y COMPILAR",
        "close": "CERRAR",
        "not_found": "No se encuentra el fichero: {file}",
        "saved": "Textos guardados en {file}",
        "saved_log": "Textos guardados en {file}\n",
        "save_error": "No se han podido guardar los textos.",
        "unsaved": "Hay textos sin guardar. ¿Guardar antes de salir?",
        "key": "Clave", "value": "Texto", "length": "Long.",
        "pending": "{count} cambios sin guardar",
        "hud_tip": "Mensaje del HUD: máximo {max} letras (se centra en su hueco). Más largo se corta.",
        "group_hud": "MENSAJES DEL HUD (máximo {max} letras)",
        "group_other": "RESTO DE TEXTOS",
        "only_applies": "Solo los mensajes que aplican a mi juego (según configuración)",
    },
    "English": {
        "add": "+ New language",
        "prompt": "Code of the new language (e.g. fr, pt, it).\nIt will be created copying the \"{base}\" texts for you to translate.",
        "invalid": "Invalid code: use 2 to 8 lowercase letters, digits or _, starting with a letter.",
        "exists": "Language \"{code}\" already exists in this project.",
        "created": "Language \"{code}\" created in projects/{project}/langs/texts_{code}.bas from \"{base}\".\n"
                   "Translate it and choose gameLanguage = {code} in the game attributes to build it.\n"
                   "Screens in that language are named <screen>_{code}.scr and adventure texts use the \"{code}\" property.",
        "none": "This project has no language files (langs/texts_<code>.bas).",
        "title": "GAME TEXTS EDITOR",
        "save": "SAVE",
        "save_build": "SAVE AND BUILD",
        "close": "CLOSE",
        "not_found": "File not found: {file}",
        "saved": "Texts saved in {file}",
        "saved_log": "Texts saved in {file}\n",
        "save_error": "Could not save texts.",
        "unsaved": "There are unsaved texts. Save before leaving?",
        "key": "Key", "value": "Text", "length": "Len.",
        "pending": "{count} unsaved changes",
        "hud_tip": "HUD message: {max} letters at most (centred in its slot). Longer ones are cut.",
        "group_hud": "HUD MESSAGES (max {max} letters)",
        "group_other": "OTHER TEXTS",
        "only_applies": "Only the messages that apply to my game (depending on settings)",
    },
}


class TextsEditor(QtUi.EditorPage):
    def __init__(self, app):
        self.t = TEXTS.get(app.current_lang, TEXTS["English"])
        super().__init__(app, self.t["title"])
        self.manager = None
        self.original = {}
        self.loading = False

        # selector de idioma (botones exclusivos) + alta de idioma
        self.langGroup = QButtonGroup(self)
        self.langGroup.setExclusive(True)
        self.langButtons = {}
        self.headerLayout.addWidget(QtUi.button(self.t["add"], None, self.addLanguage))

        # filtro: oculta los mensajes del HUD que no se usan con la configuracion del proyecto
        self.onlyApplies = QCheckBox(self.t["only_applies"])
        self.onlyApplies.toggled.connect(self.applyFilter)
        self.body.addWidget(self.onlyApplies)
        self.applicable = {}

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([self.t["key"], self.t["value"], self.t["length"]])
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.AllEditTriggers)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.itemChanged.connect(self.onItemChanged)
        self.body.addWidget(self.table)
        self.message = QtUi.label("", "error")
        self.message.hide()
        self.body.addWidget(self.message)

        self.addFooterButton(self.t["save_build"], "primary", lambda: app.save_and_build(self.save))
        self.addFooterButton(self.t["save"], "primary", self.save)
        self.addFooterButton(self.t["close"], "danger", app.show_log)

        languages = listLanguages(LANGS_FOLDER)
        gameLanguage = str(getGameAttribute("gameLanguage", "en", MAPS_FILE)).lower()
        initial = gameLanguage if gameLanguage in languages else (languages[0] if languages else "")
        self.buildLanguageButtons(languages, initial)
        self.loadLanguage(initial)

    # ------------------------------------------------------------------ idiomas
    def buildLanguageButtons(self, languages, selected):
        for btn in self.langButtons.values():
            self.langGroup.removeButton(btn)
            btn.deleteLater()
        self.langButtons = {}
        # a la izquierda del boton de alta (que es el ultimo de la cabecera)
        position = self.headerLayout.count() - 1
        for code in languages:
            btn = QtUi.button(code, "toggle")
            btn.setCheckable(True)
            btn.setChecked(code == selected)
            btn.clicked.connect(lambda _c=False, c=code: self.switchLanguage(c))
            self.langGroup.addButton(btn)
            self.headerLayout.insertWidget(position, btn)
            position += 1
            self.langButtons[code] = btn

    def currentLanguage(self):
        btn = self.langGroup.checkedButton()
        return btn.text() if btn else ""

    def switchLanguage(self, code):
        if code == getattr(self, "loadedLanguage", None):
            return
        if not self.canLeave():
            self.langButtons[self.loadedLanguage].setChecked(True)
            return
        self.loadLanguage(code)

    def loadLanguage(self, code):
        self.loadedLanguage = code
        self.manager = None
        self.original = {}
        self.loading = True
        self.table.setRowCount(0)
        self.loading = False
        self.message.hide()
        if not code:
            self.showMessage(self.t["none"])
            return
        path = os.path.join(os.getcwd(), languageFile(LANGS_FOLDER, code))
        if not os.path.exists(path):
            self.showMessage(self.t["not_found"].format(file=os.path.basename(path)))
            return
        self.manager = LanguageManager(path)
        entries = self.manager.get_entries()
        # dos grupos en la misma tabla: mensajes del HUD (con su limite) y el resto; cada uno con su cabecera
        hudEntries = [e for e in entries if e["key"].upper() in HUD_TEXT_KEYS]
        otherEntries = [e for e in entries if e["key"].upper() not in HUD_TEXT_KEYS]
        groups = [(self.t["group_hud"].format(max=MESSAGE_LENGTH), hudEntries),
                  (self.t["group_other"], otherEntries)]
        rows = []
        for title, group in groups:
            if group:
                rows.append(("header", title))
                rows.extend(("entry", e) for e in group)
        self.applicable = self.applicableMessages()
        self.loading = True
        self.table.setRowCount(len(rows))
        for row, (kind, data) in enumerate(rows):
            if kind == "header":
                self.setHeaderRow(row, data)
                continue
            entry = data
            keyItem = QTableWidgetItem(entry["key"])
            keyItem.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            keyItem.setFont(QtUi.monoFont())
            valueItem = QTableWidgetItem(entry["value"])
            lengthItem = QTableWidgetItem(self.lengthText(entry["key"], entry["value"]))
            lengthItem.setFlags(Qt.ItemFlag.ItemIsEnabled)
            lengthItem.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row, 0, keyItem)
            self.table.setItem(row, 1, valueItem)
            self.table.setItem(row, 2, lengthItem)
            self.original[entry["key"]] = entry["value"]
            self.styleRow(row)
        self.loading = False
        self.applyFilter()
        self.updatePending()

    @staticmethod
    def applicableMessages():
        """Mensajes del HUD (constante TEXT_*) que se usan con la configuracion del proyecto: con los mensajes
        activados y las propiedades de cada uno (MESSAGE_PROPERTIES)."""
        def flag(name, default):
            return bool(getGameAttribute(name, default, MAPS_FILE))
        messagesOn = flag("hudMessagesEnabled", False) or flag("hudShowEnemiesEnergyBar", False)
        result = {}
        for const, index in HUD_TEXT_INDEX.items():
            props = MESSAGE_PROPERTIES.get(index, ())
            result[const] = messagesOn and all(flag(prop, prop != "checkpointsEnabled") for prop in props)
        return result

    def applyFilter(self, *_args):
        """Con el filtro activo, las filas de HUD que no aplican quedan ocultas (siguen guardandose)."""
        only = self.onlyApplies.isChecked()
        for row in range(self.table.rowCount()):
            if self.isHeaderRow(row):
                continue
            key = self.table.item(row, 0).text().upper()
            hidden = only and key in HUD_TEXT_KEYS and not self.applicable.get(key, False)
            self.table.setRowHidden(row, hidden)

    def setHeaderRow(self, row, title):
        """Cabecera de grupo: una fila de solo lectura que ocupa todo el ancho (no es un texto)."""
        self.table.setSpan(row, 0, 1, 3)
        titleItem = QTableWidgetItem(title)
        titleItem.setFlags(Qt.ItemFlag.ItemIsEnabled)
        titleItem.setData(Qt.ItemDataRole.UserRole, "header")
        titleItem.setBackground(QBrush(QColor(QtUi.colors()["ok"]).lighter(180)))
        font = titleItem.font()
        font.setBold(True)
        titleItem.setFont(font)
        self.table.setItem(row, 0, titleItem)

    def isHeaderRow(self, row):
        item = self.table.item(row, 0)
        return item is not None and item.data(Qt.ItemDataRole.UserRole) == "header"

    def showMessage(self, text):
        self.message.setText(text)
        self.message.show()

    def addLanguage(self):
        base = self.currentLanguage()
        if not base:
            QtUi.error(self.app, self.t["add"], self.t["none"])
            return
        code = QtUi.askText(self.app, self.t["add"], self.t["prompt"].format(base=base))
        if not code:
            return
        code = code.lower()
        if not isValidLanguageCode(code):
            QtUi.error(self.app, self.t["add"], self.t["invalid"])
            return
        if not self.canLeave():
            return
        try:
            createLanguage(LANGS_FOLDER, code, base)
        except FileExistsError:
            QtUi.error(self.app, self.t["add"], self.t["exists"].format(code=code))
            return
        self.buildLanguageButtons(listLanguages(LANGS_FOLDER), code)
        self.loadLanguage(code)
        QtUi.info(self.app, self.t["add"], self.t["created"].format(code=code, base=base, project=PROJECT_NAME))

    # ------------------------------------------------------------------ edicion
    @staticmethod
    def lengthText(key, value):
        """Longitud a mostrar: en los mensajes del HUD, la de su hueco (5/10)."""
        if key.upper() in HUD_TEXT_KEYS:
            return f"{len(value)}/{MESSAGE_LENGTH}"
        return str(len(value))

    def styleRow(self, row):
        """Los mensajes del HUD muestran el limite de letras; si se pasa, la longitud sale en rojo."""
        if self.isHeaderRow(row):
            return
        keyItem = self.table.item(row, 0)
        valueItem = self.table.item(row, 1)
        lengthItem = self.table.item(row, 2)
        if not (keyItem and valueItem and lengthItem):
            return
        if keyItem.text().upper() not in HUD_TEXT_KEYS:
            keyItem.setToolTip("")
            valueItem.setToolTip("")
            lengthItem.setToolTip("")
            lengthItem.setForeground(QBrush())
            return
        tip = self.t["hud_tip"].format(max=MESSAGE_LENGTH)
        keyItem.setToolTip(tip)
        valueItem.setToolTip(tip)
        lengthItem.setToolTip(tip)
        tooLong = len(valueItem.text()) > MESSAGE_LENGTH
        lengthItem.setForeground(QBrush(QColor(QtUi.colors()["error"])) if tooLong else QBrush())

    def onItemChanged(self, item):
        if self.loading or item.column() != 1 or self.isHeaderRow(item.row()):
            return
        lengthItem = self.table.item(item.row(), 2)
        if lengthItem:
            lengthItem.setText(self.lengthText(self.table.item(item.row(), 0).text(), item.text()))
        self.styleRow(item.row())
        self.updatePending()

    def values(self):
        return {self.table.item(row, 0).text(): self.table.item(row, 1).text()
                for row in range(self.table.rowCount()) if not self.isHeaderRow(row)}

    def changes(self):
        return {key: value for key, value in self.values().items() if self.original.get(key) != value}

    def updatePending(self):
        count = len(self.changes())
        self.setStatus(self.t["pending"].format(count=count) if count else "", "warn")

    def save(self):
        if not self.manager:
            return False
        for key, value in self.values().items():
            self.manager.update_value(key, value)
        if not self.manager.save():
            QtUi.error(self.app, "Error", self.t["save_error"])
            return False
        fileName = os.path.basename(self.manager.file_path)
        self.original = self.values()
        self.setStatus(self.t["saved"].format(file=fileName), "ok")
        self.app.log_write(self.t["saved_log"].format(file=fileName))
        return True

    def canLeave(self):
        if not self.manager or not self.changes():
            return True
        answer = QtUi.askYesNoCancel(self.app, self.t["title"], self.t["unsaved"])
        if answer is None:
            return False
        return self.save() if answer else True
