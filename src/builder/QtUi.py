# -*- coding: utf-8 -*-
"""Piezas comunes de la interfaz Qt (PySide6): tema claro/oscuro, pagina de editor y dialogos.

Todas las pantallas del launcher son QWidget que se muestran en el area central. El aspecto se
define una sola vez aqui con una hoja de estilos; los widgets solo indican su papel con
propiedades dinamicas:

    boton.setProperty("kind", "primary" | "danger" | "ghost" | "nav" | "navHeader")
    etiqueta.setProperty("role", "title" | "heading" | "muted" | "mono" | "accent" | "error" | "ok")

Asi un editor no pone colores ni tamanos de letra a mano y todo cambia con el tema y con el
tamano de letra de los ajustes.
"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QFrame, QHBoxLayout,
                               QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget)

# Colores de cada tema
THEMES = {
    "light": {
        "bg": "#f3f4f6", "panel": "#e5e7eb", "panel2": "#d9dce1", "field": "#ffffff", "border": "#c4c8cf",
        "text": "#111827", "muted": "#5b6270", "heading": "#004c99", "accent": "#008888", "accentHover": "#00a3a3",
        "accentText": "#ffffff", "hover": "#d1d5db", "selected": "#c9e6e6", "danger": "#d43a3a",
        "dangerHover": "#fbe4e4", "ok": "#178a2e", "error": "#d43a3a", "log": "#e9ebee", "logText": "#111827",
        "warn": "#b07800", "viewer": "#c3c8cf",
    },
    "dark": {
        "bg": "#0b0b0d", "panel": "#17171a", "panel2": "#202024", "field": "#141417", "border": "#2e2e34",
        "text": "#e6e6e6", "muted": "#8a8f98", "heading": "#00e5e5", "accent": "#008888", "accentHover": "#00a8a8",
        "accentText": "#ffffff", "hover": "#26262b", "selected": "#0f3b3b", "danger": "#ff5c5c",
        "dangerHover": "#3a1414", "ok": "#4cd964", "error": "#ff5c5c", "log": "#111114", "logText": "#e6e6e6",
        "warn": "#ffdd55", "viewer": "#202024",
    },
}

BASE_FONT_SIZE = 10          # puntos de la letra normal con tamano 1x
_current = {"theme": "light", "scale": 1.0}


def colors():
    """Colores del tema activo (para lo que se pinta a mano: lienzos, log...)."""
    return THEMES[_current["theme"]]


def onViewer(image):
    """Imagen sobre el fondo de los visores (gris claro en el tema claro): lo blanco y lo transparente
    se distinguen. Para las miniaturas, que no tienen fondo propio."""
    from PySide6.QtGui import QImage, QPainter
    result = QImage(image.size(), QImage.Format.Format_RGB32)
    result.fill(QColor(colors()["viewer"]))
    painter = QPainter(result)
    painter.drawImage(0, 0, image)
    painter.end()
    return result


def fontScale():
    return _current["scale"]


def monoFont(pointSize=None):
    font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    font.setPointSizeF(pointSize or BASE_FONT_SIZE * _current["scale"])
    return font


def styleSheet(c, scale):
    def pt(size):
        return f"{size * scale:.1f}pt"
    return f"""
    QWidget {{ color: {c['text']}; font-size: {pt(BASE_FONT_SIZE)}; }}
    QMainWindow, #page, #central {{ background: {c['bg']}; }}
    QToolTip {{ background: {c['panel']}; color: {c['text']}; border: 1px solid {c['border']}; padding: 4px; }}

    #topHeader, #menuBar {{ background: {c['panel']}; }}
    #menuBar, #topHeader {{ border-bottom: 1px solid {c['border']}; }}
    #sidePanel {{ background: {c['panel']}; border-radius: 8px; }}
    #sidePanel[floating="true"] {{ border-top-left-radius: 0; border-bottom-left-radius: 0; }}
    #card {{ background: {c['panel']}; border-radius: 8px; }}
    #viewer {{ background: {c['viewer']}; border-radius: 4px; }}
    #separator {{ background: {c['border']}; max-height: 1px; min-height: 1px; }}

    QLabel[role="title"] {{ color: {c['heading']}; font-size: {pt(16)}; font-weight: bold; }}
    QLabel[role="heading"] {{ color: {c['heading']}; font-size: {pt(12)}; font-weight: bold; }}
    QLabel[role="project"] {{ color: {c['heading']}; font-size: {pt(14)}; font-weight: bold; }}
    QLabel[role="muted"] {{ color: {c['muted']}; }}
    QLabel[role="accent"] {{ color: {c['accent']}; font-weight: bold; }}
    QLabel[role="error"] {{ color: {c['error']}; }}
    QLabel[role="ok"] {{ color: {c['ok']}; }}
    QLabel[role="warn"] {{ color: {c['warn']}; font-weight: bold; }}

    QPushButton {{ background: transparent; border: 1px solid {c['border']}; border-radius: 6px;
                   padding: 6px 14px; font-weight: bold; }}
    QPushButton:hover {{ background: {c['hover']}; }}
    QPushButton:disabled {{ color: {c['muted']}; border-color: {c['panel2']}; }}
    QPushButton[kind="primary"] {{ background: {c['accent']}; border: none; color: {c['accentText']}; }}
    QPushButton[kind="primary"]:hover {{ background: {c['accentHover']}; }}
    QPushButton[kind="primary"]:disabled {{ background: {c['panel2']}; color: {c['muted']}; }}
    QPushButton[kind="danger"] {{ color: {c['danger']}; border: 1px solid {c['danger']}; }}
    QPushButton[kind="danger"]:hover {{ background: {c['dangerHover']}; }}
    QPushButton[kind="menu"] {{ border: none; padding: 5px 12px; text-align: left; }}
    QPushButton[kind="menu"]::menu-indicator {{ image: none; width: 0; }}
    QPushButton[kind="menu"]:checked {{ background: {c['selected']}; color: {c['heading']}; }}
    QPushButton[kind="donate"] {{ border: none; color: {c['danger']}; }}
    QPushButton[kind="nav"] {{ border: none; text-align: left; padding: 6px 12px; font-weight: normal; }}
    QPushButton[kind="nav"][modified="true"] {{ color: {c['warn']}; }}
    QPushButton[kind="nav"]:checked {{ background: {c['selected']}; color: {c['heading']}; font-weight: bold; }}
    QPushButton[kind="navHeader"] {{ border: none; text-align: left; padding: 7px 12px; color: {c['heading']}; }}
    QPushButton[kind="navHeader"]:checked {{ background: {c['selected']}; }}
    QPushButton[kind="toggle"] {{ padding: 4px 12px; font-weight: normal; }}
    QPushButton[kind="toggle"]:checked {{ background: {c['accent']}; color: {c['accentText']}; border-color: {c['accent']}; }}

    QLineEdit, QSpinBox, QComboBox, QPlainTextEdit, QTextEdit {{
        background: {c['field']}; border: 1px solid {c['border']}; border-radius: 5px; padding: 4px 6px;
        selection-background-color: {c['accent']}; selection-color: {c['accentText']}; }}
    QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {c['accent']}; }}
    QLineEdit[invalid="true"] {{ border-color: {c['error']}; }}
    QComboBox QAbstractItemView {{ background: {c['field']}; border: 1px solid {c['border']};
                                   selection-background-color: {c['accent']}; selection-color: {c['accentText']}; }}
    #log {{ background: {c['log']}; color: {c['logText']}; border: 1px solid {c['border']}; border-radius: 6px; }}

    QListWidget, QTreeWidget, QTableWidget, QTableView {{ background: {c['field']}; border: 1px solid {c['border']};
        border-radius: 6px; outline: none; alternate-background-color: {c['panel']}; gridline-color: {c['border']}; }}
    QListWidget::item {{ padding: 5px 8px; border-radius: 4px; }}
    QListWidget::item:hover, QTreeWidget::item:hover {{ background: {c['hover']}; }}
    QListWidget::item:selected, QTreeWidget::item:selected, QTableView::item:selected {{
        background: {c['selected']}; color: {c['heading']}; }}
    QHeaderView::section {{ background: {c['panel']}; color: {c['muted']}; border: none;
                            border-bottom: 1px solid {c['border']}; padding: 5px 8px; font-weight: bold; }}

    QScrollArea {{ background: transparent; border: none; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {c['panel2']}; border-radius: 4px; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {c['accent']}; }}
    QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
    QScrollBar::handle:horizontal {{ background: {c['panel2']}; border-radius: 4px; min-width: 30px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

    QProgressBar {{ background: {c['panel2']}; border: none; border-radius: 3px; max-height: 6px; }}
    QProgressBar::chunk {{ background: {c['accent']}; border-radius: 3px; }}

    QCheckBox::indicator {{ width: 15px; height: 15px; border: 1px solid {c['border']}; border-radius: 4px;
                            background: {c['field']}; }}
    QCheckBox::indicator:hover {{ border-color: {c['accent']}; }}
    QCheckBox::indicator:checked {{ background: {c['accent']}; border-color: {c['accent']}; }}

    QMenu {{ background: {c['field']}; border: 1px solid {c['border']}; padding: 4px; }}
    QMenu::item {{ padding: 6px 24px 6px 14px; border-radius: 4px; }}
    QMenu::item:selected {{ background: {c['accent']}; color: {c['accentText']}; }}
    QMenu::item:disabled {{ color: {c['muted']}; }}
    QMenu::separator {{ height: 1px; background: {c['border']}; margin: 4px 8px; }}
    """


def applyTheme(theme="light", scale=1.0):
    """Aplica el tema (light/dark) y la escala de letra a toda la aplicacion."""
    app = QApplication.instance()
    _current["theme"] = theme if theme in THEMES else "light"
    _current["scale"] = scale
    c = colors()
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(c["bg"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(c["text"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(c["field"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(c["panel"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(c["text"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(c["panel"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(c["text"]))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(c["accent"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(c["accentText"]))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(c["panel"]))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(c["text"]))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(c["muted"]))
    app.setPalette(palette)
    font = app.font()
    font.setPointSizeF(BASE_FONT_SIZE * scale)
    app.setFont(font)
    app.setStyleSheet(styleSheet(c, scale))


# ---------------------------------------------------------------- widgets

def button(text, kind=None, callback=None, parent=None, tooltip=None):
    btn = QPushButton(text, parent)
    if kind:
        btn.setProperty("kind", kind)
    if callback:
        btn.clicked.connect(lambda _checked=False: callback())
    if tooltip:
        btn.setToolTip(tooltip)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    return btn


def label(text="", role=None, parent=None, wrap=False):
    lbl = QLabel(text, parent)
    if role:
        lbl.setProperty("role", role)
    if wrap:
        lbl.setWordWrap(True)
    return lbl


def setRole(widget, role):
    """Cambia el papel (y con el el estilo) de un widget ya creado."""
    widget.setProperty("role", role)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def setFlag(widget, name, value):
    """Propiedad booleana de estilo (p. ej. invalid) y repinta el widget."""
    widget.setProperty(name, bool(value))
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def floatingPanel(panel):
    """Da a un QFrame aspecto de panel flotante: fondo propio, borde redondeado y sombra."""
    from PySide6.QtWidgets import QGraphicsDropShadowEffect
    c = colors()
    panel.setObjectName("floatPanel")
    panel.setStyleSheet(f"#floatPanel {{ background: {c['field']}; border: 1px solid {c['border']}; "
                        f"border-radius: 10px; }}")
    shadow = QGraphicsDropShadowEffect(panel)
    shadow.setBlurRadius(24)
    shadow.setOffset(0, 4)
    shadow.setColor(QColor(0, 0, 0, 90))
    panel.setGraphicsEffect(shadow)
    return panel


def separator(parent=None):
    line = QFrame(parent)
    line.setObjectName("separator")
    return line


class EditorPage(QWidget):
    """Pagina estandar de editor: cabecera (titulo + controles a la derecha), cuerpo y pie.

        page = EditorPage(app, "TITULO")
        page.headerLayout.addWidget(...)        # controles a la derecha del titulo
        page.body.addWidget(...)                # contenido
        page.addFooterButton("CERRAR", "danger", page.app.show_log)            # a la derecha
        page.addFooterButton("IMPORTAR", None, callback, left=True)            # a la izquierda
    """

    def __init__(self, app, title="", parent=None):
        super().__init__(parent)
        self.app = app
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 16, 24, 16)
        outer.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(10)
        self.titleLabel = label(title, "title")
        header.addWidget(self.titleLabel)
        header.addStretch(1)
        self.headerLayout = header
        outer.addLayout(header)
        outer.addWidget(separator())

        self.body = QVBoxLayout()
        self.body.setSpacing(8)
        outer.addLayout(self.body, 1)

        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.footerLeft = QHBoxLayout()
        self.footerLeft.setSpacing(10)
        self.footerRight = QHBoxLayout()
        self.footerRight.setSpacing(10)
        self.statusLabel = label("", "muted")
        footer.addLayout(self.footerLeft)
        footer.addWidget(self.statusLabel, 1)
        footer.addLayout(self.footerRight)
        outer.addLayout(footer)

    def addFooterButton(self, text, kind=None, callback=None, left=False):
        """Los de la derecha se anaden de derecha a izquierda (el primero queda a la derecha del todo)."""
        btn = button(text, kind, callback)
        if left:
            self.footerLeft.addWidget(btn)
        else:
            self.footerRight.insertWidget(0, btn)
        return btn

    def setStatus(self, text, role="muted"):
        self.statusLabel.setText(text)
        setRole(self.statusLabel, role)

    def canLeave(self):
        """El launcher lo pregunta antes de cambiar de pagina; un editor con cambios puede pedir confirmacion."""
        return True


# ---------------------------------------------------------------- dialogos

def info(parent, title, text):
    QMessageBox.information(parent, title, text)


def warning(parent, title, text):
    QMessageBox.warning(parent, title, text)


def error(parent, title, text):
    QMessageBox.critical(parent, title, text)


def confirm(parent, title, text, warn=False):
    icon = QMessageBox.Icon.Warning if warn else QMessageBox.Icon.Question
    box = QMessageBox(icon, title, text, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, parent)
    box.setDefaultButton(QMessageBox.StandardButton.No if warn else QMessageBox.StandardButton.Yes)
    return box.exec() == QMessageBox.StandardButton.Yes


def askYesNoCancel(parent, title, text):
    """True (si), False (no) o None (cancelar)."""
    answer = QMessageBox.question(parent, title, text,
                                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No |
                                  QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Yes)
    if answer == QMessageBox.StandardButton.Yes:
        return True
    if answer == QMessageBox.StandardButton.No:
        return False
    return None


def askText(parent, title, prompt, initial=""):
    """Texto introducido (sin espacios alrededor) o None si se cancela."""
    text, ok = QInputDialog.getText(parent, title, prompt, QLineEdit.EchoMode.Normal, initial)
    return text.strip() if ok else None


def askNameAndChoice(parent, title, prompt, nameLabel, choiceLabel, items, current=0, name="", note=None):
    """Una sola ventana con un nombre y una opcion de items. note(indice) da el texto de ayuda de la opcion
    elegida (se actualiza al cambiarla). Devuelve (nombre sin espacios alrededor, indice) o None si se cancela."""
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    dialog.setMinimumWidth(460)
    layout = QVBoxLayout(dialog)
    text = QLabel(prompt)
    text.setWordWrap(True)
    layout.addWidget(text)
    form = QFormLayout()
    nameEdit = QLineEdit(name)
    combo = QComboBox()
    combo.addItems(items)
    combo.setCurrentIndex(current)
    form.addRow(nameLabel, nameEdit)
    form.addRow(choiceLabel, combo)
    layout.addLayout(form)
    noteLabel = QLabel()
    noteLabel.setWordWrap(True)
    layout.addWidget(noteLabel)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    okButton = buttons.button(QDialogButtonBox.StandardButton.Ok)

    def refresh():
        okButton.setEnabled(bool(nameEdit.text().strip()))
        noteText = note(combo.currentIndex()) if note else ""
        noteLabel.setText(noteText)
        noteLabel.setVisible(bool(noteText))

    nameEdit.textChanged.connect(refresh)
    combo.currentIndexChanged.connect(refresh)
    refresh()
    nameEdit.setFocus()
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return None
    return nameEdit.text().strip(), combo.currentIndex()
