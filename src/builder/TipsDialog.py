# -*- coding: utf-8 -*-
"""Consejo del dia del lanzador: sale al arrancar (si "show_tips" en config.json) y desde Soporte > Consejos.

Los consejos estan en ui/tips_<idioma>.txt, separados por una linea en blanco:
    # Titulo
    Texto (una o varias lineas)
    -> pagina.md          (opcional: boton para abrirla en la documentacion)
Cada vez que se abre muestra el siguiente al ultimo visto ("tip_index").
"""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QHBoxLayout, QPlainTextEdit, QVBoxLayout

from builder import QtUi


def loadTips(lang):
    """[(titulo, texto, pagina o None), ...] de ui/tips_<es|en>.txt."""
    path = os.path.join("ui", "tips_es.txt" if lang == "Spanish" else "tips_en.txt")
    try:
        with open(path, encoding="utf-8") as f:
            blocks = f.read().split("\n\n")
    except OSError:
        return []
    tips = []
    for block in blocks:
        lines = [line.rstrip() for line in block.strip().splitlines()]
        if not lines:
            continue
        title = lines.pop(0).lstrip("# ") if lines[0].startswith("#") else ""
        page = lines.pop()[2:].strip() if lines and lines[-1].startswith("->") else None
        tips.append((title, "\n".join(lines), page))
    return tips


class TipsDialog(QDialog):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        texts = app.texts()
        self.tips = loadTips(app.current_lang)
        self.index = app.app_settings.get("tip_index", 0) % max(len(self.tips), 1)
        self.setWindowTitle(texts.get("tips_title", "Amikonsejos"))
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setModal(True)
        self.setMinimumSize(520, 260)

        layout = QVBoxLayout(self)
        self.title = QtUi.label("", "heading", wrap=True)
        self.body = QPlainTextEdit()
        self.body.setReadOnly(True)
        self.body.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)   # el texto se ajusta al ancho
        layout.addWidget(self.title)
        layout.addWidget(self.body, 1)

        # "Mostrar al iniciar" a la izquierda y el numero de consejo a la derecha, en la misma fila
        row = QHBoxLayout()
        self.startup = QCheckBox(texts.get("tips_startup", "Show at startup"))
        self.startup.setChecked(app.app_settings.get("show_tips", True))
        self.startup.toggled.connect(self.saveStartup)
        self.startupWas = self.startup.isChecked()
        # "n / total  titulo" de cada consejo: se puede saltar a cualquiera
        self.counter = QComboBox()
        self.counter.setMaxVisibleItems(15)
        self.counter.addItems([f"{n} / {len(self.tips)}  {title}" for n, (title, _, _) in enumerate(self.tips, 1)])
        self.counter.activated.connect(self.select)
        row.addWidget(self.startup)
        row.addStretch(1)
        row.addWidget(self.counter)
        layout.addLayout(row)

        buttons = QHBoxLayout()
        self.docs = QtUi.button(texts.get("tips_docs", "See documentation"), callback=self.openDocs)
        buttons.addWidget(self.docs)
        buttons.addStretch(1)
        buttons.addWidget(QtUi.button(texts.get("tips_prev", "‹ Previous"), callback=lambda: self.move(-1)))
        buttons.addWidget(QtUi.button(texts.get("tips_next", "Next ›"), "primary", lambda: self.move(1)))
        buttons.addWidget(QtUi.button(texts.get("tips_close", "Close"), callback=self.close))
        layout.addLayout(buttons)
        self.show_tip()

    def show_tip(self):
        if not self.tips:
            self.title.setText("")
            self.body.setPlainText("ui/tips_*.txt ?")
            self.docs.hide()
            return
        title, text, page = self.tips[self.index]
        self.title.setText(title)
        self.body.setPlainText(text)
        self.counter.setCurrentIndex(self.index)
        self.docs.setVisible(bool(page))
        # la proxima vez se empieza por el siguiente
        self.app.app_settings["tip_index"] = self.index + 1
        self.app.save_settings()

    def move(self, step):
        if self.tips:
            self.index = (self.index + step) % len(self.tips)
            self.show_tip()

    def select(self, index):
        self.index = index
        self.show_tip()

    def done(self, result):
        # cualquier cierre (Cerrar, X, Escape): si acaba de quitar "Mostrar al iniciar", que sepa como volver a abrirlos
        super().done(result)
        if self.startupWas and not self.startup.isChecked():
            self.startupWas = False
            texts = self.app.texts()
            QtUi.info(self.app, texts.get("tips_title", "Amikonsejos"),
                      texts.get("tips_reopen", "You can open them again from Support → Amikonsejos."))

    def saveStartup(self, checked):
        self.app.app_settings["show_tips"] = checked
        self.app.save_settings()

    def openDocs(self):
        from builder.DocsView import DOCS_FOLDER
        page = self.tips[self.index][2]
        self.close()   # es modal: si siguiera abierta, la ventana de la documentacion no se podria usar
        self.app.open_docs()
        self.app.docs_window.openPage(DOCS_FOLDER / page)
