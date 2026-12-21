# -*- coding: utf-8 -*-
"""Editor de la caratula de la cinta (J-card de casete con desplegable): solapa, lomo, portada e interior.

Todo sale relleno con los datos del proyecto (nombre del juego, plataforma, pantalla de carga) y se retoca
con unos pocos campos y plantillas fijas. Se guarda en projects/<nombre>/cover.json (se clona con el
proyecto) y se exporta a dist/ como PNG a 300 ppp y como PDF en A4 con marcas de corte y de doblez.

Medidas de la J-card estandar (mm), de izquierda a derecha por la cara impresa:
    solapa 25.4 | lomo 12.7 | portada 63.5 | interior 63.5     alto 101.6
El interior se dobla por detras de la portada y se ve al desplegarla.
"""
import datetime
import json
import os

from PySide6.QtCore import QMarginsF, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QSlider,
                               QScrollArea, QSizePolicy, QVBoxLayout, QWidget)

from builder.helper import ASSETS_FOLDER, DIST_FOLDER, MAPS_FILE, PROJECT_FOLDER, getGameAttribute, getMapGameFileName
from builder.QtUi import EditorPage, error, floatingPanel, label
from builder.ScrImage import HEIGHT as SCR_HEIGHT, WIDTH as SCR_WIDTH, loadScrRgb
from configuration.project import getProjectPlatformName

FLAP, SPINE, FRONT, INSIDE, CARD_HEIGHT = 25.4, 12.7, 63.5, 63.5, 101.6
CARD_WIDTH = FLAP + SPINE + FRONT + INSIDE
PANELS = {"flap": (0, FLAP), "spine": (FLAP, SPINE), "front": (FLAP + SPINE, FRONT),
          "inside": (FLAP + SPINE + FRONT, INSIDE)}
EXPORT_DPI = 300
ENGINE_LOGO = QImage(os.path.join(os.getcwd(), "ui", "infinity_logo.png"))   # como en el launcher (cwd = src/)
COVER_FILE = "cover.json"
SCREENS_DIR = os.path.join(ASSETS_FOLDER, "screens")
RAINBOW = ["#D70000", "#D7D700", "#00D700", "#00D7D7"]
# estilo Spectrum clasico de las cintas de los 80: banda amarilla con SPECTRUM y lomo rosa
RETRO_BAND = 11
SPINE_LOGO = 14                             # largo (mm) del logo de ZX Infini7y al final del lomo

# colores del Spectrum (normal y brillante)
COLORS = ["#000000", "#0000D7", "#D70000", "#D700D7", "#00D700", "#00D7D7", "#D7D700", "#D7D7D7",
          "#000000", "#0000FF", "#FF0000", "#FF00FF", "#00FF00", "#00FFFF", "#FFFF00", "#FFFFFF"]
COLOR_NAMES = {
    "es": ["negro", "azul", "rojo", "magenta", "verde", "cian", "amarillo", "blanco"],
    "en": ["black", "blue", "red", "magenta", "green", "cyan", "yellow", "white"],
}
TEMPLATES = ("rainbow", "frame", "poster")
# imagenes: global (fondo de toda la caratula), portada (centrada en su hueco o de fondo) e interior (de fondo)
IMAGE_KEYS = ("globalImage", "image", "insideImage")
IMAGE_MODES = ("center", "background")
BLUR_MAX_MM = 2.5                           # radio del desenfoque al 100 %
# colores (#RRGGBB) de cada parte: fondo y texto de cada cara, destacado y los del estilo Spectrum clasico
PARTS = ("flap", "spine", "front", "inside")
DEFAULT_COLORS = {**{part + "Bg": "#000000" for part in PARTS}, **{part + "Text": "#FFFFFF" for part in PARTS},
                  "accent": "#FFFF00", "retroLabel": "#FFE500", "retroSpine": "#E5007D", "retroText": "#000000"}

TEXTS = {
    "es": {
        "title": "Carátula de la cinta",
        "help": "Carátula de casete con solapa, lomo, portada e interior desplegable. Sale con los datos del "
                "proyecto; cambia lo que quieras y expórtala a dist/ (PNG a 300 ppp y PDF en A4 para imprimir).",
        "retro": "Estilo Spectrum clásico (banda amarilla y lomo rosa)",
        "separators": "Exportar las rayas entre partes del mismo fondo",
        "template": "Plantilla:", "templates": {"rainbow": "Arcoíris clásico", "frame": "Marco", "poster": "Póster"},
        "gameTitle": "Título:", "subtitle": "Subtítulo:", "author": "Autor:", "year": "Año:",
        "globalImage": "Imagen global:", "image": "Imagen portada:", "insideImage": "Imagen interior:",
        "imageMode": "Portada:", "imageModes": {"center": "imagen centrada", "background": "imagen de fondo"},
        "blur": "Desenfocar fondos:", "blurHelp": "Desenfoca las imágenes de fondo para que el texto destaque.",
        "veil": "Velo de color:", "veilHelp": "Cubre las imágenes de fondo con el color de fondo de cada parte "
                                              "(aclara u oscurece) para que el texto se lea mejor.",
        "noImage": "(ninguna)", "otherImage": "Otra imagen...", "chooseImage": "Elegir imagen",
        "colors": "Colores:", "background": "Fondo", "text": "Texto", "accent": "Destacado:", "bright": "brillante",
        "parts": {"flap": "Solapa", "spine": "Lomo", "front": "Portada", "inside": "Interior"},
        "retroLabel": "Etiqueta:", "retroSpine": "Lomo clásico:", "retroText": "Texto clásico:",
        "custom": "personalizado", "otherColor": "Otro color...",
        "back": "Solapa:", "inside": "Interior:",
        "export": "EXPORTAR PNG Y PDF", "close": "CERRAR", "reset": "VALORES INICIALES",
        "exported": "Exportada: {png} y {pdf}", "saved": "Guardado en {file}",
        "error": "No se pudo exportar:\n{error}",
        "pdfHelp": "Recorta por las marcas de las esquinas y dobla por las marcas de los bordes.",
        "loadZx": "CARGA\nLOAD \"\" y pulsa ENTER.",
        "loadNext": "CARGA\nAbre el fichero .nex desde el navegador de NextZXOS.",
        "controls": "CONTROLES\nO  izquierda\nP  derecha\nQ  arriba\nA  abajo\nESPACIO  acción\n\n"
                    "También con joystick Kempston.",
        "madeWith": "Hecho con ZX Infini7y",
    },
    "en": {
        "title": "Tape cover",
        "help": "Cassette inlay with flap, spine, front and fold-out inside. It starts with the project's data; "
                "change whatever you want and export it to dist/ (PNG at 300 dpi and A4 PDF to print).",
        "retro": "Classic Spectrum style (yellow band and pink spine)",
        "separators": "Export the lines between parts with the same background",
        "template": "Template:", "templates": {"rainbow": "Classic rainbow", "frame": "Frame", "poster": "Poster"},
        "gameTitle": "Title:", "subtitle": "Subtitle:", "author": "Author:", "year": "Year:",
        "globalImage": "Global image:", "image": "Front image:", "insideImage": "Inside image:",
        "imageMode": "Front:", "imageModes": {"center": "centred image", "background": "background image"},
        "blur": "Blur backgrounds:", "blurHelp": "Blurs the background images so the text stands out.",
        "veil": "Colour veil:", "veilHelp": "Covers the background images with each part's background colour "
                                            "(lightens or darkens) so the text is easier to read.",
        "noImage": "(none)", "otherImage": "Other image...", "chooseImage": "Choose image",
        "colors": "Colours:", "background": "Background", "text": "Text", "accent": "Accent:", "bright": "bright",
        "parts": {"flap": "Flap", "spine": "Spine", "front": "Front", "inside": "Inside"},
        "retroLabel": "Label:", "retroSpine": "Classic spine:", "retroText": "Classic text:",
        "custom": "custom", "otherColor": "Other colour...",
        "back": "Flap:", "inside": "Inside:",
        "export": "EXPORT PNG AND PDF", "close": "CLOSE", "reset": "DEFAULT VALUES",
        "exported": "Exported: {png} and {pdf}", "saved": "Saved to {file}",
        "error": "Could not export:\n{error}",
        "pdfHelp": "Cut along the corner marks and fold along the edge marks.",
        "loadZx": "LOADING\nLOAD \"\" and press ENTER.",
        "loadNext": "LOADING\nOpen the .nex file from the NextZXOS browser.",
        "controls": "CONTROLS\nO  left\nP  right\nQ  up\nA  down\nSPACE  action\n\nKempston joystick too.",
        "madeWith": "Made with ZX Infini7y",
    },
}


def coverPath():
    return os.path.join(PROJECT_FOLDER, COVER_FILE)


def defaultCover(lang):
    t = TEXTS[lang]
    platform = getProjectPlatformName()
    year = str(datetime.date.today().year)
    return {
        "template": "rainbow", "retro": False, "separators": False,
        "title": str(getGameAttribute("gameName", "Game Name", MAPS_FILE)),
        "subtitle": "ZX Spectrum Next" if platform == "next" else "ZX Spectrum 128K",
        "author": "", "year": year,
        "image": "loading", "imageMode": "center", "globalImage": "", "insideImage": "", "veil": 40, "blur": 0,
        **DEFAULT_COLORS,
        "back": "© " + year + "\n\n" + t["madeWith"],
        "inside": (t["loadNext"] if platform == "next" else t["loadZx"]) + "\n\n" + t["controls"],
    }


def loadCover(lang):
    data = defaultCover(lang)
    try:
        with open(coverPath(), "r", encoding="utf-8") as f:
            saved = json.load(f)
        # caratulas antiguas: un fondo, un texto y un destacado (indices de COLORS) para todo
        for old, keys in (("background", [p + "Bg" for p in PARTS]), ("text", [p + "Text" for p in PARTS]),
                          ("accent", ["accent"])):
            if isinstance(saved.get(old), int) and 0 <= saved[old] < len(COLORS):
                data.update({key: COLORS[saved[old]] for key in keys})
        if "fade" in saved and "veil" not in saved:      # nombre anterior del velo
            saved["veil"] = saved["fade"]
        # los enteros sueltos son indices de colores de caratulas antiguas (salvo velo y desenfoque)
        data.update({k: v for k, v in saved.items()
                     if k in data and (isinstance(v, bool) or not isinstance(v, int) or k in ("veil", "blur"))})
    except (OSError, ValueError):
        pass
    return data


def saveCover(data):
    with open(coverPath(), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
        f.write("\n")


def projectScreens():
    """Pantallas del proyecto (assets/screens), sin extension."""
    try:
        names = {os.path.splitext(f)[0] for f in os.listdir(SCREENS_DIR) if f.lower().endswith((".scr", ".png"))}
    except OSError:
        return []
    return sorted(names, key=lambda n: (n != "loading", n != "title", n))


def loadImage(source):
    """QImage de una pantalla del proyecto (PNG o .scr) o de un fichero, o None."""
    if not source:
        return None
    if os.path.isabs(source):
        image = QImage(source)
        return None if image.isNull() else image
    png, scr = os.path.join(SCREENS_DIR, source + ".png"), os.path.join(SCREENS_DIR, source + ".scr")
    if os.path.isfile(png):
        image = QImage(png)
        if not image.isNull():
            return image
    rgb = loadScrRgb(scr)
    if rgb is None:
        return None
    return QImage(rgb, SCR_WIDTH, SCR_HEIGHT, SCR_WIDTH * 3, QImage.Format.Format_RGB888).copy()


class _Painter:
    """Dibujo en milimetros sobre una QImage de pxPerMm pixeles por milimetro."""

    def __init__(self, painter, pxPerMm, data):
        self.p = painter
        self.k = pxPerMm
        self.data = data
        if data is None:                    # solo para dibujar imagenes (desenfoque)
            return
        self.colors = {key: QColor(data[key]) for key in DEFAULT_COLORS}
        self.accent = self.colors["accent"]
        self.part("front")

    def part(self, name):
        """Colores de fondo (bg) y texto (fg) de una cara."""
        self.bg, self.fg = self.colors[name + "Bg"], self.colors[name + "Text"]

    def rect(self, x, y, w, h):
        return QRectF(x * self.k, y * self.k, w * self.k, h * self.k)

    def fill(self, x, y, w, h, color):
        self.p.fillRect(self.rect(x, y, w, h), QColor(color))

    def font(self, size, bold=False, italic=False, spacing=0, weight=None):
        """Fuente de size mm; spacing: espacio extra entre letras (mm)."""
        font = QFont("Sans Serif")
        font.setPixelSize(max(1, int(size * self.k)))
        font.setBold(bold)
        if weight is not None:
            font.setWeight(weight)
        font.setItalic(italic)
        if spacing:
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing * self.k)
        return font

    def text(self, x, y, w, h, text, size, color=None, align=Qt.AlignmentFlag.AlignLeft, wrap=True, **fontArgs):
        self.p.setFont(self.font(size, **fontArgs))
        self.p.setPen(QColor(color or self.fg))
        flags = align | (Qt.TextFlag.TextWordWrap if wrap else Qt.TextFlag.TextSingleLine)
        self.p.drawText(self.rect(x, y, w, h), int(flags), text)

    def fitText(self, x, y, w, h, text, size, minSize, **kw):
        """Texto que cabe en el rectangulo: baja el tamano hasta minSize si hace falta."""
        fontArgs = {k: v for k, v in kw.items() if k not in ("color", "align", "wrap")}
        flags = Qt.TextFlag.TextWordWrap if kw.get("wrap", True) else Qt.TextFlag.TextSingleLine
        while size > minSize:
            self.p.setFont(self.font(size, **fontArgs))
            bounds = self.p.boundingRect(self.rect(x, y, w, 1000), int(flags), text)
            if bounds.width() <= w * self.k + 1 and bounds.height() <= h * self.k + 1:
                break
            size *= 0.92
        self.text(x, y, w, h, text, size, **kw)

    def image(self, image, x, y, w, h, crop=False, blur=0):
        """Imagen escalada sin suavizar (pixel art): entera dentro del hueco o, con crop, llenandolo.
        blur (0-100): desenfoque, hasta BLUR_MAX_MM de radio."""
        if blur > 0 and image is not None:
            image = self.blurred(image, w, h, crop, blur)
            crop = False
        if image is None:
            self.fill(x, y, w, h, "#404040")
            return
        target = self.rect(x, y, w, h)
        scale = (max if crop else min)(target.width() / image.width(), target.height() / image.height())
        dw, dh = image.width() * scale, image.height() * scale
        dest = QRectF(target.center().x() - dw / 2, target.center().y() - dh / 2, dw, dh)
        self.p.save()
        self.p.setClipRect(target)
        self.p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        self.p.drawImage(dest, image)
        self.p.restore()

    def blurred(self, image, w, h, crop, blur):
        """La imagen ya escalada al hueco (w x h mm) y desenfocada con Pillow (GaussianBlur)."""
        from PIL import Image, ImageFilter
        width, height = max(1, int(w * self.k)), max(1, int(h * self.k))
        canvas = QImage(width, height, QImage.Format.Format_RGBA8888)
        canvas.fill(Qt.GlobalColor.transparent)
        painter = QPainter(canvas)
        sub = _Painter(painter, self.k, None)
        sub.image(image, 0, 0, w, h, crop)
        painter.end()
        pil = Image.frombuffer("RGBA", (width, height), bytes(canvas.constBits()), "raw", "RGBA",
                               canvas.bytesPerLine(), 1)
        pil = pil.filter(ImageFilter.GaussianBlur(BLUR_MAX_MM * self.k * min(blur, 100) / 100))
        data = pil.tobytes()
        return QImage(data, width, height, width * 4, QImage.Format.Format_RGBA8888).copy()

    def veil(self, part, amount):
        """Atenua una cara (amount 0-100 %) con su color de fondo: el texto se lee mejor sobre una imagen."""
        if amount > 0:
            color = QColor(self.colors[part + "Bg"])
            color.setAlpha(int(255 * min(amount, 100) / 100))
            self.fill(PANELS[part][0], 0, PANELS[part][1], CARD_HEIGHT, color)

    def border(self, x, y, w, h, thickness, color):
        """Marco de thickness mm por dentro del rectangulo (deja ver lo de debajo)."""
        t = thickness
        for rect in ((x, y, w, t), (x, y + h - t, w, t), (x, y, t, h), (x + w - t, y, t, h)):
            self.fill(*rect, color)

    def badge(self, x, y, w, h, color, shadow=0.0):
        """Recuadro con borde negro fino y, con shadow (mm), sombra desplazada: parece flotar."""
        self.p.save()
        if shadow:
            self.p.fillRect(self.rect(x + shadow, y + shadow, w, h), QColor(0, 0, 0, 140))
        self.p.setPen(QPen(QColor("#000000"), 0.3 * self.k))
        self.p.setBrush(QColor(color))
        self.p.drawRect(self.rect(x, y, w, h))
        self.p.restore()

    def spreadText(self, x, y, w, h, text, size, color, **fontArgs):
        """Una linea centrada en vertical con las letras repartidas de punta a punta del ancho w."""
        font = self.font(size, **fontArgs)
        self.p.setFont(font)
        width = self.p.fontMetrics().horizontalAdvance(text)
        if len(text) > 1:
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, max(0.0, (w * self.k - width) / (len(text) - 1)))
        self.p.setFont(font)
        self.p.setPen(QColor(color))
        self.p.drawText(self.rect(x, y, w + size, h), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                        text)

    def rainbow(self, x, y, w, h, stripe):
        """Franjas diagonales del Spectrum desde la esquina inferior derecha del hueco."""
        self.p.save()
        self.p.setClipRect(self.rect(x, y, w, h))
        self.p.setPen(Qt.PenStyle.NoPen)
        right, bottom = x + w, y + h
        for i, color in enumerate(RAINBOW):
            offset = stripe * (len(RAINBOW) - i) + 8
            a, b = offset, offset - stripe
            points = [(right - a, bottom), (right - b, bottom), (right, bottom - b), (right, bottom - a)]
            self.p.setBrush(QColor(color))
            self.p.drawPolygon(QPolygonF([QPointF(px * self.k, py * self.k) for px, py in points]))
        self.p.restore()

    def spineText(self, x, w, text, size, color=None, start=8, length=CARD_HEIGHT - 12 - SPINE_LOGO, center=False,
                  **fontArgs):
        """Texto del lomo, girado (se lee de arriba abajo), de start a start + length mm."""
        self.p.save()
        self.p.translate((x + w) * self.k, 0)
        # margen de 8 mm arriba: deja sitio a las franjas de las plantillas
        self.p.rotate(90)
        fontArgs.setdefault("bold", True)
        self.fitText(start, 1, length, w - 2, text, size, 1.5, color=color, wrap=False, **fontArgs,
                     align=Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignHCenter if center
                                                            else Qt.AlignmentFlag.AlignLeft))
        self.p.restore()


def partSurface(data, images, part):
    """Lo que se ve de fondo en una parte: su color o la imagen que la cubre (para saber si dos partes
    seguidas se confunden)."""
    if part == "spine":                     # el lomo siempre es de su color
        return data["retroSpine"] if data["retro"] else data["spineBg"]
    if images.get("globalImage"):
        return "globalImage"
    if part == "front" and images.get("image") and data["imageMode"] == "background":
        return "frontImage"
    if part == "inside" and images.get("insideImage"):
        return "insideImage"
    return data[part + "Bg"]


def paintSeparators(painter, data, images, pxPerMm):
    """Una raya fina entre dos partes seguidas que tienen el mismo fondo (siempre en el editor; al exportar,
    si se marca la opcion separators)."""
    pen = QPen(QColor(128, 128, 128, 170), max(1.0, 0.25 * pxPerMm), Qt.PenStyle.DashLine)
    painter.setPen(pen)
    for a, b in zip(PARTS, PARTS[1:]):
        if partSurface(data, images, a).upper() == partSurface(data, images, b).upper():
            x = PANELS[b][0] * pxPerMm
            painter.drawLine(QPointF(x, 0), QPointF(x, CARD_HEIGHT * pxPerMm))


def renderCover(data, images, pxPerMm, separators=False):
    """La J-card completa como QImage. images: clave de IMAGE_KEYS -> QImage (o None).
    separators: rayas entre partes seguidas del mismo fondo."""
    out = QImage(int(CARD_WIDTH * pxPerMm), int(CARD_HEIGHT * pxPerMm), QImage.Format.Format_RGB32)
    painter = QPainter(out)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    d = _Painter(painter, pxPerMm, data)
    if images.get("globalImage"):           # una sola imagen de fondo para toda la caratula
        d.image(images["globalImage"], 0, 0, CARD_WIDTH, CARD_HEIGHT, crop=True, blur=data["blur"])
        for part in PARTS:
            d.veil(part, data["veil"])
    # el lomo (canto) siempre es de su color, solido (la imagen global no se ve en el)
    solid = PARTS if not images.get("globalImage") else ("spine",)
    for part in solid:
        d.fill(PANELS[part][0], 0, PANELS[part][1], CARD_HEIGHT, d.colors[part + "Bg"])
    title, subtitle = data["title"], data["subtitle"]
    credit = " ".join(part for part in (data["year"], data["author"]) if part)
    fx, fw = PANELS["front"]
    sx, sw = PANELS["spine"]
    ix, iw = PANELS["inside"]
    m = 4                                   # margen interior de cada cara

    # estilo Spectrum clasico: banda amarilla arriba de la portada y lomo rosa (se dibujan al final)
    retro = data["retro"]
    ft = RETRO_BAND if retro else 0         # la portada empieza debajo de la banda
    bottom = CARD_HEIGHT
    template = data["template"]
    d.part("front")
    front = images.get("image")
    if front and data["imageMode"] == "background":
        d.image(front, fx, 0, fw, CARD_HEIGHT, crop=True, blur=data["blur"])
        d.veil("front", data["veil"])
        front = None                        # de fondo: el hueco de la plantilla queda vacio

    def slot(x, y, w, h, crop=False):
        if front:
            d.image(front, x, y, w, h, crop)

    if template == "frame":
        d.border(fx + 2, ft + 2, fw - 4, bottom - ft - 4, 2, d.accent)
        imageH = (fw - 12) * 0.75
        slot(fx + 6, ft + 6, fw - 12, imageH)
        top = ft + 6 + imageH + 3
        d.fitText(fx + 6, top, fw - 12, bottom - 19 - top, title, 9, 4, bold=True,
                  align=Qt.AlignmentFlag.AlignHCenter)
        d.text(fx + 6, bottom - 18, fw - 12, 6, subtitle, 3.2, color=d.accent, bold=True,
               align=Qt.AlignmentFlag.AlignHCenter)
        d.text(fx + 6, bottom - 11, fw - 12, 5, credit, 2.6, align=Qt.AlignmentFlag.AlignHCenter)
        d.part("spine")
        d.fill(sx + 1, 0, 0.8, CARD_HEIGHT, d.accent)
        d.fill(sx + sw - 1.8, 0, 0.8, CARD_HEIGHT, d.accent)
        d.spineText(sx, sw, title, 5)
    elif template == "poster":
        imageH = fw * 0.75                  # pantalla a sangre arriba (4:3) y titulo grande debajo
        slot(fx, ft, fw, imageH, crop=True)
        d.fill(fx, ft + imageH, fw, 1.5, d.accent)
        top = ft + imageH + 5
        d.fitText(fx + m, top, fw - 2 * m, bottom - 17 - top, title, 11, 4, bold=True,
                  align=Qt.AlignmentFlag.AlignHCenter)
        d.text(fx + m, bottom - 16, fw - 2 * m, 6, subtitle, 3.2, color=d.accent, bold=True,
               align=Qt.AlignmentFlag.AlignHCenter)
        d.text(fx + m, bottom - 9, fw - 2 * m, 5, credit, 2.6, align=Qt.AlignmentFlag.AlignHCenter)
        d.part("spine")
        d.fill(sx, 0, sw, 6, d.accent)
        d.fill(sx, CARD_HEIGHT - 5 - SPINE_LOGO, sw, 0.8, d.accent)     # abajo queda el logo
        d.spineText(sx, sw, title, 5)
    else:                                   # rainbow
        titleH = 14 if retro else 20
        d.fitText(fx + m, ft + m, fw - 2 * m, titleH, title, 9, 4, bold=True)
        imageY = ft + m + titleH + 2
        imageH = (fw - 2 * m) * 0.75
        slot(fx + m, imageY, fw - 2 * m, imageH)
        d.text(fx + m, imageY + imageH + 3, fw - 2 * m, 6, subtitle, 3.2, color=d.accent, bold=True)
        d.text(fx + m, bottom - 10, fw - 22, 6, credit, 2.6)
        d.rainbow(fx, ft, fw, bottom - ft, 3)
        d.part("spine")
        d.spineText(sx, sw, title, 5)
        for i, color in enumerate(RAINBOW):
            d.fill(sx + 1.5 + i * (sw - 3) / 4, 1.5, (sw - 3) / 4, 5, color)     # arriba: abajo va el logo

    if retro:
        # portada: etiqueta flotante (redondeada y con sombra) con SPECTRUM en cursiva espaciada
        platform = "SPECTRUM" + (" NEXT" if getProjectPlatformName() == "next" else "")
        retroFont = {"italic": True, "weight": QFont.Weight.DemiBold}
        label, ink = d.colors["retroLabel"], d.colors["retroText"]
        d.badge(fx + 2.5, 2.2, fw - 5, 6.6, label, shadow=0.7)
        d.spreadText(fx + 5, 2.2, fw - 10, 6.6, platform, 4.2, ink, **retroFont)
        d.fill(sx, 0, sw, CARD_HEIGHT, d.colors["retroSpine"])
        d.badge(sx + 1.8, 3, sw - 3.6, 24, label)
        d.p.save()                          # SPECTRUM del lomo, girado y repartido a lo largo de la caja
        d.p.translate((sx + sw - 1.8) * d.k, 0)
        d.p.rotate(90)
        d.spreadText(5.5, 1, 19, sw - 5.6, "SPECTRUM", 3.2, ink, **retroFont)
        d.p.restore()
        d.spineText(sx, sw, title, 5.5, color=ink, start=31, length=CARD_HEIGHT - 35 - SPINE_LOGO)

    # logo de ZX Infini7y abajo del lomo (canto), en todas las plantillas
    # girado como el texto del lomo: ocupa SPINE_LOGO mm de largo al final
    if not ENGINE_LOGO.isNull():
        logoAcross = SPINE_LOGO * ENGINE_LOGO.height() / ENGINE_LOGO.width()
        d.p.save()
        d.p.translate((sx + sw) * d.k, 0)
        d.p.rotate(90)
        d.image(ENGINE_LOGO, CARD_HEIGHT - 2 - SPINE_LOGO, (sw - logoAcross) / 2, SPINE_LOGO, logoAcross)
        d.p.restore()

    # solapa e interior: iguales en todas las plantillas
    flapX, flapW = PANELS["flap"]
    d.part("flap")
    logoW = flapW - 7
    logoH = logoW * ENGINE_LOGO.height() / ENGINE_LOGO.width() if not ENGINE_LOGO.isNull() else 0
    d.text(flapX + 2.5, m, flapW - 5, CARD_HEIGHT - 2 * m - logoH - 3, data["back"], 2.4)
    if logoH:                               # logo de ZX Infini7y abajo de la solapa
        d.image(ENGINE_LOGO, flapX + 3.5, CARD_HEIGHT - m - logoH, logoW, logoH)
    d.part("inside")
    if images.get("insideImage"):
        d.image(images["insideImage"], ix, 0, iw, CARD_HEIGHT, crop=True, blur=data["blur"])
        d.veil("inside", data["veil"])
    d.fill(ix + m, m, iw - 2 * m, 0.6, d.accent)
    d.fitText(ix + m, m + 2, iw - 2 * m, 10, title, 5, 3, bold=True)
    d.fitText(ix + m, m + 13, iw - 2 * m, CARD_HEIGHT - 2 * m - 13, data["inside"], 3, 1.8)
    if separators:
        paintSeparators(painter, data, images, pxPerMm)
    painter.end()
    return out


def exportCover(data, images, pngPath, pdfPath, pdfHelp):
    """PNG a 300 ppp y PDF en A4 con la caratula centrada, marcas de corte (esquinas) y de doblez (bordes)."""
    card = renderCover(data, images, EXPORT_DPI / 25.4, separators=bool(data.get("separators")))
    card.setDotsPerMeterX(int(EXPORT_DPI / 0.0254))
    card.setDotsPerMeterY(int(EXPORT_DPI / 0.0254))
    if not card.save(pngPath):
        raise OSError(pngPath)
    writer = QPdfWriter(pdfPath)
    writer.setResolution(EXPORT_DPI)
    writer.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                     QMarginsF(0, 0, 0, 0)))
    writer.setTitle(data["title"])
    k = EXPORT_DPI / 25.4
    left, top = (210 - CARD_WIDTH) / 2, 30
    painter = QPainter(writer)
    painter.drawImage(QRectF(left * k, top * k, CARD_WIDTH * k, CARD_HEIGHT * k), card)
    painter.setPen(QPen(QColor("#000000"), 0.2 * k))
    gap, length = 2, 6

    def line(x1, y1, x2, y2):
        painter.drawLine(QPointF(x1 * k, y1 * k), QPointF(x2 * k, y2 * k))
    right, bottom = left + CARD_WIDTH, top + CARD_HEIGHT
    for x in (left, right):                 # corte: esquinas
        line(x, top - gap, x, top - gap - length)
        line(x, bottom + gap, x, bottom + gap + length)
    for y in (top, bottom):
        line(left - gap, y, left - gap - length, y)
        line(right + gap, y, right + gap + length, y)
    painter.setPen(QPen(QColor("#000000"), 0.2 * k, Qt.PenStyle.DashLine))
    for name in ("spine", "front", "inside"):   # doblez: entre caras
        x = left + PANELS[name][0]
        line(x, top - gap, x, top - gap - length)
        line(x, bottom + gap, x, bottom + gap + length)
    font = QFont("Sans Serif")
    font.setPixelSize(int(3 * k))
    painter.setFont(font)
    painter.drawText(QRectF(left * k, (bottom + 12) * k, CARD_WIDTH * k, 8 * k),
                     int(Qt.AlignmentFlag.AlignHCenter), pdfHelp)
    painter.end()


class ColorCombo(QComboBox):
    """Color de la paleta del Spectrum, uno personalizado (el ultimo elegido) u "Otro color..." (selector)."""
    colorChanged = Signal()

    def __init__(self, lang, texts):
        super().__init__()
        self.texts = texts
        for index, color in enumerate(COLORS):
            self.addItem(self.swatch(color), COLOR_NAMES[lang][index % 8] + (" " + texts["bright"] if index >= 8
                                                                              else ""), color)
        self.customIndex = self.count()
        self.addItem(self.swatch("#808080"), texts["custom"], "#808080")
        self.addItem(texts["otherColor"], None)
        self.current = COLORS[0]
        self.activated.connect(self.chosen)

    @staticmethod
    def swatch(color):
        pixmap = QPixmap(14, 14)
        pixmap.fill(QColor(color))
        return QIcon(pixmap)

    def setColor(self, color):
        color = QColor(color).name().upper()
        self.current = color
        index = next((i for i in range(len(COLORS)) if COLORS[i] == color), None)
        if index is None:
            index = self.customIndex
            self.setItemData(index, color)
            self.setItemIcon(index, self.swatch(color))
            self.setItemText(index, self.texts["custom"] + " " + color)
        self.blockSignals(True)
        self.setCurrentIndex(index)
        self.blockSignals(False)

    def color(self):
        return self.current

    def chosen(self, index):
        color = self.itemData(index)
        if color is None:
            picked = QColorDialog.getColor(QColor(self.current), self, self.texts["otherColor"])
            color = picked.name().upper() if picked.isValid() else self.current
        self.setColor(color)
        self.colorChanged.emit()


class CoverEditor(EditorPage):
    def __init__(self, app):
        self.lang = "es" if app.current_lang == "Spanish" else "en"
        self.texts = TEXTS[self.lang]
        super().__init__(app, self.texts["title"])
        t = self.texts
        self.body.addWidget(label(t["help"], "muted", wrap=True))
        self.data = loadCover(self.lang)
        self.imageCache = {}                # origen -> QImage

        row = QHBoxLayout()
        row.setSpacing(12)
        self.body.addLayout(row, 1)

        panel = floatingPanel(QWidget())
        panel.setFixedWidth(400)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(panel)
        scroll.setFixedWidth(420)
        form = QFormLayout(panel)
        form.setContentsMargins(14, 14, 14, 14)
        self.fields = {}

        self.templateCombo = QComboBox()
        for key in TEMPLATES:
            self.templateCombo.addItem(t["templates"][key], key)
        self.templateCombo.currentIndexChanged.connect(self.changed)
        form.addRow(t["template"], self.templateCombo)
        self.retroCheck = QCheckBox(t["retro"])
        self.retroCheck.toggled.connect(self.changed)
        form.addRow("", self.retroCheck)
        self.separatorsCheck = QCheckBox(t["separators"])
        self.separatorsCheck.toggled.connect(self.changed)
        form.addRow("", self.separatorsCheck)
        for key in ("title", "subtitle", "author", "year"):
            edit = QLineEdit()
            edit.textChanged.connect(self.changed)
            self.fields[key] = edit
            form.addRow(t["gameTitle" if key == "title" else key], edit)
        self.imageCombos = {}
        for key in IMAGE_KEYS:
            combo = QComboBox()
            combo.activated.connect(lambda index, k=key: self.imageChosen(k, index))
            self.imageCombos[key] = combo
            form.addRow(t[key], combo)
            if key == "image":
                self.modeCombo = QComboBox()
                for mode in IMAGE_MODES:
                    self.modeCombo.addItem(t["imageModes"][mode], mode)
                self.modeCombo.currentIndexChanged.connect(self.changed)
                form.addRow(t["imageMode"], self.modeCombo)
        self.sliders = {}
        for key, maximum in (("blur", 100), ("veil", 90)):
            box = QHBoxLayout()
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, maximum)
            slider.setSingleStep(5)
            slider.setToolTip(t[key + "Help"])
            value = QLabel()
            value.setMinimumWidth(36)
            slider.valueChanged.connect(self.changed)
            box.addWidget(slider, 1)
            box.addWidget(value)
            self.sliders[key] = (slider, value)
            form.addRow(t[key], box)
        # colores: fondo y texto de cada cara, destacado y los del estilo clasico
        self.colorCombos = {}
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.addWidget(QLabel(t["background"]), 0, 1)
        grid.addWidget(QLabel(t["text"]), 0, 2)
        for line, part in enumerate(PARTS, 1):
            grid.addWidget(QLabel(t["parts"][part]), line, 0)
            for column, suffix in ((1, "Bg"), (2, "Text")):
                grid.addWidget(self.colorCombo(part + suffix), line, column)
        form.addRow(t["colors"], grid)
        form.addRow(t["accent"], self.colorCombo("accent"))
        self.retroRows = []
        for key in ("retroLabel", "retroSpine", "retroText"):
            combo = self.colorCombo(key)
            form.addRow(t[key], combo)
            self.retroRows.append(combo)
        for key in ("back", "inside"):
            edit = QPlainTextEdit()
            edit.setMinimumHeight(110 if key == "inside" else 70)
            edit.textChanged.connect(self.changed)
            self.fields[key] = edit
            form.addRow(t[key], edit)
        row.addWidget(scroll)

        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        previewBox = QVBoxLayout()
        previewBox.addWidget(self.preview, 1)
        row.addLayout(previewBox, 1)

        self.addFooterButton(t["close"], "danger", app.show_log)
        self.addFooterButton(t["export"], "primary", self.export)
        self.addFooterButton(t["reset"], None, self.reset, left=True)

        self.saveTimer = QTimer(self)
        self.saveTimer.setSingleShot(True)
        self.saveTimer.setInterval(400)
        self.saveTimer.timeout.connect(self.save)
        self.loading = False
        self.fillFields()

    # ------------------------------------------------------------------ campos
    def fillFields(self):
        self.loading = True
        d = self.data
        self.templateCombo.setCurrentIndex(max(0, self.templateCombo.findData(d["template"])))
        self.retroCheck.setChecked(bool(d["retro"]))
        self.separatorsCheck.setChecked(bool(d["separators"]))
        self.modeCombo.setCurrentIndex(max(0, self.modeCombo.findData(d["imageMode"])))
        for key, (slider, value) in self.sliders.items():
            slider.setValue(int(d[key]))
            value.setText(f"{int(d[key])} %")
        for key, edit in self.fields.items():
            if isinstance(edit, QPlainTextEdit):
                edit.setPlainText(d[key])
            else:
                edit.setText(d[key])
        for key, combo in self.colorCombos.items():
            combo.setColor(d[key])
        self.showRetroRows()
        self.fillImages()
        self.loading = False
        self.refresh()

    def colorCombo(self, key):
        combo = ColorCombo(self.lang, self.texts)
        combo.colorChanged.connect(self.changed)
        self.colorCombos[key] = combo
        return combo

    def showRetroRows(self):
        form = self.retroRows[0].parentWidget().layout()
        for combo in self.retroRows:
            form.setRowVisible(combo, self.retroCheck.isChecked())

    def fillImages(self):
        """Cada imagen: ninguna, una pantalla del proyecto, la externa elegida u "Otra imagen..."."""
        screens = projectScreens()
        for key, combo in self.imageCombos.items():
            combo.blockSignals(True)
            combo.clear()
            combo.addItem(self.texts["noImage"], "")
            for name in screens:
                combo.addItem(name, name)
            source = self.data[key]
            if source and combo.findData(source) < 0:
                combo.addItem(os.path.basename(source), source)
            combo.addItem(self.texts["otherImage"], None)
            combo.setCurrentIndex(max(0, combo.findData(source)))
            combo.blockSignals(False)

    def imageChosen(self, key, index):
        source = self.imageCombos[key].itemData(index)
        if source is None:
            path, _filter = QFileDialog.getOpenFileName(self, self.texts["chooseImage"], os.path.expanduser("~"),
                                                        "*.png *.jpg *.jpeg *.bmp *.gif")
            if not path:
                self.fillImages()
                return
            source = os.path.abspath(path)
        self.data[key] = source
        self.fillImages()
        self.changed()

    def changed(self, *_):
        if self.loading:
            return
        self.data["template"] = self.templateCombo.currentData()
        self.data["retro"] = self.retroCheck.isChecked()
        self.data["separators"] = self.separatorsCheck.isChecked()
        self.data["imageMode"] = self.modeCombo.currentData()
        for key, (slider, value) in self.sliders.items():
            self.data[key] = slider.value()
            value.setText(f"{self.data[key]} %")
        for key, edit in self.fields.items():
            self.data[key] = edit.toPlainText() if isinstance(edit, QPlainTextEdit) else edit.text()
        for key, combo in self.colorCombos.items():
            self.data[key] = combo.color()
        self.showRetroRows()
        self.refresh()
        self.saveTimer.start()

    def reset(self):
        self.data = defaultCover(self.lang)
        self.fillFields()
        self.saveTimer.start()

    def save(self):
        try:
            saveCover(self.data)
        except OSError as exc:
            self.setStatus(str(exc), "error")

    # ------------------------------------------------------------------ dibujo
    def images(self):
        result = {}
        for key in IMAGE_KEYS:
            source = self.data[key]
            if source not in self.imageCache:
                self.imageCache[source] = loadImage(source)
            result[key] = self.imageCache[source]
        return result

    def refresh(self):
        size = self.preview.size()
        pxPerMm = max(2.0, min(size.width() / CARD_WIDTH, size.height() / CARD_HEIGHT))
        self.preview.setPixmap(QPixmap.fromImage(renderCover(self.data, self.images(), pxPerMm, separators=True)))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh()

    def hideEvent(self, event):
        if self.saveTimer.isActive():
            self.saveTimer.stop()
            self.save()
        super().hideEvent(event)

    def export(self):
        self.save()
        base = os.path.join(DIST_FOLDER, getMapGameFileName() + "-cover")
        png, pdf = base + ".png", base + ".pdf"
        try:
            os.makedirs(DIST_FOLDER, exist_ok=True)
            exportCover(self.data, self.images(), png, pdf, self.texts["pdfHelp"])
        except OSError as exc:
            error(self, self.texts["title"], self.texts["error"].format(error=exc))
            return
        message = self.texts["exported"].format(png=os.path.relpath(png), pdf=os.path.relpath(pdf))
        self.app.log_write(message + "\n")
        self.setStatus(message, "ok")
