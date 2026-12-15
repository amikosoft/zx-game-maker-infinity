"""Conversion de las pantallas del proyecto (titulo, final...) a Layer 2 de Next a todo color.

Origen, en assets/screens/: las variantes de idioma y consola igual que en 128K
(<nombre>_<idioma>_console, <nombre>_console, <nombre>_<idioma>, <nombre>). Siempre se usa el PNG
(256x192, hasta 256 colores tras redondear a 9 bits; si hay mas, se reducen), que es el formato que
edita el usuario. Si una variante no tiene PNG pero si .scr, el .scr se convierte una sola vez a
<variante>.png (colores de la ULA) en la misma carpeta, y a partir de ahi manda el PNG.

Salida (en la carpeta que se indique, normalmente output/next/):
  screens_<banco>.bin  bancos de 16K del .nex con la paleta (512 bytes) y los 3 tercios de cada
                       pantalla comprimidos con zx0 (cada tercio = 16K = 64 lineas de Layer 2).
                       Ningun bloque cruza un limite de banco: se descomprimen paginados en $C000.
  next_screens.json    bancos generados ({"bancos": {"10": "screens_10.bin"}}) y tamanos.
  nextscreens.bas      por pantalla: NEXT_SCREEN_<NOMBRE> y
                       Dim nextScr_<nombre>(7) As UInteger => {banco, dir, ...} (paleta y 3 tercios;
                       dir = $C000 + posicion en el banco), y NEXT_GLOBAL_TRANSPARENCY: un color
                       que no usa ninguna paleta (tiles y pantallas) para NextReg $14, y
                       NEXT_FREE_BANK: el primer banco libre tras las pantallas.

Las pantallas sobre las que se pintan tiles (TILED_SCREENS: el HUD) parten de la paleta de los tiles
(palette_t0.bin, de NextGraphics, comun a T0 y T1): los indices que usan los tiles (tiles_t0.bin y
tiles_t1.bin) se quedan igual y los
colores de la pantalla van a los huecos libres, porque Layer 2 solo tiene una paleta activa.

Uso: python -m builder.NextScreens <carpeta assets/screens> <carpeta salida> [nombre ...]   (desde src/)
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from configuration.project import SRC_ROOT
from builder.NextGraphics import BANK_SIZE, decode9bit, encode9bit, to8bit, to9bit

SCREEN_WIDTH = 256
SCREEN_HEIGHT = 192
THIRD_SIZE = 16384                  # 64 lineas de 256 pixeles = un banco de Layer 2
PALETTE_COLORS = 256
FIRST_SCREEN_BANK = 14              # tras T0, T1 (6, 7), Layer 2 (8-11), S0 y S1 (12, 13): ver NextNex.py
WINDOW_ADDRESS = 0xC000             # donde se pagina el banco de datos al descomprimir
SCREENS = ["title"]
DEFAULT_TRANSPARENCY = 0xE3         # transparente de Layer 2 al arrancar (NextReg $14)
LOADING_FILE = "loading_screen.bin"  # pantalla de carga de la cabecera del .nex (ver convertLoading)
TILED_SCREENS = {"hud", "hud2"}     # pantallas con tiles encima: comparten la paleta de los tiles
# colores de tinta de la paleta por defecto de la ULA de Next (RGB332): normal y brillo
ULA_INK_RGB332 = {0x00, 0x02, 0xA0, 0xA2, 0x14, 0x16, 0xB4, 0xB6, 0x03, 0xE0, 0xE7, 0x1C, 0x1F, 0xFC, 0xFF}

COMPRESSOR = SRC_ROOT / "bin" / ("salvador.exe" if os.name == "nt" else "salvador")


def scrToImage(data):
    """Imagen RGB de 256x192 de una pantalla .scr (6912 bytes), con los colores de la ULA."""
    im = Image.new("RGB", (SCREEN_WIDTH, SCREEN_HEIGHT))
    im.putdata([to8bit(rgb3) for rgb3 in scrToRgb3(data)])
    return im


def scrToRgb3(data):
    """Pixeles (r, g, b) de 3 bits por canal de una pantalla .scr (6912 bytes). Brillo = 7, normal = 5."""
    if len(data) < 6912:
        raise ValueError(f"pantalla .scr de {len(data)} bytes (se esperan 6912)")
    pixels = []
    for y in range(SCREEN_HEIGHT):
        rowAddress = ((y & 0xC0) << 5) | ((y & 7) << 8) | ((y & 0x38) << 2)
        for x in range(SCREEN_WIDTH):
            attr = data[6144 + (y >> 3) * 32 + (x >> 3)]
            on = data[rowAddress | (x >> 3)] & (0x80 >> (x & 7))
            color = attr & 7 if on else (attr >> 3) & 7
            level = 7 if attr & 0x40 else 5
            pixels.append(((color >> 1 & 1) * level, (color >> 2 & 1) * level, (color & 1) * level))
    return pixels


def pngToRgb3(path):
    """Pixeles (r, g, b) de 3 bits por canal de un PNG de 256x192; se reduce a 256 colores si hace falta."""
    im = Image.open(path).convert("RGB")
    if im.size != (SCREEN_WIDTH, SCREEN_HEIGHT):
        raise ValueError(f"{path.name} mide {im.size[0]}x{im.size[1]}: debe ser {SCREEN_WIDTH}x{SCREEN_HEIGHT}")
    pixels = [to9bit(*p) for p in im.getdata()]
    if len(set(pixels)) > PALETTE_COLORS:
        im = im.quantize(PALETTE_COLORS).convert("RGB")
        pixels = [to9bit(*p) for p in im.getdata()]
    return pixels


def tilesPalette(outDir):
    """(colores de palette_t0.bin, indices que usan los tiles normales y oscuros, indices con prioridad
    de los tiles de delante, indices de los tiles que parpadean), o None si no estan."""
    paletteFile = outDir / "palette_t0.bin"
    if not paletteFile.is_file():
        return None
    data = paletteFile.read_bytes()
    colors = [decode9bit(data[2 * i], data[2 * i + 1]) for i in range(PALETTE_COLORS)]
    priority = {i for i in range(PALETTE_COLORS) if data[2 * i + 1] & 0x80}
    used = set()
    for tilesFile in outDir.glob("tiles_t*.bin"):
        used.update(tilesFile.read_bytes())
    report = outDir / "next_graficos.json"
    flash = set(json.loads(report.read_text(encoding="utf-8")).get("parpadeo_tiles", [])) if report.is_file() else set()
    return colors, used, priority, flash


def reduceColors(pixels, count):
    """Pixeles de 3 bits por canal reducidos a count colores como mucho."""
    im = Image.new("RGB", (SCREEN_WIDTH, SCREEN_HEIGHT))
    im.putdata([to8bit(p) for p in pixels])
    return [to9bit(*p) for p in im.quantize(count).convert("RGB").getdata()]


def indexPixels(pixels, base=None):
    """(bytes de pixeles de Layer 2, bytes de paleta de 512, colores usados por la pantalla).
    Sin base, los colores van en orden de aparicion. Con base = (colores, indices fijos, indices con
    prioridad, indices que parpadean), la paleta es la de base: de sus indices fijos solo se reutiliza
    el negro (el fondo); el resto va a los libres. Asi el HUD no comparte entradas con los tiles, que
    cambian en la partida (mapColor las tine, el parpadeo las intercambia)."""
    colors, fixed, priority, flash = base if base else ([(0, 0, 0)] * PALETTE_COLORS, set(), set(), set())
    colors = list(colors)
    index = {}
    for i in sorted(fixed - priority - flash):
        if colors[i] == (0, 0, 0):
            index.setdefault(colors[i], i)
    free = [i for i in range(PALETTE_COLORS) if i not in fixed]
    if len(set(pixels) - set(index)) > len(free):
        pixels = reduceColors(pixels, len(free))
    data = bytearray()
    for rgb3 in pixels:
        if rgb3 not in index:
            index[rgb3] = free.pop(0)
            colors[index[rgb3]] = rgb3
        data.append(index[rgb3])
    paletteBytes = b"".join(encode9bit(c, i in priority) for i, c in enumerate(colors))
    return bytes(data), paletteBytes, set(pixels)


def compressZx0(data):
    """Datos comprimidos con zx0 (salvador), el formato de dzx0Standard."""
    with tempfile.TemporaryDirectory() as tmp:
        source, target = Path(tmp) / "in.bin", Path(tmp) / "out.zx0"
        source.write_bytes(data)
        subprocess.run([str(COMPRESSOR), str(source), str(target)], check=True, capture_output=True)
        return target.read_bytes()


class BankPacker:
    """Coloca bloques en bancos de 16K consecutivos sin que ninguno cruce un limite de banco."""

    def __init__(self, firstBank):
        self.banks = {firstBank: bytearray()}
        self.current = firstBank

    def add(self, block):
        if len(block) > BANK_SIZE:
            raise ValueError(f"bloque de {len(block)} bytes: no cabe en un banco de 16K")
        if len(self.banks[self.current]) + len(block) > BANK_SIZE:
            self.current += 1
            self.banks[self.current] = bytearray()
        offset = len(self.banks[self.current])
        self.banks[self.current] += block
        return self.current, WINDOW_ADDRESS + offset


def pickTransparency(outDir, usedRgb332, preferred=0xE3):
    """Color de transparencia global (RGB332) que no usa ninguna pantalla, los tiles (palette_t*.bin)
    ni la tinta de la ULA (los textos van encima de Layer 2 y su papel es este color).
    Layer 2 compara el primer byte de cada color con NextReg $14: si coinciden, el pixel no se ve."""
    used = set(usedRgb332) | ULA_INK_RGB332
    for palette in outDir.glob("palette_t*.bin"):
        used.update(palette.read_bytes()[0::2])
    if preferred not in used:
        return preferred
    return next((value for value in range(256) if value not in used), preferred)


def sourceVariant(screensDir, name, language=None, console=False):
    """Variante de la pantalla name que usa la build de Next (la primera con PNG o .scr), o None."""
    screensDir = Path(screensDir)
    candidates = ([f"{name}_{language}"] if language else []) + [name]
    if console:
        candidates = ([f"{name}_{language}_console"] if language else []) + [f"{name}_console"] + candidates
    for candidate in candidates:
        if (screensDir / (candidate + ".png")).is_file() or (screensDir / (candidate + ".scr")).is_file():
            return candidate
    return None


def scrToPng(scr, png):
    """Guarda el .scr como PNG (colores de la ULA), el formato editable de las pantallas de Next."""
    scrToImage(Path(scr).read_bytes()).save(png)


def findSource(screensDir, name, language=None, console=False):
    """PNG de la pantalla name (la primera variante con PNG o .scr), o None. Si esa variante solo
    tiene .scr, se crea su PNG a partir de el (una vez: despues ya existe y es el que se usa)."""
    variant = sourceVariant(screensDir, name, language, console)
    if variant is None:
        return None
    png, scr = screensDir / (variant + ".png"), screensDir / (variant + ".scr")
    if not png.is_file():
        scrToPng(scr, png)
        print(f"  {scr.name}: convertida a {png.name} (editable; a partir de ahora se usa el PNG)")
    return png


def convertScreens(screensDir, outDir, names=SCREENS, firstBank=FIRST_SCREEN_BANK, language=None, console=False):
    """Convierte las pantallas de names que existan en screensDir y escribe los ficheros en outDir."""
    screensDir, outDir = Path(screensDir), Path(outDir)
    outDir.mkdir(parents=True, exist_ok=True)
    for old in outDir.glob("screens_*.bin"):
        old.unlink()
    packer = BankPacker(firstBank)
    base = tilesPalette(outDir)
    usedRgb332 = set()
    report = {"bancos": {}, "pantallas": {}}
    bas = ["' Generado por builder/NextScreens.py: no editar",
           "' Pantallas de Layer 2: {banco, dir} de la paleta y de los 3 tercios comprimidos (zx0)"]
    for name in names:
        source = findSource(screensDir, name, language, console)
        if source is None:
            print(f"  {name}: no hay {name}.png ni {name}.scr, se omite")
            continue
        pixels = pngToRgb3(source)
        data, paletteBytes, used = indexPixels(pixels, base if name in TILED_SCREENS else None)
        colorCount = len(used)
        usedRgb332.update(encode9bit(c)[0] for c in used)
        places = [packer.add(paletteBytes)]
        sizes = []
        for third in range(3):
            packed = compressZx0(data[third * THIRD_SIZE:(third + 1) * THIRD_SIZE])
            sizes.append(len(packed))
            places.append(packer.add(packed))
        values = ", ".join(f"{bank}, {address}" for bank, address in places)
        bas.append(f"#define NEXT_SCREEN_{name.upper()}")
        bas.append(f"Dim nextScr_{name}(7) As UInteger => {{{values}}}")
        report["pantallas"][name] = {"fuente": source.name, "colores": colorCount, "tercios": sizes,
                                     "bancos": sorted({bank for bank, _ in places}),
                                     # [banco, direccion, bytes] de la paleta y de cada tercio (mapa de memoria)
                                     "bloques": [[bank, address, size] for (bank, address), size
                                                 in zip(places, [len(paletteBytes)] + sizes)]}
        print(f"  {source.name}: {colorCount} colores, tercios zx0 {sizes} bytes")
    transparency = pickTransparency(outDir, usedRgb332)
    bas.insert(2, "' Color transparente de Layer 2 (NextReg $14, RRRGGGBB) que no usa ninguna paleta")
    bas.insert(3, f"#define NEXT_GLOBAL_TRANSPARENCY {transparency}")
    report["transparente"] = transparency
    # primer banco tras las pantallas (no va en el .nex): ahi guarda el juego la copia del HUD (nextHudBackground)
    freeBank = packer.current + 1 if packer.banks[packer.current] else packer.current
    bas.insert(4, f"#define NEXT_FREE_BANK {freeBank}")
    for bank, content in packer.banks.items():
        if content:
            fileName = f"screens_{bank}.bin"
            (outDir / fileName).write_bytes(bytes(content))
            report["bancos"][str(bank)] = fileName
    report["carga"] = convertLoading(screensDir, outDir, language, console)
    (outDir / "next_screens.json").write_text(json.dumps(report, indent=4), encoding="utf-8")
    (outDir / "nextscreens.bas").write_text("\n".join(bas) + "\n", encoding="utf-8")
    return report


def convertLoading(screensDir, outDir, language=None, console=False):
    """Pantalla de carga del .nex (loading.png, o su .scr): LOADING_FILE con la paleta (512 bytes) y los
    pixeles de Layer 2 (49152 bytes) sin comprimir, que es lo que pide la cabecera del .nex. Sin
    pantalla de carga se borra el fichero. Devuelve el nombre del fuente o None."""
    target = Path(outDir) / LOADING_FILE
    source = findSource(Path(screensDir), "loading", language, console)
    if source is None:
        target.unlink(missing_ok=True)
        return None
    # el cargador usa el transparente por defecto de Layer 2 ($E3, magenta): ese color se cambia por el
    # mas cercano que no lo es para que se vea
    pixels = [(7, 1, 7) if encode9bit(c)[0] == DEFAULT_TRANSPARENCY else c for c in pngToRgb3(source)]
    data, paletteBytes, used = indexPixels(pixels)
    target.write_bytes(paletteBytes + data)
    print(f"  {source.name}: pantalla de carga del .nex, {len(used)} colores")
    return source.name


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    convertScreens(argv[0], argv[1], argv[2:] or SCREENS)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
