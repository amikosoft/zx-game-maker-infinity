# -*- coding: utf-8 -*-
"""Contenido de output/map.txt (mapa de memoria que genera el compilador: direccion y etiqueta)."""
import os

from PySide6.QtWidgets import QLineEdit, QPlainTextEdit

from builder import QtUi

MAP_FILE = os.path.join("output", "map.txt")

TEXTS = {
    "Spanish": {
        "title": "map.txt",
        "help": "Mapa de memoria del último juego compilado: dirección de cada etiqueta del programa. "
                "La última línea es donde acaba el programa (no puede pasar de $C000).",
        "missing": "No existe output/map.txt: compila el juego para verlo.",
        "end": "Fin del programa: ${address} ({free} bytes libres hasta $C000)",
        "search": "Buscar etiqueta...",
        "reload": "RECARGAR",
        "close": "CERRAR",
    },
    "English": {
        "title": "map.txt",
        "help": "Memory map of the last built game: address of each program label. "
                "The last line is where the program ends (it can't go past $C000).",
        "missing": "output/map.txt does not exist: build the game to see it.",
        "end": "Program end: ${address} ({free} bytes free up to $C000)",
        "search": "Search label...",
        "reload": "RELOAD",
        "close": "CLOSE",
    },
}


class MapTxtView(QtUi.EditorPage):
    def __init__(self, app):
        self.t = TEXTS.get(app.current_lang, TEXTS["English"])
        super().__init__(app, self.t["title"])
        self.searchEntry = QLineEdit()
        self.searchEntry.setPlaceholderText(self.t["search"])
        self.searchEntry.setFixedWidth(260)
        self.searchEntry.returnPressed.connect(self.findNext)
        self.headerLayout.addWidget(self.searchEntry)
        self.body.addWidget(QtUi.label(self.t["help"], "muted", wrap=True))
        self.text = QPlainTextEdit()
        self.text.setObjectName("log")
        self.text.setReadOnly(True)
        self.text.setFont(QtUi.monoFont())
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.body.addWidget(self.text, 1)
        self.addFooterButton(self.t["close"], "danger", app.show_log)
        self.addFooterButton(self.t["reload"], None, self.load, left=True)
        self.load()

    def load(self):
        try:
            with open(MAP_FILE, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        except OSError:
            self.text.setPlainText(self.t["missing"])
            self.setStatus("", "muted")
            return
        self.text.setPlainText(content)
        # al final, donde acaba el programa
        cursor = self.text.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.text.setTextCursor(cursor)
        self.text.ensureCursorVisible()
        lines =[line for line in content.splitlines() if ":" in line]
        if lines:
            address = lines[-1].split(":")[0].strip()
            try:
                free = 0xC000 - int(address, 16)
                self.setStatus(self.t["end"].format(address=address, free=free), "ok" if free >= 0 else "error")
            except ValueError:
                self.setStatus("", "muted")

    def findNext(self):
        """Siguiente coincidencia (vuelve al principio al llegar al final)."""
        query = self.searchEntry.text().strip()
        if not query:
            return
        if not self.text.find(query):
            cursor = self.text.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            self.text.setTextCursor(cursor)
            self.text.find(query)
