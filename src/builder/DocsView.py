# -*- coding: utf-8 -*-
"""Documentacion del motor (docs/*.md) en una ventana aparte del launcher: indice a la izquierda y pagina a la derecha.

El indice sale de docs/README.md: cada "## Seccion" es una seccion y cada "- [Titulo](pagina.md)", una pagina.
Cada pagina se convierte a HTML (libreria markdown) y se pinta con una hoja de estilo con los colores del tema.
La referencia de atributos (AttributesReference) se genera al vuelo, asi que siempre esta al dia.
Los enlaces a otro .md se abren aqui; los de internet, en el navegador.
"""
import re
import unicodedata
import webbrowser
from pathlib import Path

import markdown
from PySide6.QtCore import QByteArray, QTimer, QUrl, Qt
from PySide6.QtGui import QColor, QImageReader, QKeySequence, QShortcut, QTextCursor, QTextDocument
from PySide6.QtWidgets import (QLineEdit, QListWidget, QListWidgetItem, QSplitter, QTextBrowser, QTextEdit, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from builder import QtUi
from configuration.project import ROOT_FOLDER

DOCS_FOLDER = ROOT_FOLDER / "docs"
INDEX_FILE = DOCS_FOLDER / "README.md"
IMAGE_MARGIN = 24   # hueco a la derecha de las imagenes ajustadas al ancho
MARKDOWN_EXTENSIONS = ["tables", "fenced_code", "sane_lists", "toc"]   # toc: ids en los titulos (enlaces #)
_imageSizes = {}    # ruta -> tamano real (QSize)

TEXTS = {
    "Spanish": {"title": "Documentación", "missing": "No se encuentra la documentación ({path}).",
                "search": "Buscar en la documentación...", "result": "1 coincidencia", "results": "{count} coincidencias",
                "none": "Sin resultados"},
    "English": {"title": "Documentation", "missing": "The documentation was not found ({path}).",
                "search": "Search the documentation...", "result": "1 match", "results": "{count} matches",
                "none": "No results"},
}


def readIndex():
    """[(seccion, [(titulo, fichero.md), ...]), ...] de docs/README.md."""
    sections = []
    try:
        lines = INDEX_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return sections
    for line in lines:
        if line.startswith("## "):
            sections.append((line[3:].strip(), []))
        elif sections and (match := re.match(r"\s*[-*]\s+\[([^\]]+)\]\(([^)]+\.md)\)", line)):
            sections[-1][1].append((match.group(1), match.group(2)))
    return sections


def styleSheet():
    """CSS de las paginas (el subconjunto que entiende Qt) con los colores y el tamano de letra del launcher."""
    c = QtUi.colors()
    size = QtUi.BASE_FONT_SIZE * QtUi.fontScale()
    return f"""
        body {{ color: {c['text']}; font-size: {size * 1.1:.1f}pt; }}
        h1 {{ color: {c['heading']}; font-size: {size * 2:.1f}pt; margin-top: 4px; margin-bottom: 14px; }}
        h2 {{ color: {c['heading']}; font-size: {size * 1.55:.1f}pt; margin-top: 22px; margin-bottom: 8px; }}
        h3 {{ color: {c['heading']}; font-size: {size * 1.25:.1f}pt; margin-top: 16px; margin-bottom: 6px; }}
        h4 {{ color: {c['heading']}; font-size: {size * 1.1:.1f}pt; margin-top: 12px; margin-bottom: 4px; }}
        p {{ margin-top: 4px; margin-bottom: 8px; line-height: 135%; }}
        li {{ margin-bottom: 4px; line-height: 135%; }}
        a {{ color: {c['accent']}; text-decoration: none; }}
        code {{ font-family: monospace; background-color: {c['panel']}; }}
        pre {{ font-family: monospace; background-color: {c['panel']}; padding: 8px; }}
        table {{ border-collapse: collapse; margin-top: 6px; margin-bottom: 12px; }}
        th {{ background-color: {c['panel2']}; border: 1px solid {c['border']}; padding: 5px; text-align: left; }}
        td {{ border: 1px solid {c['border']}; padding: 5px; vertical-align: top; }}
    """


def pageMarkdown(page):
    """Markdown de una pagina de docs/ (la referencia de atributos se genera del motor)."""
    from builder.AttributesReference import REFERENCE_PAGE, referenceMarkdown
    if Path(page).name == REFERENCE_PAGE:
        return referenceMarkdown()
    return (DOCS_FOLDER / page).read_text(encoding="utf-8")


def pageHtml(path, text):
    """HTML de una pagina: tablas a todo el ancho y rutas de imagenes absolutas (relativas al .md)."""
    html = markdown.markdown(text, extensions=MARKDOWN_EXTENSIONS)
    html = html.replace("<table>", '<table width="100%" cellspacing="0" cellpadding="5">')
    folder = Path(path).parent

    def absolute(match):
        src = match.group(2)
        if re.match(r"^[a-z]+:", src):
            return match.group(0)
        return f'{match.group(1)}"{QUrl.fromLocalFile(str((folder / src).resolve())).toString()}"'
    return re.sub(r'(<img[^>]*\ssrc=)"([^"]+)"', absolute, html)


def folded(text):
    """Texto en minusculas y sin tildes, caracter a caracter (misma longitud: las posiciones coinciden)."""
    return "".join((unicodedata.normalize("NFD", char)[0] if char.isalpha() else char).lower()[:1] or char
                   for char in text)


class SearchIndex:
    """Texto de cada pagina tal como se ve (sin la sintaxis de Markdown), para buscar en todas a la vez.
    Se crea la primera vez que se busca."""

    def __init__(self, pages):
        self.pages = []   # (titulo, fichero.md, texto, texto sin tildes)
        for title, page in pages:
            try:
                document = QTextDocument()
                document.setHtml(pageHtml(DOCS_FOLDER / page, pageMarkdown(page)))
                text = document.toPlainText()
            except OSError:
                continue
            self.pages.append((title, page, text, folded(text)))

    def search(self, query):
        """[(titulo, fichero.md, coincidencias, fragmento)], primero las paginas cuyo titulo coincide y luego
        las que mas coincidencias tienen."""
        needle = folded(query)
        results = []
        for title, page, text, plain in self.pages:
            count = plain.count(needle)
            inTitle = needle in folded(title)
            if not count and not inTitle:
                continue
            first = plain.find(needle)
            snippet = ""
            if first >= 0:
                start = max(0, first - 30)
                snippet = ("…" if start else "") + " ".join(text[start:first + len(needle) + 50].split()) + "…"
            results.append((not inTitle, -count, title, page, count, snippet))
        return [(title, page, count, snippet) for _, _, title, page, count, snippet in sorted(results)]


class DocsBrowser(QTextBrowser):
    """Pagina con las imagenes ajustadas al ancho (Qt las muestra a su tamano real)."""

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitImages()

    def fitImages(self):
        maxWidth = max(100, self.viewport().width() - IMAGE_MARGIN)
        images = []   # (posicion, longitud, formato): se cambian despues de recorrer el documento
        block = self.document().begin()
        while block.isValid():
            iterator = block.begin()
            while not iterator.atEnd():
                fragment = iterator.fragment()
                if fragment.isValid() and fragment.charFormat().isImageFormat():
                    images.append((fragment.position(), fragment.length(), fragment.charFormat().toImageFormat()))
                iterator += 1
            block = block.next()
        for position, length, image in images:
            if not image.name():
                continue
            size = self.imageSize(image.name())
            if not size.isValid() or size.width() <= 0:
                continue
            width = min(size.width(), maxWidth)
            if abs(image.width() - width) > 0.5:
                image.setWidth(width)
                image.setHeight(size.height() * width / size.width())
                cursor = QTextCursor(self.document())
                cursor.setPosition(position)
                cursor.setPosition(position + length, QTextCursor.MoveMode.KeepAnchor)
                cursor.setCharFormat(image)

    @staticmethod
    def imageSize(name):
        """Tamano real de una imagen (las rutas ya son absolutas, ver pageHtml)."""
        path = QUrl(name).toLocalFile()
        if path not in _imageSizes:
            _imageSizes[path] = QImageReader(path).size()
        return _imageSizes[path]


class DocsWindow(QWidget):
    """Ventana aparte (no modal) con la documentacion: se puede tener abierta mientras se usa el launcher.
    Recuerda su tamano y posicion en los ajustes del launcher ("docs_geometry")."""

    def __init__(self, app):
        super().__init__(None, Qt.WindowType.Window)
        self.app = app
        self.t = TEXTS.get(app.current_lang, TEXTS["English"])
        self.setWindowTitle(f"{self.t['title']} - ZX Infini7y")
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        leftLayout = QVBoxLayout(left)
        leftLayout.setContentsMargins(0, 0, 0, 0)
        leftLayout.setSpacing(6)
        self.searchEntry = QLineEdit()
        self.searchEntry.setPlaceholderText(self.t["search"])
        self.searchEntry.setClearButtonEnabled(True)
        self.searchEntry.textChanged.connect(lambda _text: self.searchTimer.start())
        self.searchEntry.returnPressed.connect(self.nextMatch)   # ENTER: siguiente coincidencia en la pagina
        self.searchTimer = QTimer(self)
        self.searchTimer.setSingleShot(True)
        self.searchTimer.setInterval(250)
        self.searchTimer.timeout.connect(self.search)
        leftLayout.addWidget(self.searchEntry)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setMinimumWidth(180)
        self.tree.itemClicked.connect(self.openItem)
        leftLayout.addWidget(self.tree, 1)
        self.results = QListWidget()   # resultados de la busqueda (sustituye al indice mientras se busca)
        self.results.setWordWrap(True)
        self.results.setSpacing(4)
        self.results.setAlternatingRowColors(True)
        self.results.itemClicked.connect(self.openResult)
        self.results.hide()
        leftLayout.addWidget(self.results, 1)
        self.searchIndex = None
        self.matchIndex = -1
        QShortcut(QKeySequence.StandardKey.Find, self, activated=self.focusSearch)
        QShortcut(QKeySequence.StandardKey.FindNext, self, activated=self.nextMatch)
        self.browser = DocsBrowser()
        self.browser.setOpenLinks(False)
        # el texto se ajusta al ancho y las imagenes y tablas tambien: sin barra horizontal
        self.browser.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.browser.anchorClicked.connect(self.openLink)
        self.browser.document().setDefaultStyleSheet(styleSheet())
        self.browser.document().setDocumentMargin(16)
        splitter.addWidget(left)
        splitter.addWidget(self.browser)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([230, 870])
        layout.addWidget(splitter)
        geometry = app.app_settings.get("docs_geometry")
        if not (geometry and self.restoreGeometry(QByteArray.fromBase64(geometry.encode("ascii")))):
            self.resize(1100, 800)

        self.current = None   # ruta del .md abierto
        self.items = {}       # fichero.md -> elemento del indice
        for section, pages in readIndex():
            header = QTreeWidgetItem(self.tree, [section])
            header.setFlags(header.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            for title, page in pages:
                item = QTreeWidgetItem(header, [title])
                item.setData(0, Qt.ItemDataRole.UserRole, page)
                self.items[page] = item
        self.tree.expandAll()
        if self.items:
            self.openPage(DOCS_FOLDER / next(iter(self.items)))
        else:
            self.browser.setPlainText(self.t["missing"].format(path=INDEX_FILE))

    def closeEvent(self, event):
        self.app.app_settings["docs_geometry"] = bytes(self.saveGeometry().toBase64()).decode("ascii")
        self.app.save_settings()
        super().closeEvent(event)
    def openItem(self, item):
        page = item.data(0, Qt.ItemDataRole.UserRole)
        if page:
            self.openPage(DOCS_FOLDER / page)

    def openPage(self, path, anchor=None):
        path = Path(path).resolve()
        try:
            relative = path.relative_to(DOCS_FOLDER.resolve()).as_posix()
            text = pageMarkdown(relative)
        except (OSError, ValueError) as e:
            self.browser.setPlainText(str(e))
            return
        self.current = path
        self.browser.setHtml(pageHtml(path, text))
        self.browser.fitImages()
        if anchor:
            self.browser.scrollToAnchor(anchor)
        self.matchIndex = -1
        self.highlightMatches()
        item = self.items.get(relative)
        if item:
            self.tree.setCurrentItem(item)

    def openLink(self, url):
        if url.scheme() in ("http", "https", "mailto"):
            webbrowser.open(url.toString())
            return
        if not url.path() and url.hasFragment():
            self.browser.scrollToAnchor(url.fragment())
            return
        target = QUrl.fromLocalFile(str(self.current)).resolved(url) if self.current else url
        if target.path().endswith(".md"):
            self.openPage(target.toLocalFile(), url.fragment() or None)
        else:
            webbrowser.open(target.toString())   # otro fichero (una imagen...): con el programa del sistema

    # ------------------------------------------------------------------ busqueda
    def focusSearch(self):
        self.searchEntry.setFocus()
        self.searchEntry.selectAll()

    def query(self):
        text = self.searchEntry.text().strip()
        return text if len(text) >= 2 else ""

    def search(self):
        """Resultados en todas las paginas (en el lugar del indice); sin texto, vuelve el indice."""
        query = self.query()
        self.results.clear()
        if not query:
            self.results.hide()
            self.tree.show()
            self.highlightMatches()
            return
        if self.searchIndex is None:
            self.searchIndex = SearchIndex([(title, page) for _, pages in readIndex() for title, page in pages])
        found = self.searchIndex.search(query)
        for title, page, count, snippet in found:
            matches = self.t["result"] if count == 1 else self.t["results"].format(count=count)
            item = QListWidgetItem(f"{title}  ·  {matches}\n{snippet}".rstrip())
            item.setToolTip(snippet)
            item.setData(Qt.ItemDataRole.UserRole, page)
            self.results.addItem(item)
        if not found:
            item = QListWidgetItem(self.t["none"])
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.results.addItem(item)
        self.tree.hide()
        self.results.show()
        self.highlightMatches()

    def openResult(self, item):
        page = item.data(Qt.ItemDataRole.UserRole)
        if page:
            self.openPage(DOCS_FOLDER / page)
            self.nextMatch()

    def matches(self):
        """Posiciones de lo buscado en la pagina abierta (sin distinguir mayusculas ni tildes)."""
        query = self.query()
        if not query:
            return []
        needle = folded(query)
        plain = folded(self.browser.document().toPlainText())
        positions, start = [], plain.find(needle)
        while start >= 0:
            positions.append(start)
            start = plain.find(needle, start + len(needle))
        return positions

    def highlightMatches(self):
        selections = []
        length = len(self.query())
        for position in self.matches():
            selection = QTextEdit.ExtraSelection()
            selection.format.setBackground(QColor(QtUi.colors()["warn"]))
            selection.format.setForeground(QColor("#000000"))
            selection.cursor = QTextCursor(self.browser.document())
            selection.cursor.setPosition(position)
            selection.cursor.setPosition(position + length, QTextCursor.MoveMode.KeepAnchor)
            selections.append(selection)
        self.browser.setExtraSelections(selections)

    def nextMatch(self):
        """Lleva a la siguiente coincidencia de la pagina abierta (vuelve a la primera al llegar al final)."""
        positions = self.matches()
        if not positions:
            return
        self.matchIndex = (self.matchIndex + 1) % len(positions)
        cursor = QTextCursor(self.browser.document())
        cursor.setPosition(positions[self.matchIndex] + len(self.query()))
        self.browser.setTextCursor(cursor)
        self.browser.ensureCursorVisible()
