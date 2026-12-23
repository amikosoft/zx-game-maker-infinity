import os

from PySide6.QtCore import QLineF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QLineEdit, QScrollArea,
                               QSizePolicy, QWidget)

from builder import QtUi
from builder.QtUi import EditorPage, label, setFlag
from builder.ZXCharPicker import ZXCharButton, paintChar
from builder.ZXColorPicker import ZX_RGB, ZXColorButton
from builder.HudLayout import (HUD_ELEMENTS, HUD_LAYOUT_FILE, TITLE_ELEMENTS, TITLE_LAYOUT_FILE,
                               REDEFINE_ELEMENTS, REDEFINE_LAYOUT_FILE, GAMEMAP_ELEMENTS, GAMEMAP_LAYOUT_FILE,
                               gameMapSize,
                               SCREEN_COLUMNS, SCREEN_ROWS, DEFAULT_MODE_CHARS, clampPosition, defaultLayout,
                               loadLayout, saveLayout, loadModeChars, saveModeChars, validModeChar,
                               usedElements)

from builder.HudLayout import SCREENS_FOLDER
from builder.FontEditor import CHAR_COUNT, FIRST_CHAR, FONT_SIZE, fontPath
from builder.GameAttributes import getGameAttribute, getProjectPlatform, readGameAttributesData, writeGameAttributesData
from builder.helper import MAPS_FILE
MIN_CELL = 8      # tamano minimo de un caracter en pantalla (escala x1)

# Colores ZX Spectrum (normal, brillo)
ZX_COLORS = [
    [(0, 0, 0), (0, 0, 215), (215, 0, 0), (215, 0, 215), (0, 215, 0), (0, 215, 215), (215, 215, 0), (215, 215, 215)],
    [(0, 0, 0), (0, 0, 255), (255, 0, 0), (255, 0, 255), (0, 255, 0), (0, 255, 255), (255, 255, 0), (255, 255, 255)],
]

# Color de cada elemento en el editor
ELEMENT_COLORS = ["#ff5555", "#ffaa00", "#ffdd55", "#55ff55", "#55ffff", "#5599ff", "#aa77ff",
                  "#ff77cc", "#ffffff", "#00ddaa", "#dd8855", "#ff00ff", "#88ff00", "#ffbb88"]

# Que se edita en cada tipo de editor: elementos, fichero donde se guardan y pantallas .scr de fondo
KINDS = {
    "hud":   {"elements": HUD_ELEMENTS,   "file": HUD_LAYOUT_FILE,   "prefix": "hud",
              "preferred": {"es": "hud_es.scr", "en": "hud.scr"}},
    "title": {"elements": TITLE_ELEMENTS, "file": TITLE_LAYOUT_FILE, "prefix": "title",
              "preferred": {"es": "title_es.scr", "en": "title.scr"}},
    "redefine": {"elements": REDEFINE_ELEMENTS, "file": REDEFINE_LAYOUT_FILE, "prefix": "redefine",
                 "preferred": {"es": "redefine_es.scr", "en": "redefine.scr"}},
    "gamemap": {"elements": GAMEMAP_ELEMENTS, "file": GAMEMAP_LAYOUT_FILE, "prefix": "gamemap",
                "preferred": {"es": "gamemap_es.scr", "en": "gamemap.scr"},
                # sin gamemap.scr el juego pinta el mapa sobre la pantalla de juego: se ve sobre el HUD
                "fallback": "hud", "fallbackPreferred": {"es": "hud_es.scr", "en": "hud.scr"}},
}

# atributos del juego que guarda el editor del mapa (en vez de una seccion propia)
# atributos (tinta, papel, brillo) de las pantallas en el mapa del juego: visitadas, no visitadas y completadas
GAMEMAP_COLOR_DEFAULTS = {"gameMapColorVisited": 15, "gameMapColorNotVisited": 23, "gameMapColorCompleted": 39}
GAMEMAP_ATTRIBUTES = ("gameMapXAdjustment", "gameMapYAdjustment", "gameMapSeparatedRooms")

KIND_TEXTS = {
    "Spanish": {
        "hud": {
            "title": "Editor del HUD",
            "help": "Arrastra los elementos sobre la pantalla del HUD. Las posiciones se ajustan a la rejilla de caracteres.",
            "saved": "Posiciones del HUD guardadas en gameAttributes.json. Recompila el juego para aplicarlas.\n",
            "no_screen": "No se encuentra ninguna pantalla hud*.scr o .png en assets/screens",
        },
        "title": {
            "title": "Editor de la pantalla de inicio",
            "help": "Arrastra el indicador de modo (A = arcade, E = exploracion), el record y el personaje (1/2, secondCharacter = menu) sobre la pantalla del menu.",
            "saved": "Posiciones de la pantalla de inicio guardadas en gameAttributes.json. Recompila el juego para aplicarlas.\n",
            "no_screen": "No se encuentra ninguna pantalla title*.scr o .png en assets/screens",
        },
        "redefine": {
            "title": "Editor de la pantalla de redefinir teclas",
            "help": "Arrastra la marca de cada tecla (se imprime al pulsarla) y el texto de continuar sobre la pantalla redefine.scr.",
            "saved": "Posiciones de la pantalla de redefinir teclas guardadas en gameAttributes.json. Recompila el juego para aplicarlas.\n",
            "no_screen": "No se encuentra ninguna pantalla redefine*.scr o .png en assets/screens (sin ella las posiciones no se usan)",
        },
        "gamemap": {
            "title": "Editor de pantalla de mapa",
            "help": "Arrastra el mapa de habitaciones sobre la pantalla gamemap.scr (se muestra al pausar). Su tamaño sale del mapa de Tiled: una casilla por habitación, y con espaciado doble una casilla libre entre habitaciones.",
            "saved": "Posición del mapa del juego guardada en los atributos (gameMapXAdjustment, gameMapYAdjustment). Recompila el juego para aplicarla.\n",
            "no_screen": "No se encuentra ninguna pantalla gamemap*.scr o .png en assets/screens (sin ella el mapa se dibuja sobre el juego)",
            "fallback": "No hay gamemap.scr: el juego dibuja el mapa sobre la pantalla de juego, así que se muestra sobre el HUD.",
        },
    },
    "English": {
        "hud": {
            "title": "HUD Editor",
            "help": "Drag the elements over the HUD screen. Positions snap to the character grid.",
            "saved": "HUD positions saved in gameAttributes.json. Rebuild the game to apply them.\n",
            "no_screen": "No hud*.scr or .png screen found in assets/screens",
        },
        "title": {
            "title": "Title Screen Editor",
            "help": "Drag the mode indicator (A = arcade, E = exploration), the hi-score and the character (1/2, secondCharacter = menu) over the menu screen. The characters shown for character 1 and 2 are set in the mode characters.",
            "saved": "Title screen positions saved in gameAttributes.json. Rebuild the game to apply them.\n",
            "no_screen": "No title*.scr or .png screen found in assets/screens",
        },
        "redefine": {
            "title": "Redefine Keys Screen Editor",
            "help": "Drag each key mark (printed when the key is pressed) and the continue text over the redefine.scr screen.",
            "saved": "Redefine keys screen positions saved in gameAttributes.json. Rebuild the game to apply them.\n",
            "no_screen": "No redefine*.scr or .png screen found in assets/screens (without it these positions are not used)",
        },
        "gamemap": {
            "title": "Map Screen Editor",
            "help": "Drag the rooms map over the gamemap.scr screen (shown when pausing). Its size comes from the Tiled map: one cell per room, and with double spacing a free cell between rooms.",
            "saved": "Game map position saved in the attributes (gameMapXAdjustment, gameMapYAdjustment). Rebuild the game to apply it.\n",
            "no_screen": "No gamemap*.scr or .png screen found in assets/screens (without it the map is drawn over the game)",
            "fallback": "No gamemap.scr: the game draws the map over the game screen, so it is shown over the HUD.",
        },
    },
}

TEXTS = {
    "Spanish": {
        "screen": "Pantalla:",
        "grid": "Rejilla",
        "only_used": "Solo los que usa el juego",
        "all_elements": "Todos",
        "only_used_tip": "Oculta los elementos que el juego no imprime con la configuración de la última compilación.",
        "only_used_unknown": "Compila el juego para saber qué elementos usa.",
        "save": "GUARDAR",
        "save_build": "GUARDAR Y COMPILAR",
        "defaults": "VALORES POR DEFECTO",
        "close": "CERRAR",
        "mode_chars": "Caracteres del indicador",
        "arcade": "Arcade",
        "exploration": "Exploracion",
        "character1": "Personaje 1",
        "character2": "Personaje 2",
        "separated": "Espaciado doble (gameMapSeparatedRooms)",
        "current_char": "Carácter de la habitación actual",
        "colors_title": "Colores de las pantallas",
        "color_visited": "Visitadas",
        "color_not_visited": "No visitadas",
        "color_completed": "Completadas",
        "current_show_char": "Mostrar el carácter de la actual",
        "map_size": "{columns}×{rows} habitaciones",
        "overflow": "Aviso: el mapa se sale de la pantalla por {where}.",
        "where_width": "el ancho",
        "where_height": "el alto",
        "where_both": "el ancho y el alto",
    },
    "English": {
        "screen": "Screen:",
        "grid": "Grid",
        "only_used": "Only those the game uses",
        "all_elements": "All",
        "only_used_tip": "Hides the elements the game does not print with the configuration of the last build.",
        "only_used_unknown": "Build the game to know which elements it uses.",
        "save": "SAVE",
        "save_build": "SAVE AND BUILD",
        "defaults": "RESTORE DEFAULTS",
        "close": "CLOSE",
        "mode_chars": "Indicator characters",
        "arcade": "Arcade",
        "exploration": "Exploration",
        "character1": "Character 1",
        "character2": "Character 2",
        "separated": "Double spacing (gameMapSeparatedRooms)",
        "current_char": "Current room character",
        "colors_title": "Screen colours",
        "color_visited": "Visited",
        "color_not_visited": "Not visited",
        "color_completed": "Completed",
        "current_show_char": "Show the current room character",
        "map_size": "{columns}×{rows} rooms",
        "overflow": "Warning: the map goes off the screen by {where}.",
        "where_width": "width",
        "where_height": "height",
        "where_both": "width and height",
    },
}


def renderScreen(path):
    """Fondo del editor: un .scr o un .png (el de Next), a 256x192."""
    if str(path).lower().endswith(".png"):
        image = QImage(str(path))
        if image.isNull():
            image = QImage(256, 192, QImage.Format.Format_RGB888)
            image.fill(Qt.GlobalColor.black)
            return image
        image = image.convertToFormat(QImage.Format.Format_RGB888)
        if image.size() != QSize(256, 192):
            image = image.scaled(256, 192, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation)
        return image
    return renderScr(path)


def renderScr(path):
    """Convierte un fichero .scr (6912 bytes) en una QImage de 256x192 (negra si no se puede leer)."""
    image = QImage(256, 192, QImage.Format.Format_RGB888)
    image.fill(Qt.GlobalColor.black)
    try:
        with open(path, "rb") as f:
            data = f.read(6912)
    except OSError:
        return image
    if len(data) < 6912:
        return image
    rgb = bytearray(256 * 192 * 3)
    for y in range(192):
        # direccion de la linea en la memoria de video del Spectrum
        row = ((y & 0xC0) << 5) | ((y & 0x07) << 8) | ((y & 0x38) << 2)
        for col in range(32):
            byte = data[row + col]
            attr = data[6144 + (y >> 3) * 32 + col]
            bright = (attr >> 6) & 1
            ink = bytes(ZX_COLORS[bright][attr & 7])
            paper = bytes(ZX_COLORS[bright][(attr >> 3) & 7])
            pos = (y * 256 + col * 8) * 3
            for bit in range(8):
                rgb[pos + bit * 3:pos + bit * 3 + 3] = ink if byte & (0x80 >> bit) else paper
    return QImage(bytes(rgb), 256, 192, 256 * 3, QImage.Format.Format_RGB888).copy()   # copia: los bytes son temporales


def projectFontData():
    """Bytes del .fnt del proyecto (atributo fontCustom), o None con la fuente de la ROM o si no se puede leer."""
    name = str(getGameAttribute("fontCustom", "default", MAPS_FILE) or "default")
    if name == "default":
        return None
    try:
        with open(fontPath(name), "rb") as f:
            data = f.read()
    except OSError:
        return None
    return data if len(data) >= FONT_SIZE else None


def barChar(attribute):
    """Caracter de una barra del HUD (hudEnergyBarChar, hudAmmoBarChar). En Next el espacio se pinta como bloque lleno."""
    try:
        code = int(getGameAttribute(attribute, 32, MAPS_FILE))
    except (TypeError, ValueError):
        code = 32
    if code == 32 and getProjectPlatform() == "next":
        code = 143
    return code if 32 <= code <= 143 else 32


def sampleText(key, width):
    if key in ("energyBar", "enemyEnergyBar"):
        return "█" * width
    if key in ("hiScore", "score"):
        return "00000"
    if key == "message":
        return "MESSAGE"
    if key == "screenTitle":
        return "SCREEN TITLE".ljust(width, ".")
    if key == "mode":
        return "A"
    if key in ("left", "right", "up", "down", "fire", "pause", "quit"):
        return "X"
    if key == "continue":
        return "Press ENTER..."
    if key == "weapon":
        return "W"
    return "123"[:width]


def colorIcon(color, size=12):
    """Cuadradito del color del elemento (para identificarlo en la lista con cualquier tema)."""
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(color))
    return QIcon(pixmap)


class ScreenCanvas(QWidget):
    """Lienzo con la pantalla .scr escalada (pixeles nitidos), la rejilla y los elementos arrastrables.
    Las posiciones se guardan en el diccionario layout del editor (en caracteres)."""

    moved = Signal(str, int, int)     # clave, x, y (celdas, sin limitar: el editor las ajusta)

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.image = None
        self.showGrid = True
        self.order = [key for key, *_ in editor.elements]   # orden de dibujo (el ultimo, encima)
        self.drag = None
        # textos de muestra con la fuente del proyecto (None = la de la ROM: se usa la letra de Qt)
        self.fontData = projectFontData()
        self.textCache = {}
        self.energyBarChar = barChar("hudEnergyBarChar")
        # ammoDistance: el hueco de la municion es una barra de 3 posiciones
        self.ammoBar = bool(getGameAttribute("ammoDistance", False, MAPS_FILE) and not getGameAttribute("ammoMagazine", False, MAPS_FILE))
        self.ammoBarChar = barChar("hudAmmoBarChar")
        self.ammoBarColor = int(getGameAttribute("hudAmmoBarColor", 6, MAPS_FILE) or 0) & 7
        self.ammoBarEmptyColor = int(getGameAttribute("hudAmmoBarEmptyColor", 0, MAPS_FILE) or 0) & 7
        self.energyBarColors = [int(getGameAttribute(name, default, MAPS_FILE) or 0) & 7
                                for name, default in (("hudEnergyBarFullColor", 4), ("hudEnergyBarEmptyColor", 2))]
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(SCREEN_COLUMNS * MIN_CELL + 2, SCREEN_ROWS * MIN_CELL + 2)

    def sizeHint(self):
        return QSize(SCREEN_COLUMNS * 2 * MIN_CELL + 2, SCREEN_ROWS * 2 * MIN_CELL + 2)

    # ------------------------------------------------------------------ geometria
    def cell(self):
        """Mayor tamano de caracter que cabe manteniendo la proporcion 256x192."""
        cell = max(MIN_CELL, min((self.width() - 2) / SCREEN_COLUMNS, (self.height() - 2) / SCREEN_ROWS))
        # escala entera de pixeles (todos iguales) si apenas se pierde espacio
        whole = int(cell // 8) * 8
        return whole if whole >= 0.85 * cell else cell

    def origin(self):
        """Esquina superior izquierda de la pantalla (centrada en el espacio libre)."""
        cell = self.cell()
        return (max(0, int((self.width() - SCREEN_COLUMNS * cell) / 2)),
                max(0, int((self.height() - SCREEN_ROWS * cell) / 2)))

    def toCell(self, pos):
        cell = self.cell()
        ox, oy = self.origin()
        return int((pos.x() - ox) // cell), int((pos.y() - oy) // cell)

    def keyAt(self, pos):
        cx, cy = self.toCell(pos)
        for key in reversed(self.order):
            if not self.editor.isShown(key):
                continue
            x, y = self.editor.layout[key]["x"], self.editor.layout[key]["y"]
            if x <= cx < x + self.editor.widths[key] and y <= cy < y + self.editor.heights[key]:
                return key
        return None

    # ------------------------------------------------------------------ dibujo
    def textImage(self, text, color):
        """Texto pintado con la fuente del proyecto: 8x8 pixeles por caracter, fondo transparente."""
        cacheKey = (text, color)
        image = self.textCache.get(cacheKey)
        if image is None:
            image = QImage(max(1, len(text)) * 8, 8, QImage.Format.Format_ARGB32)
            image.fill(Qt.GlobalColor.transparent)
            rgb = QColor(color).rgba()
            for i, ch in enumerate(text):
                code = ord(ch) - FIRST_CHAR
                if not 0 <= code < CHAR_COUNT:
                    continue
                for row in range(8):
                    byte = self.fontData[code * 8 + row]
                    for bit in range(8):
                        if byte & (0x80 >> bit):
                            image.setPixel(i * 8 + bit, row, rgb)
            self.textCache[cacheKey] = image
        return image

    def paintEvent(self, _event):
        cell = self.cell()
        ox, oy = self.origin()
        width, height = SCREEN_COLUMNS * cell, SCREEN_ROWS * cell
        painter = QPainter(self)
        painter.translate(ox, oy)
        screen = QRectF(0, 0, width, height)

        # pantalla: sin suavizado para que los pixeles del Spectrum se vean nitidos
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        if self.image is not None:
            painter.drawImage(screen, self.image)
        else:
            painter.fillRect(screen, Qt.GlobalColor.black)

        if self.showGrid:
            painter.setPen(QPen(QColor(128, 128, 128, 90), 1))
            for c in range(1, SCREEN_COLUMNS):
                painter.drawLine(QLineF(c * cell, 0, c * cell, height))
            for r in range(1, SCREEN_ROWS):
                painter.drawLine(QLineF(0, r * cell, width, r * cell))

        font = QFont("Courier")
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setBold(True)
        font.setPixelSize(max(6, int(cell * 0.8)))
        painter.setFont(font)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for key in self.order:
            if not self.editor.isShown(key):
                continue
            color = QColor(self.editor.colors[key])
            x, y = self.editor.layout[key]["x"], self.editor.layout[key]["y"]
            rect = QRectF(x * cell, y * cell, self.editor.widths[key] * cell, self.editor.heights[key] * cell)
            fill = QColor(color)
            fill.setAlpha(64)
            painter.fillRect(rect, fill)
            painter.setPen(QPen(color, 2))
            painter.drawRect(rect.adjusted(1, 1, -1, -1))
            if key == "map" and self.editor.kind == "gamemap":
                self.paintRooms(painter, x, y, cell)
            elif key in ("energyBar", "enemyEnergyBar"):
                width = self.editor.widths[key]
                full, empty = self.energyBarColors
                self.paintBar(painter, x, y, cell, self.energyBarChar, [full] * (width * 7 // 10) + [empty] * (width - width * 7 // 10))
            elif key == "ammo" and self.ammoBar:
                # nivel de ejemplo: la mitad de las posiciones (las que faltan, con el color de vacio)
                width = self.editor.widths[key]
                self.paintBar(painter, x, y, cell, self.ammoBarChar, [self.ammoBarColor] * ((width + 1) // 2) + [self.ammoBarEmptyColor] * (width // 2))
            elif self.fontData:
                # como en el Spectrum: un caracter por celda, sin pasar del ancho del elemento
                text = self.editor.sample(key)[:self.editor.widths[key]]
                painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
                painter.drawImage(QRectF(x * cell, y * cell, len(text) * cell, cell),
                                  self.textImage(text, self.editor.colors[key]))
            else:
                painter.drawText(rect.adjusted(2, 0, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                                 self.editor.sample(key))

        # marco del lienzo con el color de borde del tema
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setPen(QPen(QColor(QtUi.colors()["border"]), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(screen.adjusted(-1, -1, 0, 0))
        painter.end()

    def paintBar(self, painter, x, y, cell, code, colors):
        """Barra de ejemplo como en el juego: una posicion por color (0-7) con el caracter elegido.
        Con el espacio se colorea el papel; con otro caracter, la tinta."""
        painter.save()   # paintChar cambia la letra del painter (fuente de la ROM)
        for i, ink in enumerate(colors):
            color = QColor(ZX_RGB[0][ink])
            rect = QRectF(x * cell, y * cell, cell, cell).translated(i * cell, 0).toRect()
            if code == 32:
                painter.fillRect(rect, color)
            else:
                paintChar(painter, rect, code, self.fontData, ink=color, paper=Qt.GlobalColor.transparent)
        painter.restore()

    def paintRooms(self, painter, x, y, cell):
        """Habitaciones con los colores configurados (visitada, no visitada, completada): como en el juego, el
        papel de cada casilla es el de su estado (de ejemplo se reparten) y el caracter usa la tinta de la visitada."""
        editor = self.editor
        step = 2 if editor.separated else 1
        states = [editor.colorValues[name] for name in ("gameMapColorVisited", "gameMapColorNotVisited", "gameMapColorCompleted")]
        def inkAndPaper(value):
            bright = (value >> 6) & 1
            return QColor(*ZX_COLORS[bright][value & 7]), QColor(*ZX_COLORS[bright][(value >> 3) & 7])
        for row in range(editor.mapRows):
            for column in range(editor.mapColumns):
                rect = QRectF((x + column * step) * cell, (y + row * step) * cell, cell, cell)
                painter.fillRect(rect, inkAndPaper(states[(row + column) % len(states)])[1])
        ink = inkAndPaper(states[0])[0]
        if self.fontData:
            painter.drawImage(QRectF(x * cell, y * cell, cell, cell), self.textImage(editor.currentChar, ink.name()))
        else:
            painter.setPen(QPen(ink))
            painter.drawText(QRectF(x * cell, y * cell, cell, cell), Qt.AlignmentFlag.AlignCenter, editor.currentChar)

    # ------------------------------------------------------------------ raton
    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        key = self.keyAt(event.position())
        if key:
            self.order.remove(key)
            self.order.append(key)       # el elemento arrastrado queda encima
            cx, cy = self.toCell(event.position())
            # desplazamiento del raton dentro del elemento, en celdas
            self.drag = (key, cx - self.editor.layout[key]["x"], cy - self.editor.layout[key]["y"])
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.update()

    def mouseMoveEvent(self, event):
        if self.drag:
            key, dx, dy = self.drag
            cx, cy = self.toCell(event.position())
            self.moved.emit(key, cx - dx, cy - dy)
        else:
            over = self.keyAt(event.position())
            self.setCursor(Qt.CursorShape.OpenHandCursor if over else Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if self.drag:
            self.drag = None
            over = self.keyAt(event.position())
            self.setCursor(Qt.CursorShape.OpenHandCursor if over else Qt.CursorShape.ArrowCursor)


class HudEditor(EditorPage):
    """Editor visual de posiciones sobre una pantalla .scr dentro del area de contenido del launcher.
    kind = "hud" (elementos del HUD), "title" (indicador de modo de la pantalla de inicio)
    o "redefine" (marcas de las teclas en la pantalla de redefinir teclas)."""

    def __init__(self, app, kind="hud"):
        config = KINDS[kind]
        language = app.current_lang if app.current_lang in TEXTS else "English"
        self.texts = dict(TEXTS[language], **KIND_TEXTS[language][kind])
        super().__init__(app, self.texts["title"])
        self.kind = kind
        self.modeChars = loadModeChars(config["file"]) if kind == "title" else None
        self.modeCharEntries = {}
        self.elements = config["elements"]
        self.layoutFile = config["file"]
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.preferredScreen = config["preferred"][self.lang]
        self.layout = loadLayout(self.layoutFile, self.elements)
        self.widths = {key: width for key, _, _, _, width, _, _ in self.elements}
        # barras de energia: hudEnergyBarLength posiciones
        barLength = max(2, min(32, int(getGameAttribute("hudEnergyBarLength", 10, MAPS_FILE) or 10)))
        for key in ("energyBar", "enemyEnergyBar"):
            if key in self.widths:
                self.widths[key] = barLength
        if "ammo" in self.widths and getGameAttribute("ammoDistance", False, MAPS_FILE) and not getGameAttribute("ammoMagazine", False, MAPS_FILE):
            # ammoDistance: la municion es una barra con una posicion por nivel
            levels = int(getGameAttribute("ammoDistanceLevels", 4, MAPS_FILE) or 4)
            self.widths["ammo"] = max(2, min(10, levels))
        self.heights = {key: 1 for key, *_ in self.elements}
        self.separatedCheck = None
        if kind == "gamemap":
            # tamano del mapa de habitaciones (del mapa de Tiled) y posicion de los atributos del juego
            screenWidth = int(getGameAttribute("screenWidth", 30, MAPS_FILE) or 30)
            self.mapColumns, self.mapRows = gameMapSize(MAPS_FILE, screenWidth)
            self.separated = bool(getGameAttribute("gameMapSeparatedRooms", False, MAPS_FILE))
            currentChar = str(getGameAttribute("gameMapCurrentChar", "X", MAPS_FILE))
            self.currentChar = currentChar if validModeChar(currentChar) else "X"
            # atributos de las pantallas visitadas, no visitadas y completadas (con brillo, sin parpadeo)
            self.colorValues = {name: int(getGameAttribute(name, default, MAPS_FILE))
                                for name, default in GAMEMAP_COLOR_DEFAULTS.items()}
            self.colorPickers = {}
            self.currentShowChar = bool(getGameAttribute("gameMapCurrentShowChar", True, MAPS_FILE))
            self.updateMapSize()
            self.layout["map"]["x"], self.layout["map"]["y"] = self.clamp(
                "map", int(getGameAttribute("gameMapXAdjustment", 14, MAPS_FILE)),
                int(getGameAttribute("gameMapYAdjustment", 10, MAPS_FILE)))
        self.colors = {key: ELEMENT_COLORS[i % len(ELEMENT_COLORS)] for i, (key, *_) in enumerate(self.elements)}
        self.entries = {}     # clave -> (entry x, entry y)
        self.visible = {}     # clave -> QCheckBox

        self.screens = self.screensWith(config["prefix"])
        self.usingFallback = False
        if not self.screens and config.get("fallback"):
            self.screens = self.screensWith(config["fallback"])
            self.preferredScreen = config["fallbackPreferred"][self.lang]
            self.usingFallback = bool(self.screens)

        # en Next el juego usa el .png de la pantalla si existe: se abre ese por defecto
        if getProjectPlatform() == "next":
            png = os.path.splitext(self.preferredScreen)[0] + ".png"
            if png in self.screens:
                self.preferredScreen = png

        self.build()
        self.updateFit()

    @staticmethod
    def screensWith(prefix):
        if not os.path.isdir(SCREENS_FOLDER):
            return []
        return sorted(f for f in os.listdir(SCREENS_FOLDER)
                      if f.lower().startswith(prefix) and f.lower().endswith((".scr", ".png")))

    def updateMapSize(self):
        """Ancho y alto del mapa: una casilla por habitacion; con espaciado doble, otra libre entre medias."""
        step = 2 if self.separated else 1
        self.widths["map"] = (self.mapColumns - 1) * step + 1
        self.heights["map"] = (self.mapRows - 1) * step + 1

    def clamp(self, key, x, y):
        """Mantiene el elemento entero dentro de la pantalla (con su ancho y su alto)."""
        x = max(0, min(SCREEN_COLUMNS - self.widths[key], int(x)))
        y = max(0, min(SCREEN_ROWS - self.heights[key], int(y)))
        return x, y

    def updateFit(self):
        """Aviso si el mapa se sale de la pantalla por ancho o alto (el ajuste no puede corregirlo)."""
        fitLabel = getattr(self, "fitLabel", None)
        if fitLabel is None:
            return
        overWidth = self.widths["map"] > SCREEN_COLUMNS
        overHeight = self.heights["map"] > SCREEN_ROWS
        if overWidth and overHeight:
            where = self.texts["where_both"]
        elif overWidth:
            where = self.texts["where_width"]
        elif overHeight:
            where = self.texts["where_height"]
        else:
            fitLabel.setText("")
            return
        fitLabel.setText(self.texts["overflow"].format(where=where))

    def charButton(self, char):
        """Selector de caracteres con la fuente del juego: solo los que valen entre comillas en Basic (validModeChar)."""
        lang = "es" if self.app.current_lang == "Spanish" else "en"
        return ZXCharButton(ord(char), lambda: getGameAttribute("fontCustom", "default", MAPS_FILE), lang,
                            allowed=lambda code: validModeChar(chr(code)))

    def onCurrentChar(self, value):
        if validModeChar(value):
            self.currentChar = value
            self.canvas.update()

    def onSeparated(self, checked):
        self.separated = checked
        self.updateMapSize()
        self.setPosition("map", self.layout["map"]["x"], self.layout["map"]["y"])

    # ------------------------------------------------------------------ interfaz
    def build(self):
        # --- selector de pantalla y rejilla, a la derecha del titulo
        if self.screens:
            self.headerLayout.addWidget(label(self.texts["screen"]))
            self.screenCombo = QComboBox()
            self.screenCombo.addItems(self.screens)
            self.screenCombo.setCurrentText(self.preferredScreen if self.preferredScreen in self.screens else self.screens[0])
            self.screenCombo.currentTextChanged.connect(lambda _t: self.loadBackground())
            self.headerLayout.addWidget(self.screenCombo)
        else:
            self.screenCombo = None
        # solo los elementos que imprime el juego (segun la ultima compilacion)
        self.used = usedElements(self.elements)
        self.onlyUsedCheck = QCheckBox(self.texts["only_used"])
        self.onlyUsedCheck.setChecked(self.used is not None)
        self.onlyUsedCheck.setEnabled(self.used is not None)
        self.onlyUsedCheck.setToolTip(self.texts["only_used_tip"] if self.used is not None
                                      else self.texts["only_used_unknown"])
        self.headerLayout.addWidget(self.onlyUsedCheck)
        self.gridCheck = QCheckBox(self.texts["grid"])
        self.gridCheck.setChecked(True)
        self.headerLayout.addWidget(self.gridCheck)
        # marca o desmarca todos los elementos de la lista (se mantiene al dia al marcar uno a uno)
        self.settingAll = False
        self.allCheck = QCheckBox(self.texts["all_elements"])
        self.allCheck.setChecked(True)
        self.allCheck.toggled.connect(self.onAllElements)
        self.headerLayout.addWidget(self.allCheck)
        self.rowWidgets = {}

        self.body.addWidget(label(self.texts["help"], "muted", wrap=True))
        if self.usingFallback:
            self.body.addWidget(label(self.texts["fallback"], "warn", wrap=True))
        elif not self.screens:
            self.body.addWidget(label(self.texts["no_screen"], "error", wrap=True))

        row = QHBoxLayout()
        row.setSpacing(12)
        self.body.addLayout(row, 1)

        # --- pantalla (se escala al espacio que deja la lista)
        self.canvas = ScreenCanvas(self)
        self.canvas.moved.connect(self.setPosition)
        self.gridCheck.toggled.connect(self.onGrid)
        row.addWidget(self.canvas, 1)

        # --- lista de elementos (ancho fijo, con desplazamiento si no cabe)
        panel = QWidget()
        grid = QGridLayout(panel)
        grid.setContentsMargins(0, 0, 8, 0)
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(0, 1)
        line = 0
        for key, _, _, _, _, nameEs, nameEn in self.elements:
            check = QCheckBox(nameEs if self.lang == "es" else nameEn)
            check.setIcon(colorIcon(self.colors[key]))
            check.setChecked(True)
            check.toggled.connect(lambda _c: self.canvas.update())
            check.toggled.connect(self.syncAllCheck)
            self.visible[key] = check
            grid.addWidget(check, line, 0)
            entries = []
            self.rowWidgets[key] = [check]
            for column, axis in enumerate(("x", "y")):
                axisLabel = label(axis.upper(), "muted")
                grid.addWidget(axisLabel, line, 1 + column * 2, Qt.AlignmentFlag.AlignRight)
                self.rowWidgets[key].append(axisLabel)
                entry = QLineEdit(str(self.layout[key][axis]))
                self.rowWidgets[key].append(entry)
                entry.setFixedWidth(44)
                entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
                entry.textEdited.connect(lambda _t, k=key: self.onEntryEdited(k))
                entry.editingFinished.connect(lambda k=key: self.onEntry(k))
                grid.addWidget(entry, line, 2 + column * 2)
                entries.append(entry)
            self.entries[key] = entries
            line += 1

        # --- mapa del juego: tamano y espaciado doble
        if self.kind == "gamemap":
            grid.addWidget(label(self.texts["map_size"].format(columns=self.mapColumns, rows=self.mapRows), "muted"),
                           line, 0, 1, 5)
            line += 1
            self.fitLabel = label("", "warn", wrap=True)
            grid.addWidget(self.fitLabel, line, 0, 1, 5)
            line += 1
            self.separatedCheck = QCheckBox(self.texts["separated"])
            self.separatedCheck.setChecked(self.separated)
            self.separatedCheck.toggled.connect(self.onSeparated)
            grid.addWidget(self.separatedCheck, line, 0, 1, 5)
            line += 1
            grid.addWidget(label(self.texts["current_char"]), line, 0, 1, 3)
            self.currentCharEntry = self.charButton(self.currentChar)
            self.currentCharEntry.valueChanged.connect(lambda code: self.onCurrentChar(chr(code)))
            grid.addWidget(self.currentCharEntry, line, 3, 1, 2)
            line += 1
            heading = label(self.texts["colors_title"], "heading")
            grid.addWidget(heading, line, 0, 1, 5)
            line += 1
            colorLabels = {"gameMapColorVisited": "color_visited", "gameMapColorNotVisited": "color_not_visited",
                           "gameMapColorCompleted": "color_completed"}
            for name, textKey in colorLabels.items():
                grid.addWidget(label(self.texts[textKey]), line, 0, 1, 3)
                # la visitada tiene tinta, papel, brillo y parpadeo; las demas, papel y brillo
                picker = ZXColorButton("attr" if name == "gameMapColorVisited" else "paperNoFlash",
                                       self.colorValues[name], self.lang)
                grid.addWidget(picker, line, 3, 1, 2)
                self.colorPickers[name] = picker
                line += 1
            self.currentShowCharCheck = QCheckBox(self.texts["current_show_char"])
            self.currentShowCharCheck.setChecked(self.currentShowChar)
            grid.addWidget(self.currentShowCharCheck, line, 0, 1, 5)
            line += 1

        # --- caracteres del indicador de modo (solo en el editor de la pantalla de inicio)
        if self.modeChars is not None:
            heading = label(self.texts["mode_chars"], "heading")
            grid.addWidget(heading, line, 0, 1, 5)
            grid.setRowMinimumHeight(line, heading.sizeHint().height() + 14)
            heading.setAlignment(Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft)
            line += 1
            for mode in DEFAULT_MODE_CHARS:
                grid.addWidget(label(self.texts[mode]), line, 0)
                entry = self.charButton(self.modeChars[mode])
                entry.valueChanged.connect(lambda code, m=mode: self.onModeChar(m, chr(code)))
                grid.addWidget(entry, line, 1, 1, 4)
                self.modeCharEntries[mode] = entry
                line += 1
        grid.setRowStretch(line, 1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(panel)
        scroll.setFixedWidth(max(300, panel.sizeHint().width() + 16))
        row.addWidget(scroll)
        self.onlyUsedCheck.toggled.connect(self.applyOnlyUsed)
        self.applyOnlyUsed()

        # --- pie (los de la derecha, de derecha a izquierda)
        self.addFooterButton(self.texts["save_build"], "primary", lambda: self.app.save_and_build(self.save))
        self.addFooterButton(self.texts["save"], "primary", self.saveAndStay)
        self.addFooterButton(self.texts["close"], "danger", self.app.show_log)
        self.addFooterButton(self.texts["defaults"], None, self.restoreDefaults, left=True)

        self.loadBackground()

    # ------------------------------------------------------------------ dibujo
    def loadBackground(self):
        self.canvas.image = renderScreen(SCREENS_FOLDER / self.screenCombo.currentText()) if self.screenCombo else None
        self.canvas.update()

    def isShown(self, key):
        """Se dibuja si esta marcado y, con 'solo los que usa el juego', si el juego lo usa."""
        if not self.visible[key].isChecked():
            return False
        return not self.onlyUsedCheck.isChecked() or self.used is None or key in self.used

    def onAllElements(self, checked):
        self.settingAll = True
        for check in self.visible.values():
            check.setChecked(checked)
        self.settingAll = False
        self.canvas.update()

    def syncAllCheck(self, _checked=None):
        if self.settingAll:
            return
        self.allCheck.blockSignals(True)
        self.allCheck.setChecked(all(check.isChecked() for check in self.visible.values()))
        self.allCheck.blockSignals(False)

    def applyOnlyUsed(self, _checked=None):
        hide = self.onlyUsedCheck.isChecked() and self.used is not None
        for key, widgets in self.rowWidgets.items():
            for widget in widgets:
                widget.setVisible(not hide or key in self.used)
        self.canvas.update()

    def onGrid(self, checked):
        self.canvas.showGrid = checked
        self.canvas.update()

    def sample(self, key):
        if key == "mode" and self.modeChars:
            return self.modeChars["arcade"]
        return sampleText(key, self.widths[key])

    def setPosition(self, key, x, y):
        x, y = self.clamp(key, x, y)
        self.layout[key]["x"], self.layout[key]["y"] = x, y
        for entry, value in zip(self.entries[key], (x, y)):
            if entry.text() != str(value):
                entry.setText(str(value))
            setFlag(entry, "invalid", False)
        self.updateFit()
        self.canvas.update()

    # ------------------------------------------------------------------ eventos
    def parseEntry(self, key):
        """(x, y) escritos si son enteros dentro de la pantalla; si no, None."""
        try:
            x, y = int(self.entries[key][0].text()), int(self.entries[key][1].text())
        except ValueError:
            return None
        return (x, y) if self.clamp(key, x, y) == (x, y) else None

    def onEntryEdited(self, key):
        # mientras se escribe: mueve el elemento si el valor es valido y marca la casilla si no
        position = self.parseEntry(key)
        if position:
            self.layout[key]["x"], self.layout[key]["y"] = position
            self.canvas.update()
        for entry in self.entries[key]:
            setFlag(entry, "invalid", position is None)

    def onEntry(self, key):
        # al terminar (Intro o salir de la casilla): se ajusta a la pantalla o se recupera el valor anterior
        try:
            x = int(self.entries[key][0].text())
            y = int(self.entries[key][1].text())
        except ValueError:
            x, y = self.layout[key]["x"], self.layout[key]["y"]
        self.setPosition(key, x, y)

    # ------------------------------------------------------------------ acciones
    def restoreDefaults(self):
        for key, pos in defaultLayout(self.elements).items():
            self.setPosition(key, pos["x"], pos["y"])
        if self.kind == "gamemap":
            self.currentCharEntry.setValue(ord("X"))
            self.onCurrentChar("X")
            for name, picker in self.colorPickers.items():
                picker.setValue(GAMEMAP_COLOR_DEFAULTS[name])
            self.currentShowCharCheck.setChecked(True)
        for mode, entry in self.modeCharEntries.items():
            entry.setValue(ord(DEFAULT_MODE_CHARS[mode]))
            self.onModeChar(mode, DEFAULT_MODE_CHARS[mode])

    def onModeChar(self, mode, value):
        if validModeChar(value):
            self.modeChars[mode] = value
            self.canvas.update()

    def save(self):
        for key in self.entries:
            self.onEntry(key)
        if self.kind == "gamemap":
            # posicion, espaciado y caracter en los atributos del juego (los que lee tiled-build)
            data = readGameAttributesData()
            attributes = data.setdefault("attributes", {})
            attributes["gameMapXAdjustment"] = self.layout["map"]["x"]
            attributes["gameMapYAdjustment"] = self.layout["map"]["y"]
            attributes["gameMapSeparatedRooms"] = self.separated
            attributes["gameMapCurrentChar"] = self.currentChar
            for name, picker in self.colorPickers.items():
                attributes[name] = picker.value
            attributes["gameMapCurrentShowChar"] = self.currentShowCharCheck.isChecked()
            writeGameAttributesData(data)
            self.app.log_write(self.texts["saved"])
            return True
        saveLayout(self.layout, self.layoutFile, self.elements)
        if self.modeChars is not None:
            saveModeChars(self.modeChars, self.layoutFile)
        self.app.log_write(self.texts["saved"])
        return True

    def saveAndStay(self):
        if self.save():
            self.setStatus(self.texts["saved"].strip(), "ok")
