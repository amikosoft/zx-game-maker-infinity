# -*- coding: utf-8 -*-
"""Editor de las opciones de modo consola (keys.cfg del proyecto)."""
import os

from PySide6.QtWidgets import QButtonGroup, QCheckBox, QFormLayout, QHBoxLayout, QLineEdit, QScrollArea, QWidget

from builder import QtUi
from builder.helper import KEYS_FILE
from builder.KeysConfigManager import KeysConfigManager

TEXTS = {
    "Spanish": {
        "title": "Opciones de configuración de The Spectrum",
        "save": "GUARDAR",
        "save_build": "GUARDAR Y COMPILAR",
        "close": "CERRAR",
        "saved": "Configuración de modo consola guardada",
        "saved_log": "Configuración de modo consola guardada en {file}\n",
        "save_error": "No se ha podido guardar keys.cfg",
        "unsaved": "Hay cambios sin guardar. ¿Guardar antes de salir?",
    },
    "English": {
        "title": "The Spectrum configuration options",
        "save": "SAVE",
        "save_build": "SAVE AND BUILD",
        "close": "CLOSE",
        "saved": "Console mode configuration saved",
        "saved_log": "Console mode configuration saved in {file}\n",
        "save_error": "Could not save keys.cfg",
        "unsaved": "There are unsaved changes. Save before leaving?",
    },
}

HIDDEN_KEYS = ("tape_acceleration", "joystick_type")
CHOICES = {"emulator_machine": ["128", "plus2"],
           "joystick_type": ["none", "kempston", "sinclair1", "sinclair2"]}


class KeysEditor(QtUi.EditorPage):
    def __init__(self, app):
        self.t = TEXTS.get(app.current_lang, TEXTS["English"])
        super().__init__(app, self.t["title"])
        self.manager = KeysConfigManager(os.path.join(os.getcwd(), KEYS_FILE))
        self.getters = {}   # clave -> funcion que devuelve el valor actual como texto

        content = QWidget()
        form = QFormLayout(content)
        form.setContentsMargins(4, 4, 12, 4)
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(8)
        for entry in self.manager.get_entries():
            key, value = entry["key"], entry["value"]
            if key in HIDDEN_KEYS:
                continue
            name = QtUi.label(key, "muted")
            name.setFont(QtUi.monoFont())
            form.addRow(name, self.fieldFor(key, value))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        self.body.addWidget(scroll)

        self.addFooterButton(self.t["save_build"], "primary", lambda: app.save_and_build(self.save))
        self.addFooterButton(self.t["save"], "primary", self.save)
        self.addFooterButton(self.t["close"], "danger", app.show_log)
        self.saved = self.values()

    def fieldFor(self, key, value):
        if key == "ula_plus":
            check = QCheckBox()
            check.setChecked(value.lower() == "true")
            self.getters[key] = lambda: "true" if check.isChecked() else "false"
            return check
        if key in CHOICES:
            box = QWidget()
            row = QHBoxLayout(box)
            row.setContentsMargins(0, 0, 0, 0)
            group = QButtonGroup(box)
            for option in CHOICES[key]:
                btn = QtUi.button(option, "toggle")
                btn.setCheckable(True)
                btn.setChecked(option == value)
                group.addButton(btn)
                row.addWidget(btn)
            row.addStretch(1)
            self.getters[key] = lambda g=group, v=value: g.checkedButton().text() if g.checkedButton() else v
            return box
        edit = QLineEdit(value)
        self.getters[key] = edit.text
        return edit

    def values(self):
        return {key: getter() for key, getter in self.getters.items()}

    def save(self):
        for key, value in self.values().items():
            self.manager.update_value(key, value)
        if not self.manager.save():
            QtUi.error(self.app, "Error", self.t["save_error"])
            return False
        self.saved = self.values()
        self.setStatus(self.t["saved"], "ok")
        self.app.log_write(self.t["saved_log"].format(file=KEYS_FILE))
        return True

    def canLeave(self):
        if self.values() == self.saved:
            return True
        answer = QtUi.askYesNoCancel(self.app, self.t["title"], self.t["unsaved"])
        if answer is None:
            return False
        return self.save() if answer else True
