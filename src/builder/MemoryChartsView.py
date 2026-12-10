import json
import os

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from builder.QtUi import EditorPage, label
from configuration.project import getProjectPlatformName
from translations import TRANSLATIONS

# Graficas de ocupacion de los bancos de memoria (las genera ChartGenerator al compilar en output/)
# El tercer campo indica si el banco es memoria contendida en el 128K (bancos impares: 1, 3, 5 y 7):
# la ULA retrasa a la CPU al acceder a ellos mientras dibuja la pantalla.
MEMORY_CHARTS = [
    ("memory-bank-0-128K.png", "bank_0", False),
    ("memory-bank-1.png", "bank_1", True),
    ("memory-bank-3.png", "bank_3", True),
    ("memory-bank-4.png", "bank_4", False),
    ("memory-bank-6.png", "bank_6", False),
    ("memory-bank-7.png", "bank_7", True),
]

MIN_COLUMN_WIDTH = 420   # ancho minimo de cada grafica: decide cuantas columnas caben
MAX_COLUMNS = 3
GAP = 12
CARD_PADDING = 8         # margen interior de cada tarjeta
RESIZE_DELAY = 60        # ms de espera tras redimensionar antes de recolocar (para que vaya fluido)

TEXTS = {
    "Spanish": {
        "title": "Memoria",
        "help": "Ocupación de los bancos de memoria del último juego compilado. Pulsa una gráfica para verla a tamaño completo.",
        "missing": "No hay gráficas de memoria: compila el juego para generarlas.",
        "close": "CERRAR",
        "contended": "CONTENDIDA",
        "next_help": "Bancos de 16K del último .nex compilado. Pulsa una gráfica para verla a tamaño completo.",
        "next_summary": "{banks} bancos en el .nex · {ram} · pantalla de carga: {loading} · "
                        "bancos {layer2}: Layer 2 (sin datos)",
        "ram_768": "cabe en un Next de 768K", "ram_big": "necesita la RAM ampliada (2MB)",
        "yes": "sí", "no": "no",
        "bank": "Banco {bank}",
        "kinds": {"code_system": "código y sistema", "code": "código", "game": "FX y datos del juego",
                  "maps": "mapas", "texts": "textos", "music": "música", "tiles_t0": "tiles",
                  "tiles_t1": "tiles oscuros", "sprites_s0": "sprites", "sprites_s1": "sprites alternativos",
                  "screens": "pantallas", "data": "datos"},
    },
    "English": {
        "title": "Memory",
        "help": "Memory bank usage of the last built game. Click a chart to see it full size.",
        "missing": "There are no memory charts: build the game to generate them.",
        "close": "CLOSE",
        "contended": "CONTENDED",
        "next_help": "16K banks of the last built .nex. Click a chart to see it full size.",
        "next_summary": "{banks} banks in the .nex · {ram} · loading screen: {loading} · "
                        "banks {layer2}: Layer 2 (no data)",
        "ram_768": "fits in a 768K Next", "ram_big": "needs the expanded RAM (2MB)",
        "yes": "yes", "no": "no",
        "bank": "Bank {bank}",
        "kinds": {"code_system": "code and system", "code": "code", "game": "FX and game data",
                  "maps": "maps", "texts": "texts", "music": "music", "tiles_t0": "tiles",
                  "tiles_t1": "dark tiles", "sprites_s0": "sprites", "sprites_s1": "alternative sprites",
                  "screens": "screens", "data": "data"},
    },
}


class ChartThumbnail(QLabel):
    """Miniatura de una grafica: guarda la imagen original y la reescala solo cuando cambia el ancho."""

    def __init__(self, pixmap, onClick):
        super().__init__()
        self.original = pixmap
        self.onClick = onClick
        self.currentWidth = 0
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def setTargetWidth(self, width):
        if width == self.currentWidth:
            return
        self.currentWidth = width
        # Escalado en pixeles fisicos para que se vea nitido en pantallas HiDPI
        ratio = self.devicePixelRatioF()
        scaled = self.original.scaledToWidth(max(1, int(width * ratio)), Qt.TransformationMode.SmoothTransformation)
        scaled.setDevicePixelRatio(ratio)
        self.setPixmap(scaled)
        self.setFixedSize(width, round(scaled.height() / ratio))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.onClick()
        super().mousePressEvent(event)


class MemoryChartsView(EditorPage):
    def __init__(self, app, folder="output"):
        lang = "Spanish" if app.current_lang == "Spanish" else "English"
        super().__init__(app, TEXTS[lang]["title"])
        self.texts = TEXTS[lang]
        translations = TRANSLATIONS.get(lang, {})
        self.cards = []     # (tarjeta, miniatura)
        self.columns = 0
        self.width_ = 0

        charts = MEMORY_CHARTS
        nextMemory = os.path.join(folder, "next", "next_memory.json")
        if getProjectPlatformName() == "next":
            charts = []
            self.body.addWidget(label(self.texts["next_help"], "muted", wrap=True))
            if os.path.isfile(nextMemory):
                charts = self.nextCharts(nextMemory)
        else:
            self.body.addWidget(label(self.texts["help"], "muted", wrap=True))
        self.addFooterButton(self.texts["close"], "danger", app.show_log)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body.addWidget(self.scroll, 1)
        container = QWidget()
        self.grid = QGridLayout(container)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(GAP)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.scroll.setWidget(container)

        # Las imagenes se cargan una sola vez; al redimensionar solo se reescalan
        for fileName, key, contended in charts:
            path = os.path.join(folder, fileName)
            if not os.path.isfile(path):
                continue
            pixmap = QPixmap(path)
            if pixmap.isNull():
                continue
            title = translations.get(key, key)
            card = QFrame()
            card.setObjectName("card")
            cardLayout = QVBoxLayout(card)
            cardLayout.setContentsMargins(CARD_PADDING, 6, CARD_PADDING, CARD_PADDING)
            cardLayout.setSpacing(4)
            titleRow = QHBoxLayout()
            titleRow.setSpacing(10)
            titleRow.addWidget(label(title, "heading"))
            if contended:
                titleRow.addWidget(label("⚠ " + self.texts["contended"], "warn"))
            titleRow.addStretch(1)
            cardLayout.addLayout(titleRow)
            thumbnail = ChartThumbnail(pixmap, lambda p=path, t=title: app.show_image(p, t))
            cardLayout.addWidget(thumbnail)
            self.cards.append((card, thumbnail))

        if not self.cards:
            missing = label(self.texts["missing"], "muted")
            missing.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.grid.addWidget(missing, 0, 0)
            return

        self.resizeTimer = QTimer(self)
        self.resizeTimer.setSingleShot(True)
        self.resizeTimer.setInterval(RESIZE_DELAY)
        self.resizeTimer.timeout.connect(self.layoutCharts)
        self.scroll.viewport().installEventFilter(self)

    def nextCharts(self, memoryFile):
        """Graficas de los bancos del .nex (NextMemoryCharts) con su titulo, y el resumen encima."""
        from builder.NextMemoryCharts import CHART_PREFIX
        try:
            with open(memoryFile, "r", encoding="utf-8") as f:
                memory = json.load(f)
        except (OSError, ValueError):
            return []
        summary = memory.get("resumen", {})
        layer2 = summary.get("layer2", [])
        self.body.addWidget(label(self.texts["next_summary"].format(
            banks=summary.get("bancos", 0),
            ram=self.texts["ram_big" if summary.get("ram_ampliada") else "ram_768"],
            loading=self.texts["yes" if summary.get("pantalla_carga") else "no"],
            layer2=f"{layer2[0]}-{layer2[-1]}" if layer2 else "-"), "heading", wrap=True))
        kinds = self.texts["kinds"]
        charts = []
        for bank, entry in sorted(memory.get("bancos", {}).items(), key=lambda item: int(item[0])):
            title = self.texts["bank"].format(bank=bank) + " (" + kinds.get(entry.get("tipo"), "") + ")"
            charts.append((f"{CHART_PREFIX}{bank}.png", title, False))
        return charts

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Resize and obj is self.scroll.viewport():
            # La primera vez se coloca al momento; despues se espera a que pare el redimensionado
            if self.columns == 0:
                self.layoutCharts()
            else:
                self.resizeTimer.start()
        return super().eventFilter(obj, event)

    def layoutCharts(self):
        """Reparte las graficas en tantas columnas como quepan y las escala al ancho de columna."""
        # Se reserva siempre el hueco de la barra de scroll para que al aparecer no cambie el reparto
        scrollBar = self.scroll.verticalScrollBar()
        width = self.scroll.viewport().width() - (0 if scrollBar.isVisible() else scrollBar.sizeHint().width())
        if width < 50 or width == self.width_:
            return
        self.width_ = width
        columns = max(1, min(len(self.cards), MAX_COLUMNS, (width + GAP) // (MIN_COLUMN_WIDTH + GAP)))
        columnWidth = (width - GAP * (columns - 1)) // columns
        imageWidth = max(50, columnWidth - 2 * CARD_PADDING)

        if columns != self.columns:
            for card, _thumbnail in self.cards:
                self.grid.removeWidget(card)
            for index, (card, _thumbnail) in enumerate(self.cards):
                self.grid.addWidget(card, index // columns, index % columns, Qt.AlignmentFlag.AlignTop)
            self.columns = columns
        for _card, thumbnail in self.cards:
            thumbnail.setTargetWidth(imageWidth)
